"""Firebase Admin SDK initialization and shared Firestore / Storage helpers."""

import logging
from typing import Any, Dict, Optional

import firebase_admin
from firebase_admin import auth as fb_auth
from firebase_admin import credentials, firestore, storage

from app.config import get_settings

logger = logging.getLogger("opg_backend.firebase")

_initialized = False
_init_error: Optional[str] = None


def initialize_firebase() -> bool:
    """Initialize Firebase Admin SDK once using the local service account or ADC."""
    global _initialized, _init_error
    if _initialized and firebase_admin._apps:
        return True

    settings = get_settings()
    try:
        if not firebase_admin._apps:
            cred_path = settings.credentials_path
            if cred_path.exists():
                cred = credentials.Certificate(str(cred_path))
                logger.info("Initializing Firebase Admin with service account %s", cred_path.name)
            else:
                cred = credentials.ApplicationDefault()
                logger.info("Initializing Firebase Admin with Application Default Credentials")

            firebase_admin.initialize_app(
                cred,
                {
                    "projectId": settings.firebase_project_id,
                    "storageBucket": settings.firebase_storage_bucket,
                },
            )
        _initialized = True
        _init_error = None
        return True
    except Exception as exc:
        _init_error = str(exc)
        logger.exception("Firebase initialization failed: %s", exc)
        return False


def get_db():
    """Return the Cloud Firestore client."""
    if not initialize_firebase():
        raise RuntimeError(f"Firebase unavailable: {_init_error}")
    return firestore.client()


def get_bucket():
    """Return the Firebase Storage bucket handle."""
    if not initialize_firebase():
        raise RuntimeError(f"Firebase unavailable: {_init_error}")
    settings = get_settings()
    return storage.bucket(name=settings.firebase_storage_bucket)


def verify_firebase_id_token(id_token: str) -> Dict[str, Any]:
    """Verify a Firebase ID token issued by Firebase Authentication."""
    if not initialize_firebase():
        raise RuntimeError(f"Firebase unavailable: {_init_error}")
    return fb_auth.verify_id_token(id_token)


def get_firebase_status() -> Dict[str, Any]:
    """Report live Firebase readiness status for /health/ready."""
    settings = get_settings()
    ok = initialize_firebase()
    firestore_ok = False
    if ok:
        try:
            # Lightweight metadata check against Firestore
            _ = list(get_db().collections())
            firestore_ok = True
        except Exception as exc:
            logger.warning("Firestore readiness check failed: %s", exc)
    return {
        "initialized": ok,
        "projectId": settings.firebase_project_id,
        "storageBucket": settings.firebase_storage_bucket,
        "firestoreConnected": firestore_ok,
        "error": _init_error,
    }
