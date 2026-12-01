"""Comprehensive tests for Demirjian scoring, OpenCV OPG pipeline, authorization, and FastAPI endpoints."""

from typing import Any, Dict, List

import cv2
from fastapi.testclient import TestClient
import numpy as np
import pytest

from app.ai.preprocessing import decode_opg_image, encode_png, inspect_opg_quality, preprocess_opg_image
from app.ai.stage_classifier import DemirjianClassifierRegistry
from app.ai.tooth_detection import extract_mandibular_roi_and_teeth
from app.main import app
from app.schemas.analysis import MandibularROI
from app.security import AuthenticatedUser, get_current_user
from app.services import analysis_service as analysis_service_module
from app.services import patient_service as patient_service_module
from app.services.demirjian_service import (
    BOYS_SELF_WEIGHTED_SCORES,
    GIRLS_SELF_WEIGHTED_SCORES,
    compute_demirjian_assessment,
)


def make_synthetic_opg_png(width: int = 800, height: int = 400) -> bytes:
    """Create a synthetic panoramic OPG-like grayscale radiograph with 7 mandibular left tooth structures."""
    canvas = np.full((height, width), 28, dtype=np.uint8)
    # Mandibular bone U-arch band
    cv2.ellipse(canvas, (width // 2, int(height * 0.42)), (int(width * 0.40), int(height * 0.34)), 0, 10, 170, 95, 52)
    # Place 7 tooth-like bright crowns and tapering roots in mandibular left quadrant
    x_positions = [420, 460, 505, 555, 610, 675, 745]
    for idx, cx in enumerate(x_positions):
        crown_w = 13 + idx
        cv2.ellipse(canvas, (cx, int(height * 0.56)), (crown_w, 22), 0, 0, 360, 210, -1)
        root_len = 36 - idx * 2
        cv2.rectangle(canvas, (cx - crown_w // 2, int(height * 0.56)), (cx + crown_w // 2, int(height * 0.56) + root_len), 165, -1)
        # Pulp chamber dark center
        cv2.line(canvas, (cx, int(height * 0.54)), (cx, int(height * 0.56) + root_len - 6), 75, 2)
    blurred = cv2.GaussianBlur(canvas, (3, 3), 0.8)
    return encode_png(blurred)


class FakeSnapshot:
    def __init__(self, doc_id: str, data: Dict[str, Any] | None):
        self.id = doc_id
        self._data = data
        self.exists = data is not None

    def to_dict(self) -> Dict[str, Any] | None:
        return dict(self._data) if self._data is not None else None


class FakeDocumentRef:
    def __init__(self, store: Dict[str, Dict[str, Any]], col: str, doc_id: str):
        self._store = store
        self._col = col
        self._id = doc_id

    def set(self, data: Dict[str, Any], merge: bool = False) -> None:
        bucket = self._store.setdefault(self._col, {})
        if merge and self._id in bucket:
            bucket[self._id] = bucket[self._id] | dict(data)
        else:
            bucket[self._id] = dict(data)

    def get(self) -> FakeSnapshot:
        return FakeSnapshot(self._id, self._store.get(self._col, {}).get(self._id))


class FakeQuery:
    def __init__(self, items: List[tuple[str, Dict[str, Any]]]):
        self._items = items

    def where(self, field: str, op: str, value: Any) -> "FakeQuery":
        if op == "==":
            return FakeQuery([(k, v) for k, v in self._items if v.get(field) == value])
        return self

    def stream(self) -> List[FakeSnapshot]:
        return [FakeSnapshot(k, v) for k, v in self._items]


class FakeCollection:
    def __init__(self, store: Dict[str, Dict[str, Any]], name: str):
        self._store = store
        self._name = name

    def document(self, doc_id: str) -> FakeDocumentRef:
        return FakeDocumentRef(self._store, self._name, doc_id)

    def where(self, field: str, op: str, value: Any) -> FakeQuery:
        items = list(self._store.get(self._name, {}).items())
        return FakeQuery(items).where(field, op, value)

    def add(self, data: Dict[str, Any]) -> None:
        bucket = self._store.setdefault(self._name, {})
        bucket[f"auto-{len(bucket) + 1}"] = dict(data)

    def stream(self) -> List[FakeSnapshot]:
        return [FakeSnapshot(k, v) for k, v in self._store.get(self._name, {}).items()]


class FakeFirestore:
    def __init__(self) -> None:
        self.store: Dict[str, Dict[str, Any]] = {}

    def collection(self, name: str) -> FakeCollection:
        return FakeCollection(self.store, name)

    def collections(self):
        return []


def test_demirjian_tables_sum_to_100_at_stage_h():
    boy_h_sum = round(sum(BOYS_SELF_WEIGHTED_SCORES[t]["H"] for t in BOYS_SELF_WEIGHTED_SCORES), 2)
    girl_h_sum = round(sum(GIRLS_SELF_WEIGHTED_SCORES[t]["H"] for t in GIRLS_SELF_WEIGHTED_SCORES), 2)
    assert boy_h_sum == 100.0
    assert girl_h_sum == 100.0

    all_h = {t: "H" for t in ("31", "32", "33", "34", "35", "36", "37")}
    score_b, age_b, _, _ = compute_demirjian_assessment("male", all_h)
    score_g, age_g, _, _ = compute_demirjian_assessment("female", all_h)
    assert score_b == 100.0 and age_b == 16.0
    assert score_g == 100.0 and age_g == 16.0


def test_demirjian_sex_specific_scoring_and_zero_handling():
    mid_stages = {"31": "G", "32": "F", "33": "E", "34": "E", "35": "D", "36": "G", "37": "C"}
    boy_score, boy_age, _, _ = compute_demirjian_assessment("male", mid_stages)
    girl_score, girl_age, _, _ = compute_demirjian_assessment("female", mid_stages)
    assert boy_score != girl_score
    assert boy_age is not None and girl_age is not None

    all_zero = {t: "0" for t in ("31", "32", "33", "34", "35", "36", "37")}
    z_score, z_age, _, _ = compute_demirjian_assessment("male", all_zero)
    assert z_score == 0.0
    assert z_age is None


def test_opencv_preprocessing_and_mandibular_extraction():
    png_bytes = make_synthetic_opg_png()
    img_bgr = decode_opg_image(png_bytes)
    quality = inspect_opg_quality(img_bgr)
    assert quality.passed is True
    assert quality.width == 800 and quality.height == 400

    enhanced, norm, summary = preprocess_opg_image(img_bgr, rotation_deg=0.0)
    assert enhanced.shape == (400, 800)
    assert norm.dtype == np.float32
    assert "clahe(clipLimit=2.2,tileGrid=8x8)" in summary["steps"]

    overlay, teeth = extract_mandibular_roi_and_teeth(enhanced, MandibularROI())
    assert overlay.shape == (400, 800, 3)
    assert len(teeth) == 7
    assert [t.fdi_code for t in teeth] == ["31", "32", "33", "34", "35", "36", "37"]
    assert all(t.crop_gray.size > 0 for t in teeth)


def test_classifier_reports_missing_weights_honestly():
    reg = DemirjianClassifierRegistry()
    assert reg.weights_loaded is False
    assert reg.metadata["trainingStatus"] == "NOT_TRAINED_WEIGHTS_MISSING"


def test_end_to_end_api_and_authorization(monkeypatch, tmp_path):
    fake_db = FakeFirestore()
    monkeypatch.setattr(patient_service_module, "get_db", lambda: fake_db)
    monkeypatch.setattr(analysis_service_module, "get_db", lambda: fake_db)
    monkeypatch.setattr("app.api.auth.get_db", lambda: fake_db)
    monkeypatch.setattr("app.security.get_db", lambda: fake_db)

    # Isolate local storage & disable live GCS calls during test
    from app.api import analysis as analysis_api, patients as patients_api, reports as reports_api, uploads as uploads_api, history as history_api

    for svc in (uploads_api.service, analysis_api.service, history_api.analysis_service):
        svc.storage.settings.local_storage_dir = str(tmp_path / "storage")
        monkeypatch.setattr(
            svc.storage,
            "save_bytes",
            lambda p, payload, content_type="application/octet-stream", _s=svc.storage: (
                _s._local_path(p).write_bytes(payload) and None or ("backend_local_fallback", False, "unit_test")
            ),
        )
    reports_api.storage_service.settings.local_storage_dir = str(tmp_path / "storage")

    active_user = {"user": AuthenticatedUser(uid="user-a", email="clinician.a@example.com", name="Dr. A")}
    app.dependency_overrides[get_current_user] = lambda: active_user["user"]

    client = TestClient(app)
    try:
        assert client.get("/health").status_code == 200
        cors_resp = client.options(
            "/dashboard/summary",
            headers={
                "Origin": "http://192.168.1.11:5173",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization,content-type",
                "Access-Control-Request-Private-Network": "true",
            },
        )
        assert cors_resp.status_code == 200
        assert cors_resp.headers.get("access-control-allow-origin") == "http://192.168.1.11:5173"
        assert cors_resp.headers.get("access-control-allow-private-network") == "true"

        # 1. Create patient
        p_resp = client.post(
            "/patients",
            json={
                "referenceId": "OPG-2026-001",
                "displayLabel": "Case Alpha",
                "sex": "female",
                "chronologicalAgeYears": 9.5,
            },
        )
        assert p_resp.status_code == 201
        patient_id = p_resp.json()["id"]

        # 2. Reject invalid file type
        bad_up = client.post(
            "/opg/upload",
            data={"patientId": patient_id},
            files={"file": ("notes.txt", b"hello", "text/plain")},
        )
        assert bad_up.status_code == 400

        # 3. Upload valid synthetic OPG PNG
        png_bytes = make_synthetic_opg_png()
        up_resp = client.post(
            "/opg/upload",
            data={"patientId": patient_id},
            files={"file": ("sample_opg.png", png_bytes, "image/png")},
        )
        assert up_resp.status_code == 201
        scan_id = up_resp.json()["id"]

        # 4. Run Demirjian analysis
        an_resp = client.post(
            "/analysis/start",
            json={"patientId": patient_id, "scanId": scan_id},
        )
        assert an_resp.status_code == 200
        analysis_id = an_resp.json()["id"]
        assert an_resp.json()["status"] == "COMPLETED"

        # 5. Fetch result and verify honest uncalibrated model state
        res_resp = client.get(f"/analysis/result/{analysis_id}")
        assert res_resp.status_code == 200
        res_json = res_resp.json()
        assert res_json["trainedModelLoaded"] is False
        assert res_json["modelConfidence"] is None
        assert len(res_json["toothCrops"]) == 7

        # 6. Clinician stage confirmation recalculates exact Demirjian score
        upd_resp = client.put(
            f"/analysis/{analysis_id}/stages",
            json={
                "stages": {"31": "H", "32": "H", "33": "G", "34": "F", "35": "F", "36": "H", "37": "E"},
                "clinicianNotes": "Verified mandibular left stages",
            },
        )
        assert upd_resp.status_code == 200
        updated = upd_resp.json()
        assert updated["classificationMethod"] == "CLINICIAN_VERIFIED_DEMIRJIAN_7_TOOTH"
        assert updated["totalMaturityScore"] == 95.0

        # 7. Download PDF report
        pdf_resp = client.get(f"/reports/{analysis_id}")
        assert pdf_resp.status_code == 200
        assert pdf_resp.headers["content-type"] == "application/pdf"
        assert pdf_resp.content.startswith(b"%PDF-")

        # 8. Dashboard & history sync check
        dash = client.get("/dashboard/summary").json()
        assert dash["totalPatients"] == 1
        assert dash["completedAnalyses"] == 1
        hist = client.get(f"/history/{patient_id}").json()
        assert len(hist) == 1

        # 9. Cross-user authorization check (User B cannot access User A's records)
        active_user["user"] = AuthenticatedUser(uid="user-b", email="clinician.b@example.com", name="Dr. B")
        assert client.get(f"/patients/{patient_id}").status_code == 403
        assert client.get(f"/analysis/result/{analysis_id}").status_code == 403
        assert client.get(f"/reports/{analysis_id}").status_code == 403
    finally:
        app.dependency_overrides.clear()
