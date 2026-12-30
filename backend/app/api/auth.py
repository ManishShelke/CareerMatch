"""Authentication, password reset, and user data deletion API endpoints."""

from __future__ import annotations

import logging
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import (
    clear_session_cookie,
    get_current_user,
    get_or_create_profile,
    set_session_cookie,
)
from app.core.config import get_settings
from app.core.rate_limit import enforce_rate_limit
from app.core.security import (
    create_access_token,
    generate_reset_token,
    hash_password,
    hash_reset_token,
    verify_password,
)
from app.database.session import get_db
from app.models.models import CandidateProfile, PasswordResetToken, Resume, User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    PasswordResetResponse,
    RegisterRequest,
    UserResponse,
)
from app.schemas.common import MessageResponse
from app.utils.file_validation import safe_delete_file

router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = logging.getLogger(__name__)


def _user_to_response(user: User, profile: CandidateProfile | None) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        is_active=user.is_active,
        created_at=user.created_at,
        name=profile.name if profile else None,
        profile_id=profile.id if profile else None,
    )


def _send_reset_email(to_email: str, raw_token: str) -> bool:
    settings = get_settings()
    if not settings.smtp_host or not settings.smtp_from_email:
        return False
    reset_link = f"{settings.frontend_url.rstrip('/')}/login?reset_token={raw_token}"
    msg = EmailMessage()
    msg["Subject"] = "Reset your CareerMatch AI password"
    msg["From"] = settings.smtp_from_email
    msg["To"] = to_email
    msg.set_content(
        f"You requested a password reset for CareerMatch AI.\n\n"
        f"Use this link within {settings.password_reset_expire_minutes} minutes:\n{reset_link}\n\n"
        "If you did not request this, you can safely ignore this email."
    )
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            server.starttls()
            if settings.smtp_user and settings.smtp_password:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("Failed to send password reset email: %s", exc)
        return False


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    settings = get_settings()
    enforce_rate_limit(request, scope="auth_register", limit=settings.auth_rate_limit_per_minute)

    email = payload.email.lower().strip()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(email=email, password_hash=hash_password(payload.password))
    db.add(user)
    db.flush()

    profile = CandidateProfile(
        user_id=user.id,
        name=payload.full_name.strip() if payload.full_name else None,
        career_preferences={
            "target_roles": [],
            "preferred_locations": ["India", "Bengaluru"],
            "workplace_types": [],
            "employment_types": [],
            "min_salary": None,
            "salary_currency": "INR",
            "open_to_relocation": True,
            "is_fresher": False,
        },
    )
    db.add(profile)
    db.commit()
    db.refresh(user)
    db.refresh(profile)

    token = create_access_token(str(user.id))
    set_session_cookie(response, token)
    return AuthResponse(
        user=_user_to_response(user, profile),
        access_token=token,
        message="Account created successfully.",
    )


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    settings = get_settings()
    enforce_rate_limit(request, scope="auth_login", limit=settings.auth_rate_limit_per_minute)

    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled.")

    profile = get_or_create_profile(db, user)
    token = create_access_token(str(user.id))
    set_session_cookie(response, token)
    return AuthResponse(
        user=_user_to_response(user, profile),
        access_token=token,
        message="Signed in successfully.",
    )


@router.post("/logout", response_model=MessageResponse)
def logout(response: Response):
    clear_session_cookie(response)
    return MessageResponse(message="Signed out successfully.")


@router.get("/me", response_model=UserResponse)
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = get_or_create_profile(db, user)
    return _user_to_response(user, profile)


@router.post("/password-reset/request", response_model=PasswordResetResponse)
def request_password_reset(payload: PasswordResetRequest, request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    enforce_rate_limit(request, scope="auth_reset", limit=10)

    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    email_sent = False
    dev_token = None

    if user:
        raw_token, token_digest = generate_reset_token()
        expires = datetime.now(timezone.utc) + timedelta(minutes=settings.password_reset_expire_minutes)
        record = PasswordResetToken(user_id=user.id, token_hash=token_digest, expires_at=expires)
        db.add(record)
        db.commit()
        email_sent = _send_reset_email(user.email, raw_token)
        if not email_sent and settings.debug and settings.app_env == "development":
            logger.info("Password reset requested in dev mode for %s (SMTP not configured).", email)
            dev_token = raw_token

    return PasswordResetResponse(
        message="If an account matches that email, password reset instructions have been prepared.",
        email_sent=email_sent,
        dev_reset_token=dev_token,
    )


@router.post("/password-reset/confirm", response_model=MessageResponse)
def confirm_password_reset(payload: PasswordResetConfirm, request: Request, db: Session = Depends(get_db)):
    enforce_rate_limit(request, scope="auth_reset_confirm", limit=15)
    digest = hash_reset_token(payload.token.strip())
    record = db.query(PasswordResetToken).filter(
        PasswordResetToken.token_hash == digest,
        PasswordResetToken.used.is_(False),
    ).first()
    now = datetime.now(timezone.utc)
    if not record:
        raise HTTPException(status_code=400, detail="Invalid or already-used reset token.")
    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < now:
        raise HTTPException(status_code=400, detail="Reset token has expired. Please request a new one.")

    user = db.query(User).filter(User.id == record.user_id).first()
    if not user:
        raise HTTPException(status_code=400, detail="Account no longer exists.")

    user.password_hash = hash_password(payload.new_password)
    record.used = True
    db.commit()
    return MessageResponse(message="Password updated successfully. You may now log in.")


@router.delete("/account", response_model=MessageResponse)
def delete_account(response: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Permanently delete the user's account, profile, resumes, files, matches, saved jobs, and roadmaps."""
    resumes = db.query(Resume).filter(Resume.user_id == user.id).all()
    for res in resumes:
        safe_delete_file(res.file_path)

    db.delete(user)
    db.commit()
    clear_session_cookie(response)
    return MessageResponse(message="Your account and all associated resume data have been permanently deleted.")
