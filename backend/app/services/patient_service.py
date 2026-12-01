"""Patient management service backed by Cloud Firestore."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid

from app.firebase import get_db
from app.schemas.patient import PatientCreate, PatientUpdate
from app.security import AuthenticatedUser, assert_resource_owner, record_audit_event


class PatientService:
    """CRUD and authorization service for clinician-owned patient records."""

    COLLECTION = "patients"

    def _col(self):
        return get_db().collection(self.COLLECTION)

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    def create_patient(self, user: AuthenticatedUser, payload: PatientCreate) -> Dict[str, Any]:
        patient_id = str(uuid.uuid4())
        now = self._now_iso()
        doc = {
            "id": patient_id,
            "ownerUid": user.uid,
            "referenceId": payload.referenceId.strip(),
            "displayLabel": payload.displayLabel.strip(),
            "sex": payload.sex,
            "dateOfBirth": payload.dateOfBirth,
            "chronologicalAgeYears": payload.chronologicalAgeYears,
            "clinicalNotes": payload.clinicalNotes.strip() if payload.clinicalNotes else None,
            "analysisCount": 0,
            "lastAnalysisAt": None,
            "latestDentalAgeYears": None,
            "createdAt": now,
            "updatedAt": now,
        }
        self._col().document(patient_id).set(doc)
        record_audit_event(user.uid, "PATIENT_CREATE", "patient", patient_id, {"referenceId": doc["referenceId"]})
        return doc

    def list_patients(self, user: AuthenticatedUser, search: Optional[str] = None) -> List[Dict[str, Any]]:
        docs = self._col().where("ownerUid", "==", user.uid).stream()
        items = [doc.to_dict() | {"id": doc.id} for doc in docs]
        if search:
            q = search.strip().lower()
            items = [
                p for p in items
                if q in str(p.get("referenceId", "")).lower()
                or q in str(p.get("displayLabel", "")).lower()
            ]
        items.sort(key=lambda item: item.get("updatedAt", ""), reverse=True)
        return items

    def get_patient(self, user: AuthenticatedUser, patient_id: str) -> Dict[str, Any]:
        snap = self._col().document(patient_id).get()
        record = snap.to_dict() | {"id": snap.id} if snap.exists else None
        return assert_resource_owner(record, user, "patient")

    def update_patient(self, user: AuthenticatedUser, patient_id: str, payload: PatientUpdate) -> Dict[str, Any]:
        existing = self.get_patient(user, patient_id)
        updates: Dict[str, Any] = {"updatedAt": self._now_iso()}
        data = payload.model_dump(exclude_unset=True)
        for field_name, val in data.items():
            updates[field_name] = val.strip() if isinstance(val, str) else val

        self._col().document(patient_id).set(updates, merge=True)
        record_audit_event(user.uid, "PATIENT_UPDATE", "patient", patient_id)
        return {**existing, **updates}

    def increment_analysis_stats(self, patient_id: str, dental_age_years: Optional[float]) -> None:
        snap = self._col().document(patient_id).get()
        if not snap.exists:
            return
        current = snap.to_dict() or {}
        now = self._now_iso()
        self._col().document(patient_id).set(
            {
                "analysisCount": int(current.get("analysisCount", 0)) + 1,
                "lastAnalysisAt": now,
                "latestDentalAgeYears": dental_age_years,
                "updatedAt": now,
            },
            merge=True,
        )
