"""Authentication, ownership authorization, and privacy-safe audit logging."""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import Depends, Header, HTTPException, Query, status
from pydantic import BaseModel

from app.firebase import get_db, verify_firebase_id_token

logger = logging.getLogger("opg_backend.security")


class AuthenticatedUser(BaseModel):
    """Verified Firebase user identity attached to protected API requests."""

    uid: str
    email: Optional[str] = None
    name: Optional[str] = None
    email_verified: bool = False


def _extract_bearer_token(
    authorization: Optional[str] = Header(default=None),
    token_query: Optional[str] = Query(default=None, alias="token"),
) -> str:
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split("Bearer ", 1)[1].strip()
        if token:
            return token
    if token_query:
        return token_query.strip()
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing or invalid Bearer authentication token.",
    )


async def get_current_user(
    authorization: Optional[str] = Header(default=None),
    token_query: Optional[str] = Query(default=None, alias="token"),
) -> AuthenticatedUser:
    """Validate Firebase ID token and return the authenticated user."""
    raw_token = _extract_bearer_token(authorization=authorization, token_query=token_query)
    try:
        decoded = verify_firebase_id_token(raw_token)
    except Exception as exc:
        logger.warning("Token verification rejected: %s", type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Firebase authentication token.",
        ) from exc

    uid = decoded.get("uid")
    if not uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing subject UID.",
        )

    return AuthenticatedUser(
        uid=uid,
        email=decoded.get("email"),
        name=decoded.get("name") or (decoded.get("email", "").split("@")[0] if decoded.get("email") else "Clinician"),
        email_verified=bool(decoded.get("email_verified", False)),
    )


def assert_resource_owner(record: Optional[Dict[str, Any]], user: AuthenticatedUser, resource_name: str = "record") -> Dict[str, Any]:
    """Enforce per-user ownership on patient, scan, analysis, and report records."""
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{resource_name} not found.")
    owner_uid = record.get("ownerUid") or record.get("userId")
    if owner_uid != user.uid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You do not have permission to access this {resource_name}.",
        )
    return record


def record_audit_event(uid: str, action: str, resource_type: str, resource_id: str, metadata: Optional[Dict[str, Any]] = None) -> None:
    """Write a privacy-safe audit log event without exposing patient PHI."""
    timestamp = datetime.now(timezone.utc).isoformat()
    logger.info("AUDIT uid=%s action=%s type=%s id=%s", uid, action, resource_type, resource_id)
    try:
        db = get_db()
        db.collection("notifications").add(
            {
                "ownerUid": uid,
                "action": action,
                "resourceType": resource_type,
                "resourceId": resource_id,
                "metadata": metadata or {},
                "createdAt": timestamp,
                "read": False,
            }
        )
    except Exception as exc:
        logger.debug("Audit event persistence skipped: %s", exc)
