"""End-to-end OPG upload, OpenCV analysis, Demirjian calculation, and history orchestration service."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
import uuid

from fastapi import HTTPException, status

from app.ai.age_prediction import estimate_dental_age
from app.ai.preprocessing import (
    SUPPORTED_CONTENT_TYPES,
    SUPPORTED_EXTENSIONS,
    decode_opg_image,
    encode_png,
    inspect_opg_quality,
    preprocess_opg_image,
)
from app.ai.stage_classifier import DemirjianClassifierRegistry
from app.ai.tooth_detection import extract_mandibular_roi_and_teeth
from app.config import get_settings
from app.firebase import get_db
from app.schemas.analysis import (
    AnalysisStartRequest,
    DemirjianStage,
    MandibularROI,
    ToothCode,
    ToothStageUpdateRequest,
    UploadCompleteRequest,
)
from app.security import AuthenticatedUser, assert_resource_owner, record_audit_event
from app.services.demirjian_service import DEMIRJIAN_STAGE_DESCRIPTIONS
from app.services.patient_service import PatientService
from app.services.storage_service import StorageService

logger = logging.getLogger("opg_backend.analysis")

CLINICAL_DISCLAIMER = (
    "Dental age estimation provided by this system is an AI-assisted / morphometric Demirjian estimate "
    "for qualified dental, orthodontic, or forensic professional review. It is NOT a definitive determination "
    "of chronological age and must not replace clinical radiographic judgment."
)


class AnalysisService:
    """Shared backend workflow for OPG scans, Demirjian analyses, results, and unified history."""

    SCANS_COLLECTION = "opg_scans"
    ANALYSES_COLLECTION = "analyses"
    RESULTS_COLLECTION = "results"
    HISTORY_COLLECTION = "history"

    def __init__(self) -> None:
        self.settings = get_settings()
        self.storage = StorageService()
        self.patients = PatientService()
        self.classifier = DemirjianClassifierRegistry()

    def _db(self):
        return get_db()

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    def register_uploaded_scan(
        self,
        user: AuthenticatedUser,
        patient_id: str,
        filename: str,
        content_type: str,
        file_bytes: bytes,
    ) -> Dict[str, Any]:
        """Validate, store, quality-check, and index an uploaded OPG radiograph."""
        patient = self.patients.get_patient(user, patient_id)
        ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in SUPPORTED_EXTENSIONS or content_type.lower() not in SUPPORTED_CONTENT_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file format. Only JPG, JPEG, and PNG OPG images are supported.",
            )

        max_bytes = self.settings.max_file_size_mb * 1024 * 1024
        if len(file_bytes) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"OPG file exceeds maximum allowed size of {self.settings.max_file_size_mb} MB.",
            )

        try:
            img_bgr = decode_opg_image(file_bytes)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

        quality = inspect_opg_quality(img_bgr)
        scan_id = str(uuid.uuid4())
        safe_name = filename.replace("/", "_").replace("\\", "_")
        storage_path = f"uploads/{user.uid}/opg/{scan_id}/{safe_name}"
        provider, fb_mirrored, fb_note = self.storage.save_bytes(storage_path, file_bytes, content_type=content_type)

        now = self._now_iso()
        scan_doc = {
            "id": scan_id,
            "ownerUid": user.uid,
            "patientId": patient_id,
            "patientReferenceId": patient.get("referenceId"),
            "filename": safe_name,
            "contentType": content_type,
            "sizeBytes": len(file_bytes),
            "checksumSha256": self.storage.sha256_hex(file_bytes),
            "storagePath": storage_path,
            "storageProvider": provider,
            "firebaseMirrored": fb_mirrored,
            "storageNote": fb_note,
            "imageEndpoint": f"/opg/{scan_id}/image",
            "quality": quality.model_dump(),
            "createdAt": now,
        }
        self._db().collection(self.SCANS_COLLECTION).document(scan_id).set(scan_doc)
        record_audit_event(user.uid, "OPG_UPLOAD", "opg_scan", scan_id, {"patientId": patient_id, "provider": provider})
        return scan_doc

    def complete_external_upload(self, user: AuthenticatedUser, payload: UploadCompleteRequest) -> Dict[str, Any]:
        """Register an OPG scan that a client already uploaded to Firebase Storage."""
        patient = self.patients.get_patient(user, payload.patientId)
        expected_prefix = f"uploads/{user.uid}/"
        if not payload.storagePath.startswith(expected_prefix):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Storage path must reside inside the authenticated user's uploads directory.",
            )

        scan_id = payload.scanId or str(uuid.uuid4())
        quality_dict: Optional[Dict[str, Any]] = None
        firebase_mirrored = True
        try:
            raw_bytes = self.storage.read_bytes(payload.storagePath)
            img_bgr = decode_opg_image(raw_bytes)
            quality_dict = inspect_opg_quality(img_bgr).model_dump()
        except FileNotFoundError:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Uploaded OPG object was not found in Firebase Storage or shared backend store.",
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

        now = self._now_iso()
        scan_doc = {
            "id": scan_id,
            "ownerUid": user.uid,
            "patientId": payload.patientId,
            "patientReferenceId": patient.get("referenceId"),
            "filename": payload.filename,
            "contentType": payload.contentType,
            "sizeBytes": payload.sizeBytes,
            "checksumSha256": payload.checksumSha256,
            "storagePath": payload.storagePath,
            "storageProvider": "firebase_storage",
            "firebaseMirrored": firebase_mirrored,
            "downloadUrl": payload.downloadUrl,
            "imageEndpoint": f"/opg/{scan_id}/image",
            "quality": quality_dict,
            "createdAt": now,
        }
        self._db().collection(self.SCANS_COLLECTION).document(scan_id).set(scan_doc)
        record_audit_event(user.uid, "OPG_UPLOAD_COMPLETE", "opg_scan", scan_id, {"patientId": payload.patientId})
        return scan_doc

    def get_scan(self, user: AuthenticatedUser, scan_id: str) -> Dict[str, Any]:
        snap = self._db().collection(self.SCANS_COLLECTION).document(scan_id).get()
        record = snap.to_dict() | {"id": snap.id} if snap.exists else None
        return assert_resource_owner(record, user, "opg_scan")

    def get_scan_image_bytes(self, user: AuthenticatedUser, scan_id: str) -> tuple[bytes, str]:
        scan = self.get_scan(user, scan_id)
        try:
            payload = self.storage.read_bytes(scan["storagePath"])
        except FileNotFoundError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="OPG image binary not found.") from exc
        return payload, scan.get("contentType", "image/png")

    def start_analysis(self, user: AuthenticatedUser, payload: AnalysisStartRequest) -> Dict[str, Any]:
        """Run the full OpenCV + Demirjian OPG analysis pipeline and persist synchronized outputs."""
        patient = self.patients.get_patient(user, payload.patientId)
        scan = self.get_scan(user, payload.scanId)
        if scan.get("patientId") != payload.patientId:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected OPG scan does not belong to the selected patient.",
            )

        analysis_id = str(uuid.uuid4())
        now = self._now_iso()
        analysis_doc = {
            "id": analysis_id,
            "ownerUid": user.uid,
            "patientId": payload.patientId,
            "patientReferenceId": patient.get("referenceId"),
            "scanId": payload.scanId,
            "methodology": payload.methodology,
            "status": "PROCESSING",
            "progressPercent": 15,
            "currentStep": "Validating and loading OPG radiograph",
            "errorMessage": None,
            "createdAt": now,
            "updatedAt": now,
        }
        self._db().collection(self.ANALYSES_COLLECTION).document(analysis_id).set(analysis_doc)

        try:
            raw_bytes = self.storage.read_bytes(scan["storagePath"])
            img_bgr = decode_opg_image(raw_bytes)
            quality = inspect_opg_quality(img_bgr)
            if not quality.passed:
                raise ValueError("OPG image failed minimum resolution/contrast validation.")

            self._update_job_progress(analysis_id, 35, "Preprocessing OPG (grayscale, bilateral denoise, CLAHE)")
            enhanced_gray, _norm, prep_summary = preprocess_opg_image(img_bgr, rotation_deg=payload.roi.rotationDeg)
            prep_bytes = encode_png(enhanced_gray)
            prep_storage_path = f"results/{analysis_id}/preprocessed.png"
            self.storage.save_bytes(prep_storage_path, prep_bytes, content_type="image/png")

            self._update_job_progress(analysis_id, 60, "Extracting mandibular ROI and 7 permanent tooth zones (31-37)")
            overlay_bgr, extracted_teeth = extract_mandibular_roi_and_teeth(enhanced_gray, payload.roi)
            overlay_bytes = encode_png(overlay_bgr)
            overlay_storage_path = f"results/{analysis_id}/mandibular_overlay.png"
            self.storage.save_bytes(overlay_storage_path, overlay_bytes, content_type="image/png")

            self._update_job_progress(analysis_id, 80, "Evaluating tooth stages and Demirjian sex-specific maturity score")
            manual_map = payload.manualStages or {}
            tooth_items: List[Dict[str, Any]] = []
            stages_by_code: Dict[ToothCode, DemirjianStage] = {}

            for region in extracted_teeth:
                crop_path = f"results/{analysis_id}/tooth_{region.fdi_code}.png"
                self.storage.save_bytes(crop_path, encode_png(region.crop_gray), content_type="image/png")
                manual_stage = manual_map.get(region.fdi_code)
                stage, source, conf = self.classifier.classify_tooth(
                    crop_gray=region.crop_gray,
                    morphology=region.morphology,
                    manual_stage=manual_stage,
                )
                stages_by_code[region.fdi_code] = stage
                tooth_items.append(
                    {
                        "fdiCode": region.fdi_code,
                        "toothSymbol": region.tooth_symbol,
                        "toothName": region.tooth_name,
                        "bboxNormalized": region.bbox_norm,
                        "cropStoragePath": crop_path,
                        "cropUrl": f"/analysis/{analysis_id}/artifact/tooth_{region.fdi_code}.png",
                        "predictedStage": stage,
                        "stageDescription": DEMIRJIAN_STAGE_DESCRIPTIONS[stage],
                        "selfWeightedScore": 0.0,
                        "stageSource": source,
                        "modelConfidence": conf,
                        "morphology": region.morphology.model_dump(),
                    }
                )

            effective_sex = payload.sexOverride or patient.get("sex", "male")
            total_score, est_age, age_range, per_tooth_scores = estimate_dental_age(effective_sex, stages_by_code)
            for item in tooth_items:
                item["selfWeightedScore"] = per_tooth_scores[item["fdiCode"]]

            chron_age = patient.get("chronologicalAgeYears")
            age_diff = (
                round(est_age - float(chron_age), 2)
                if est_age is not None and isinstance(chron_age, (int, float))
                else None
            )

            trained_loaded = self.classifier.weights_loaded
            sources_used = {item["stageSource"] for item in tooth_items}
            if trained_loaded and "dl_model" in sources_used:
                dl_confs = [item["modelConfidence"] for item in tooth_items if item["modelConfidence"] is not None]
                overall_conf: Optional[float] = round(sum(dl_confs) / len(dl_confs), 4) if dl_confs else None
                classification_method = "PYTORCH_DEMIRJIAN_CLASSIFIER"
                ai_status = "TRAINED_MODEL_ACTIVE"
            elif sources_used == {"clinician_verified"}:
                overall_conf = None
                classification_method = "CLINICIAN_STAGED_DEMIRJIAN_7_TOOTH"
                ai_status = "MODEL_WEIGHTS_NOT_AVAILABLE"
            else:
                overall_conf = None
                classification_method = "OPENCV_MORPHOMETRY_BASELINE_PENDING_DL_WEIGHTS"
                ai_status = "MODEL_WEIGHTS_NOT_AVAILABLE"

            limitations = [
                "Demirjian (1973/1976) maturity standards were calibrated on a reference French-Canadian cohort (3.0-16.0 years); population variations may occur.",
                "Dental age estimation becomes saturated once all 7 mandibular permanent teeth reach Stage H (total maturity score 100.0).",
            ]
            if not trained_loaded:
                limitations.insert(
                    0,
                    "Trained Deep Learning weights (models/demirjian_stage_classifier.pt) are not present; "
                    "automated initial stages reflect deterministic OpenCV radiographic morphometry and must be verified by a clinician.",
                )

            completed_at = self._now_iso()
            result_doc = {
                "id": analysis_id,
                "ownerUid": user.uid,
                "patientId": payload.patientId,
                "patientReferenceId": patient.get("referenceId", ""),
                "patientDisplayLabel": patient.get("displayLabel", ""),
                "patientSex": effective_sex,
                "chronologicalAgeYears": chron_age,
                "scanId": payload.scanId,
                "methodology": payload.methodology,
                "status": "COMPLETED",
                "createdAt": now,
                "updatedAt": completed_at,
                "completedAt": completed_at,
                "roi": payload.roi.model_dump(),
                "originalStoragePath": scan["storagePath"],
                "preprocessedStoragePath": prep_storage_path,
                "overlayStoragePath": overlay_storage_path,
                "originalImageUrl": f"/opg/{payload.scanId}/image",
                "preprocessedImageUrl": f"/analysis/{analysis_id}/artifact/preprocessed.png",
                "overlayImageUrl": f"/analysis/{analysis_id}/artifact/mandibular_overlay.png",
                "toothCrops": tooth_items,
                "totalMaturityScore": total_score,
                "estimatedDentalAgeYears": est_age,
                "ageRangeYears": age_range,
                "ageDifferenceYears": age_diff,
                "aiModelStatus": ai_status,
                "trainedModelLoaded": trained_loaded,
                "modelConfidence": overall_conf,
                "classificationMethod": classification_method,
                "dlModelDetails": self.classifier.metadata,
                "preprocessingSummary": prep_summary | {"quality": quality.model_dump()},
                "limitations": limitations,
                "disclaimer": CLINICAL_DISCLAIMER,
                "clinicianNotes": None,
                "reportUrl": f"/reports/{analysis_id}",
            }
            self._db().collection(self.RESULTS_COLLECTION).document(analysis_id).set(result_doc)

            history_doc = {
                "id": analysis_id,
                "ownerUid": user.uid,
                "patientId": payload.patientId,
                "patientReferenceId": patient.get("referenceId", ""),
                "patientDisplayLabel": patient.get("displayLabel", ""),
                "patientSex": effective_sex,
                "scanId": payload.scanId,
                "analysisId": analysis_id,
                "status": "COMPLETED",
                "totalMaturityScore": total_score,
                "estimatedDentalAgeYears": est_age,
                "aiModelStatus": ai_status,
                "trainedModelLoaded": trained_loaded,
                "createdAt": now,
                "completedAt": completed_at,
            }
            self._db().collection(self.HISTORY_COLLECTION).document(analysis_id).set(history_doc)

            final_job = {
                "status": "COMPLETED",
                "progressPercent": 100,
                "currentStep": "Analysis completed",
                "updatedAt": completed_at,
            }
            self._db().collection(self.ANALYSES_COLLECTION).document(analysis_id).set(final_job, merge=True)
            self.patients.increment_analysis_stats(payload.patientId, est_age)
            record_audit_event(
                user.uid,
                "ANALYSIS_COMPLETED",
                "analysis",
                analysis_id,
                {"patientId": payload.patientId, "maturityScore": total_score},
            )
            return analysis_doc | final_job
        except Exception as exc:
            err_time = self._now_iso()
            logger.exception("Analysis %s failed: %s", analysis_id, exc)
            failed_job = {
                "status": "FAILED",
                "progressPercent": 100,
                "currentStep": "Analysis failed",
                "errorMessage": str(exc),
                "updatedAt": err_time,
            }
            self._db().collection(self.ANALYSES_COLLECTION).document(analysis_id).set(failed_job, merge=True)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    def _update_job_progress(self, analysis_id: str, percent: int, step: str) -> None:
        self._db().collection(self.ANALYSES_COLLECTION).document(analysis_id).set(
            {
                "progressPercent": percent,
                "currentStep": step,
                "updatedAt": self._now_iso(),
            },
            merge=True,
        )

    def get_analysis_status(self, user: AuthenticatedUser, analysis_id: str) -> Dict[str, Any]:
        snap = self._db().collection(self.ANALYSES_COLLECTION).document(analysis_id).get()
        record = snap.to_dict() | {"id": snap.id} if snap.exists else None
        return assert_resource_owner(record, user, "analysis")

    def get_analysis_result(self, user: AuthenticatedUser, analysis_id: str) -> Dict[str, Any]:
        snap = self._db().collection(self.RESULTS_COLLECTION).document(analysis_id).get()
        record = snap.to_dict() | {"id": snap.id} if snap.exists else None
        return assert_resource_owner(record, user, "analysis result")

    def update_tooth_stages(
        self,
        user: AuthenticatedUser,
        analysis_id: str,
        payload: ToothStageUpdateRequest,
    ) -> Dict[str, Any]:
        """Allow a clinician to confirm/edit Demirjian tooth stages (31-37) and recalculate dental age."""
        result = self.get_analysis_result(user, analysis_id)
        tooth_items = result.get("toothCrops", [])
        stages_by_code: Dict[ToothCode, DemirjianStage] = {}

        for item in tooth_items:
            code = item["fdiCode"]
            if code in payload.stages:
                new_stage = payload.stages[code]
                item["predictedStage"] = new_stage
                item["stageDescription"] = DEMIRJIAN_STAGE_DESCRIPTIONS[new_stage]
                item["stageSource"] = "clinician_verified"
                item["modelConfidence"] = None
            stages_by_code[code] = item["predictedStage"]

        total_score, est_age, age_range, per_tooth_scores = estimate_dental_age(result["patientSex"], stages_by_code)
        for item in tooth_items:
            item["selfWeightedScore"] = per_tooth_scores[item["fdiCode"]]

        chron_age = result.get("chronologicalAgeYears")
        age_diff = (
            round(est_age - float(chron_age), 2)
            if est_age is not None and isinstance(chron_age, (int, float))
            else None
        )
        now = self._now_iso()
        updates = {
            "toothCrops": tooth_items,
            "totalMaturityScore": total_score,
            "estimatedDentalAgeYears": est_age,
            "ageRangeYears": age_range,
            "ageDifferenceYears": age_diff,
            "classificationMethod": "CLINICIAN_VERIFIED_DEMIRJIAN_7_TOOTH",
            "modelConfidence": None,
            "clinicianNotes": payload.clinicianNotes if payload.clinicianNotes is not None else result.get("clinicianNotes"),
            "updatedAt": now,
        }
        self._db().collection(self.RESULTS_COLLECTION).document(analysis_id).set(updates, merge=True)
        self._db().collection(self.HISTORY_COLLECTION).document(analysis_id).set(
            {
                "totalMaturityScore": total_score,
                "estimatedDentalAgeYears": est_age,
                "updatedAt": now,
            },
            merge=True,
        )
        self._db().collection("patients").document(result["patientId"]).set(
            {"latestDentalAgeYears": est_age, "updatedAt": now},
            merge=True,
        )
        record_audit_event(user.uid, "STAGES_VERIFIED", "analysis", analysis_id, {"maturityScore": total_score})
        return result | updates

    def get_artifact_bytes(self, user: AuthenticatedUser, analysis_id: str, artifact_name: str) -> bytes:
        self.get_analysis_result(user, analysis_id)
        if "/" in artifact_name or "\\" in artifact_name or ".." in artifact_name:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid artifact name.")
        storage_path = f"results/{analysis_id}/{artifact_name}"
        try:
            return self.storage.read_bytes(storage_path)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Artifact not found.") from exc

    def list_history(self, user: AuthenticatedUser, patient_id: Optional[str] = None, search: Optional[str] = None) -> List[Dict[str, Any]]:
        query = self._db().collection(self.HISTORY_COLLECTION).where("ownerUid", "==", user.uid)
        docs = query.stream()
        items = [doc.to_dict() | {"id": doc.id} for doc in docs]
        if patient_id:
            items = [item for item in items if item.get("patientId") == patient_id]
        if search:
            q = search.strip().lower()
            items = [
                item for item in items
                if q in str(item.get("patientReferenceId", "")).lower()
                or q in str(item.get("patientDisplayLabel", "")).lower()
                or q in str(item.get("analysisId", "")).lower()
            ]
        items.sort(key=lambda item: item.get("createdAt", ""), reverse=True)
        return items

    def list_analyses(self, user: AuthenticatedUser) -> List[Dict[str, Any]]:
        docs = self._db().collection(self.ANALYSES_COLLECTION).where("ownerUid", "==", user.uid).stream()
        items = [doc.to_dict() | {"id": doc.id} for doc in docs]
        items.sort(key=lambda item: item.get("createdAt", ""), reverse=True)
        return items
