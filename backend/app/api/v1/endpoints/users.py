from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.endpoints.auth import serialize_user
from app.core.permissions import require_role
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.common import paginated_response
from app.schemas.user import PasswordChange

router = APIRouter()


@router.get("/")
def list_users(
    skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db), _user=Depends(require_role("admin")),
):
    query = db.query(User)
    rows = query.order_by(User.id).offset(skip).limit(limit).all()
    return paginated_response([serialize_user(user) for user in rows], query.count(), skip, limit)


@router.post("/me/change-password", status_code=204)
def change_password(
    payload: PasswordChange, db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    if not verify_password(payload.current_password, user.password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    user.password = hash_password(payload.new_password)
    db.commit()
