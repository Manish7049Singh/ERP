from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.permissions import require_role
from app.db.session import get_db
from app.models.notification import Notification, NotificationRead
from app.models.user import User
from app.schemas.common import paginated_response
from app.schemas.notification import NotificationCreate, NotificationOut

router = APIRouter()


def inbox(db: Session, user: User):
    return db.query(Notification, NotificationRead.user_id).outerjoin(
        NotificationRead,
        and_(NotificationRead.notification_id == Notification.id, NotificationRead.user_id == user.id),
    ).filter(Notification.audience.in_(["all", user.role]))


@router.get("/")
def list_notifications(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = inbox(db, user)
    rows = query.order_by(Notification.id.desc()).offset(skip).limit(limit).all()
    return paginated_response([
        {**NotificationOut.model_validate(item).model_dump(), "is_read": reader is not None}
        for item, reader in rows
    ], query.count(), skip, limit)


@router.get("/sent")
def sent_notifications(
    skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db), _user=Depends(require_role("admin")),
):
    query = db.query(Notification)
    rows = query.order_by(Notification.id.desc()).offset(skip).limit(limit).all()
    return paginated_response([NotificationOut.model_validate(item) for item in rows], query.count(), skip, limit)


@router.get("/unread-count")
def unread_count(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return {"count": inbox(db, user).filter(NotificationRead.user_id.is_(None)).count()}


@router.post("/send", status_code=201, response_model=NotificationOut)
def send_notification(
    payload: NotificationCreate, db: Session = Depends(get_db), _user=Depends(require_role("admin")),
):
    item = Notification(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/{notification_id}/read", status_code=204)
def mark_read(notification_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = inbox(db, user).filter(Notification.id == notification_id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Announcement not found")
    if row[1] is None:
        db.add(NotificationRead(notification_id=notification_id, user_id=user.id))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            if db.get(NotificationRead, (notification_id, user.id)) is None:
                raise
