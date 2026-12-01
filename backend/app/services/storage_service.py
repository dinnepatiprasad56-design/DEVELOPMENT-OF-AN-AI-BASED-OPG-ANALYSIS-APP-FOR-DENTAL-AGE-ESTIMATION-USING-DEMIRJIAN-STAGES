"""Unified OPG and artifact storage service (Firebase Storage + authoritative local fallback)."""

import hashlib
import logging
from pathlib import Path
from typing import Optional, Tuple

from app.config import get_settings
from app.firebase import get_bucket

logger = logging.getLogger("opg_backend.storage")


class StorageService:
    """Persist OPG images, visualizations, tooth crops, and PDF reports across Firebase Storage and local store."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def _local_path(self, storage_path: str) -> Path:
        clean_rel = storage_path.lstrip("/").replace("..", "")
        target = (self.settings.storage_root / clean_rel).resolve()
        storage_root = self.settings.storage_root.resolve()
        if not str(target).startswith(str(storage_root)):
            raise ValueError("Invalid storage path traversal detected.")
        target.parent.mkdir(parents=True, exist_ok=True)
        return target

    def save_bytes(self, storage_path: str, payload: bytes, content_type: str = "application/octet-stream") -> Tuple[str, bool, Optional[str]]:
        """
        Save artifact bytes locally and mirror to Firebase Storage when bucket writes are permitted.

        Returns (storage_provider, firebase_mirrored, firebase_note).
        """
        local_file = self._local_path(storage_path)
        local_file.write_bytes(payload)

        try:
            bucket = get_bucket()
            blob = bucket.blob(storage_path)
            blob.upload_from_string(payload, content_type=content_type)
            logger.info("Mirrored %s to Firebase Storage (%d bytes)", storage_path, len(payload))
            return "firebase_storage", True, None
        except Exception as exc:
            err_msg = str(exc)
            logger.warning("Firebase Storage write unavailable for %s (%s); kept in shared backend store.", storage_path, type(exc).__name__)
            return "backend_local_fallback", False, err_msg

    def read_bytes(self, storage_path: str) -> bytes:
        """Read artifact bytes from local cache first, falling back to Firebase Storage."""
        local_file = self._local_path(storage_path)
        if local_file.exists():
            return local_file.read_bytes()

        bucket = get_bucket()
        blob = bucket.blob(storage_path)
        if not blob.exists():
            raise FileNotFoundError(f"Storage artifact not found: {storage_path}")
        data = blob.download_as_bytes()
        local_file.write_bytes(data)
        return data

    def exists(self, storage_path: str) -> bool:
        local_file = self._local_path(storage_path)
        if local_file.exists():
            return True
        try:
            return get_bucket().blob(storage_path).exists()
        except Exception:
            return False

    @staticmethod
    def sha256_hex(payload: bytes) -> str:
        return hashlib.sha256(payload).hexdigest()
