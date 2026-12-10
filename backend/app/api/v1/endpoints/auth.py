from fastapi import APIRouter, Depends, HTTPException, status
from jose import JWTError, jwt
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.permissions import require_role
from app.core.security import create_access_token, create_refresh_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import TokenRefreshRequest, UserCreate, UserLogin

router = APIRouter()


def serialize_user(user: User) -> dict:
    return {"id": str(user.id), "email": user.email, "name": user.name, "role": user.role, "isActive": True}


@router.post("/register")
def register_user(user: UserCreate, db: Session = Depends(get_db), _admin=Depends(require_role("admin"))):
    email = user.email.lower()
    if db.query(User).filter(func.lower(User.email) == email).first():
        raise HTTPException(status_code=409, detail="An account already uses this email")
    account = User(name=user.name, email=email, password=hash_password(user.password), role=user.role)
    db.add(account)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account already uses this email") from exc
    return {"success": True, "message": "Account created", "data": serialize_user(account)}


def tokens_for(user: User) -> dict[str, str]:
    claims = {"user_id": user.id, "role": user.role}
    return {"accessToken": create_access_token(claims), "refreshToken": create_refresh_token(claims)}


@router.post("/login")
def login_user(user: UserLogin, db: Session = Depends(get_db)):
    account = db.query(User).filter(func.lower(User.email) == user.email.lower()).first()
    if not account or not verify_password(user.password, account.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    return {**tokens_for(account), "user": serialize_user(account)}


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return serialize_user(user)


@router.post("/refresh")
def refresh_token(payload: TokenRefreshRequest, db: Session = Depends(get_db)):
    try:
        claims = jwt.decode(payload.refreshToken, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc
    user_id = claims.get("user_id")
    account = db.get(User, user_id) if isinstance(user_id, int) and claims.get("type") == "refresh" else None
    if not account:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    return tokens_for(account)


@router.post("/logout")
def logout_user(_user: User = Depends(get_current_user)):
    return {"success": True}


@router.get("/users/count")
def get_users_count(db: Session = Depends(get_db), _admin=Depends(require_role("admin"))):
    return {"total_users": db.query(User).count()}
