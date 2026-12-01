"""Authentication verification and user profile API routes."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.firebase import get_db
from app.schemas.patient import UserProfileOut, UserProfileUpdate
from app.security import AuthenticatedUser, get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _sync_user_profile(user: AuthenticatedUser) -> dict:
    db = get_db()
    ref = db.collection("users").document(user.uid)
    snap = ref.get()
    now = datetime.now(timezone.utc).isoformat()
    if snap.exists:
        existing = snap.to_dict() or {}
        updates = {"email": user.email or existing.get("email"), "updatedAt": now}
        ref.set(updates, merge=True)
        return existing | updates | {"uid": user.uid}

    profile = {
        "uid": user.uid,
        "email": user.email,
        "displayName": user.name or "Clinician",
        "role": "Clinician",
        "institution": "Dental Diagnostic Unit",
        "createdAt": now,
        "updatedAt": now,
    }
    ref.set(profile)
    return profile


@router.post("/verify", response_model=UserProfileOut)
async def verify_auth_token(user: AuthenticatedUser = Depends(get_current_user)):
    """Verify Firebase ID token and upsert the clinician profile in Firestore."""
    return _sync_user_profile(user)


@router.get("/me", response_model=UserProfileOut)
async def get_my_profile(user: AuthenticatedUser = Depends(get_current_user)):
    """Return the authenticated clinician profile."""
    return _sync_user_profile(user)


@router.put("/me", response_model=UserProfileOut)
async def update_my_profile(payload: UserProfileUpdate, user: AuthenticatedUser = Depends(get_current_user)):
    """Update permitted profile fields for the authenticated user."""
    profile = _sync_user_profile(user)
    updates = payload.model_dump(exclude_unset=True)
    updates["updatedAt"] = datetime.now(timezone.utc).isoformat()
    get_db().collection("users").document(user.uid).set(updates, merge=True)
    return profile | updates
