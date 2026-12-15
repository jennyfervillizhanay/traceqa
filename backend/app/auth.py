import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .models import Audit, LoginAttempt, LoginSession, User
from .schemas import Login, PasswordChange, Preferences, Profile

router = APIRouter(prefix="/api/v1/auth", tags=["Identidad"])
hasher = PasswordHasher()
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(32))


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def user_json(user: User) -> dict:
    return {k: getattr(user, k) for k in ("id", "email", "name", "surname", "role", "preferences")}


def current(request: Request, db: Session = Depends(get_db)) -> User:
    session = db.get(LoginSession, digest(request.cookies.get("traceqa_session", "")))
    if not session or session.expires_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
        raise HTTPException(401, "Inicia sesión para continuar.")
    user = db.get(User, session.user_id)
    if not user or not user.active:
        raise HTTPException(401, "Sesión no disponible.")
    if request.method not in ("GET", "HEAD", "OPTIONS") and not secrets.compare_digest(
        request.headers.get("x-csrf-token", ""), session.csrf
    ):
        raise HTTPException(403, "La sesión de seguridad ha cambiado. Recarga la página.")
    request.state.session = session
    return user


def editor(user: User = Depends(current)) -> User:
    if user.role == "viewer":
        raise HTTPException(403, "Tu rol permite consultar, pero no modificar registros.")
    return user


def admin(user: User = Depends(current)) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Esta acción requiere permisos de administración.")
    return user


@router.post("/login")
def login(body: Login, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=15)
    fingerprints = [digest("ip:" + ip), digest("email:" + str(body.email).lower())]
    for key in fingerprints:
        count = db.scalar(
            select(func.count())
            .select_from(LoginAttempt)
            .where(LoginAttempt.fingerprint == key, LoginAttempt.created_at > cutoff)
        )
        if count >= 10:
            raise HTTPException(429, "Demasiados intentos. Espera 15 minutos.")
    user = db.scalar(select(User).where(User.email == str(body.email).lower()))
    try:
        hasher.verify(user.password_hash if user else DUMMY_HASH, body.password)
        valid = bool(user and user.active)
    except VerificationError:
        valid = False
    if not valid:
        for key in fingerprints:
            db.add(LoginAttempt(fingerprint=key))
        db.add(Audit(entity="auth", action="Inicio de sesión", result="Denegado"))
        db.commit()
        raise HTTPException(401, "Correo o contraseña incorrectos.")
    token, csrf = secrets.token_urlsafe(48), secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=settings.session_hours)
    db.add(
        LoginSession(
            id=digest(token),
            user_id=user.id,
            csrf=csrf,
            expires_at=expires_at,
        )
    )
    db.add(Audit(user_id=user.id, entity="auth", action="Inicio de sesión"))
    db.execute(delete(LoginAttempt).where(LoginAttempt.created_at < cutoff))
    db.commit()
    response.set_cookie(
        "traceqa_session",
        token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        max_age=settings.session_hours * 3600,
        path="/api",
    )
    return {"user": user_json(user), "csrf": csrf, "expires_at": expires_at.isoformat()}


@router.get("/me")
def me(request: Request, user: User = Depends(current)):
    return {
        "user": user_json(user),
        "csrf": request.state.session.csrf,
        "expires_at": request.state.session.expires_at.replace(tzinfo=timezone.utc).isoformat(),
    }


@router.post("/logout")
def logout(
    response: Response, request: Request, user: User = Depends(current), db: Session = Depends(get_db)
):
    db.delete(request.state.session)
    db.add(Audit(user_id=user.id, entity="auth", action="Cierre de sesión"))
    db.commit()
    response.delete_cookie("traceqa_session", path="/api")
    return {"ok": True}


@router.put("/profile")
def profile(body: Profile, user: User = Depends(current), db: Session = Depends(get_db)):
    other = db.scalar(select(User).where(User.email == str(body.email).lower(), User.id != user.id))
    if other:
        raise HTTPException(409, "El correo ya está registrado.")
    user.name, user.surname, user.email = body.name, body.surname, str(body.email).lower()
    user.preferences = body.preferences.model_dump()
    db.add(Audit(user_id=user.id, entity="profile", entity_id=user.id, action="Actualizar perfil"))
    db.commit()
    return user_json(user)


@router.put("/preferences")
def preferences(body: Preferences, user: User = Depends(current), db: Session = Depends(get_db)):
    user.preferences = body.model_dump()
    db.add(Audit(user_id=user.id, entity="preferences", entity_id=user.id, action="Actualizar preferencias"))
    db.commit()
    return user_json(user)


@router.post("/password")
def password(
    body: PasswordChange, request: Request, user: User = Depends(current), db: Session = Depends(get_db)
):
    try:
        hasher.verify(user.password_hash, body.current_password)
    except VerificationError:
        raise HTTPException(400, "La contraseña actual no es correcta.") from None
    user.password_hash = hasher.hash(body.password)
    db.execute(
        delete(LoginSession).where(
            LoginSession.user_id == user.id, LoginSession.id != request.state.session.id
        )
    )
    db.add(Audit(user_id=user.id, entity="security", action="Cambiar contraseña y revocar otras sesiones"))
    db.commit()
    return {"ok": True}


@router.get("/sessions")
def sessions(request: Request, user: User = Depends(current), db: Session = Depends(get_db)):
    return [
        {
            "id": s.id,
            "created_at": s.created_at,
            "expires_at": s.expires_at,
            "current": s.id == request.state.session.id,
        }
        for s in db.scalars(select(LoginSession).where(LoginSession.user_id == user.id))
    ]


@router.delete("/sessions/{session_id}")
def revoke(session_id: str, user: User = Depends(current), db: Session = Depends(get_db)):
    session = db.get(LoginSession, session_id)
    if not session or session.user_id != user.id:
        raise HTTPException(404, "Sesión no encontrada.")
    db.delete(session)
    db.add(Audit(user_id=user.id, entity="security", action="Revocar sesión"))
    db.commit()
    return {"ok": True}
