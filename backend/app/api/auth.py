import secrets
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import create_access_token, create_refresh_token, decode_token, hash_password, verify_password
from app.models import AuditLog, Subscription, User, UserSettings

router = APIRouter(prefix="/auth", tags=["Authentication"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=120)
    timezone: str = Field(default="UTC", max_length=64)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class VerifyEmailRequest(BaseModel):
    token: str


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class SettingsUpdateRequest(BaseModel):
    theme: str | None = None
    default_timezone: str | None = None
    default_currency: str | None = None
    default_timeframe: str | None = None


def _log_audit(db: Session, user_id: int | None, action: str, resource_type: str, resource_id: str | None, request: Request | None = None) -> None:
    ip = request.client.host if request and request.client else None
    db.add(AuditLog(user_id=user_id, action=action, resource_type=resource_type, resource_id=resource_id, ip_address=ip))


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    verify_tok = secrets.token_urlsafe(24)
    user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role="user",
        is_active=True,
        is_verified=False,
        verification_token=verify_tok,
    )
    db.add(user)
    db.flush()
    db.add(UserSettings(user_id=user.id, default_timezone=payload.timezone))
    db.add(Subscription(user_id=user.id, plan_code="free", status="active"))
    _log_audit(db, user.id, "user.register", "user", str(user.id), request)
    db.commit()

    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "is_verified": user.is_verified,
        "access_token": create_access_token(user.id, user.role),
        "refresh_token": create_refresh_token(user.id),
        "token_type": "bearer",
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        _log_audit(db, user.id if user else None, "user.login_failed", "user", payload.email.lower(), request)
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    _log_audit(db, user.id, "user.login", "user", str(user.id), request)
    db.commit()
    return {
        "access_token": create_access_token(user.id, user.role),
        "refresh_token": create_refresh_token(user.id),
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "is_verified": user.is_verified,
        },
    }


@router.post("/refresh")
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    decoded = decode_token(payload.refresh_token)
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    user = db.query(User).filter(User.id == int(decoded["sub"]), User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return {
        "access_token": create_access_token(user.id, user.role),
        "token_type": "bearer",
    }


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.verification_token == payload.token).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification token")
    user.is_verified = True
    user.verification_token = None
    _log_audit(db, user.id, "user.verify_email", "user", str(user.id))
    db.commit()
    return {"status": "verified"}


@router.post("/password-reset/request")
def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if user:
        user.reset_token = secrets.token_urlsafe(24)
        _log_audit(db, user.id, "user.password_reset_requested", "user", str(user.id))
        db.commit()
    return {"status": "if_account_exists_reset_initiated"}


@router.post("/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetConfirm, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.reset_token == payload.token).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset token")
    user.hashed_password = hash_password(payload.new_password)
    user.reset_token = None
    _log_audit(db, user.id, "user.password_reset_confirmed", "user", str(user.id))
    db.commit()
    return {"status": "password_updated"}


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "is_verified": user.is_verified,
        "settings": {
            "theme": user.settings.theme if user.settings else "dark",
            "default_timezone": user.settings.default_timezone if user.settings else "UTC",
            "default_currency": user.settings.default_currency if user.settings else "USD",
            "default_timeframe": user.settings.default_timeframe if user.settings else "1h",
        },
    }


@router.patch("/me/settings")
def update_settings(payload: SettingsUpdateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user.settings:
        user.settings = UserSettings(user_id=user.id)
    if payload.theme is not None:
        user.settings.theme = payload.theme
    if payload.default_timezone is not None:
        user.settings.default_timezone = payload.default_timezone
    if payload.default_currency is not None:
        user.settings.default_currency = payload.default_currency
    if payload.default_timeframe is not None:
        user.settings.default_timeframe = payload.default_timeframe
    db.commit()
    return {"status": "updated"}
