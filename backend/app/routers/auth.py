import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import create_access_token, hash_password, verify_password
from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.models import EmployeeInvite, PendingRegistration, User
from app.schemas import (
    EmailVerifyRequest,
    PasswordChange,
    RegisterPendingResponse,
    ResendVerificationRequest,
    TokenResponse,
    UserLogin,
    UserOut,
    UserRegister,
)
from app.security import ASSIGNABLE_ROLES
from app.services.email_sender import send_registration_verification_email
from app.services.email_verification import (
    get_valid_pending,
    upsert_pending_registration,
    verification_expires_at,
    generate_verification_code,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["auth"])


def _find_valid_invite(db: Session, registration_code: str) -> EmployeeInvite:
    invite = (
        db.query(EmployeeInvite)
        .filter(
            EmployeeInvite.registration_code == registration_code,
            EmployeeInvite.is_used.is_(False),
        )
        .first()
    )
    if invite is None:
        raise HTTPException(
            status_code=400,
            detail="Неверный или уже использованный код регистрации",
        )
    if invite.role not in ASSIGNABLE_ROLES:
        raise HTTPException(
            status_code=500,
            detail="Некорректная роль в приглашении, обратитесь к администратору",
        )
    return invite


def _complete_registration(db: Session, pending: PendingRegistration) -> User:
    invite = db.get(EmployeeInvite, pending.invite_id)
    if invite is None or invite.is_used:
        raise HTTPException(
            status_code=400,
            detail="Код регистрации сотрудника больше не действителен",
        )
    if db.query(User).filter(User.email == pending.email).first():
        raise HTTPException(status_code=409, detail="Email уже зарегистрирован")
    if db.query(User).filter(User.username == pending.username).first():
        raise HTTPException(status_code=409, detail="Имя пользователя занято")

    user = User(
        email=pending.email,
        username=pending.username,
        password_hash=pending.password_hash,
        role=invite.role,
        full_name=invite.full_name,
    )
    db.add(user)
    db.flush()

    invite.is_used = True
    invite.user_id = user.id
    db.query(PendingRegistration).filter(
        PendingRegistration.id == pending.id
    ).delete(synchronize_session=False)
    db.commit()
    db.refresh(user)
    return user


@router.post("/register", response_model=RegisterPendingResponse)
def register(body: UserRegister, db: Session = Depends(get_db)):
    code = body.registration_code.strip().upper()
    invite = _find_valid_invite(db, code)

    email = str(body.email).strip().lower()
    username = body.username.strip()

    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="Email уже зарегистрирован")
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=409, detail="Имя пользователя занято")

    pending = upsert_pending_registration(
        db,
        email=email,
        username=username,
        password_hash=hash_password(body.password),
        invite_id=invite.id,
    )
    db.commit()
    db.refresh(pending)

    try:
        send_registration_verification_email(
            to_email=email,
            code=pending.verification_code,
        )
    except Exception as exc:
        db.query(PendingRegistration).filter(
            PendingRegistration.id == pending.id
        ).delete(synchronize_session=False)
        db.commit()
        detail = "Не удалось отправить письмо с кодом подтверждения."
        if str(exc):
            detail += f" {exc}"
        raise HTTPException(status_code=503, detail=detail) from None

    logger.info("Registration pending email verification for %s", email)
    return RegisterPendingResponse(
        message="На указанный email отправлен 6-значный код подтверждения",
        email=email,
        expires_in_minutes=settings.email_verification_expire_minutes,
    )


@router.post("/verify-email", response_model=TokenResponse)
def verify_email(body: EmailVerifyRequest, db: Session = Depends(get_db)):
    email = str(body.email).strip().lower()
    pending = get_valid_pending(db, email=email, code=body.code)
    if pending is None:
        raise HTTPException(
            status_code=400,
            detail="Неверный или просроченный код подтверждения",
        )

    user = _complete_registration(db, pending)
    token = create_access_token(
        user_id=user.id, username=user.username, role=user.role
    )
    logger.info("Registered user %s via email verification", user.username)
    return TokenResponse(
        access_token=token,
        user=UserOut.model_validate(user),
    )


@router.post("/resend-verification", response_model=RegisterPendingResponse)
def resend_verification(body: ResendVerificationRequest, db: Session = Depends(get_db)):
    email = str(body.email).strip().lower()
    pending = (
        db.query(PendingRegistration)
        .filter(PendingRegistration.email == email)
        .order_by(PendingRegistration.created_at.desc())
        .first()
    )
    if pending is None:
        raise HTTPException(
            status_code=404,
            detail="Заявка на регистрацию не найдена. Заполните форму заново.",
        )

    invite = db.get(EmployeeInvite, pending.invite_id)
    if invite is None or invite.is_used:
        raise HTTPException(
            status_code=400,
            detail="Код регистрации сотрудника больше не действителен",
        )

    pending.verification_code = generate_verification_code()
    pending.expires_at = verification_expires_at()
    db.commit()
    db.refresh(pending)

    try:
        send_registration_verification_email(
            to_email=email,
            code=pending.verification_code,
        )
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Не удалось отправить письмо. Попробуйте позже.",
        ) from None

    return RegisterPendingResponse(
        message="Новый код подтверждения отправлен на email",
        email=email,
        expires_in_minutes=settings.email_verification_expire_minutes,
    )


@router.post("/login", response_model=TokenResponse)
def login(body: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username).first()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
        )

    token = create_access_token(
        user_id=user.id, username=user.username, role=user.role
    )
    return TokenResponse(
        access_token=token,
        user=UserOut.model_validate(user),
    )


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/change-password", response_model=UserOut)
def change_password(
    body: PasswordChange,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный текущий пароль",
        )

    user.password_hash = hash_password(body.new_password)
    db.commit()
    db.refresh(user)
    logger.info("Password changed for user %s", user.username)
    return user
