from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.api.deps import check_student_access, faculty_profile, student_profile
from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.department import Department
from app.models.faculty import Faculty
from app.models.student import Student
from app.models.subject import Subject
from app.models.timetable import Timetable
from app.schemas.common import paginated_response
from app.schemas.timetable import TimetableCreate

router = APIRouter()


def student_schedule(query, student: Student):
    return query.filter(
        Timetable.subject_id.in_(select(Subject.id).join(Department).where(
            func.lower(Department.name) == (student.department or "").lower(),
        )),
    )


def visible_schedule(query, db: Session, user):
    if user.role == "student":
        return student_schedule(query, student_profile(db, user))
    if user.role == "faculty":
        return query.filter(Timetable.faculty_id == faculty_profile(db, user).id)
    return query



def validate_slot(db: Session, timetable: TimetableCreate, except_id: int | None = None):
    faculty = db.get(Faculty, timetable.faculty_id)
    subject = db.get(Subject, timetable.subject_id)
    if not faculty or not subject:
        raise HTTPException(status_code=404, detail="Subject or faculty member not found")
    conflicts = db.query(Timetable.id).filter(
        Timetable.day == timetable.day,
        func.substr(Timetable.start_time, 1, 5) < timetable.end_time[:5],
        func.substr(Timetable.end_time, 1, 5) > timetable.start_time[:5],
        or_(Timetable.faculty_id == timetable.faculty_id, func.lower(Timetable.room) == timetable.room.strip().lower()),
    )
    if except_id is not None:
        conflicts = conflicts.filter(Timetable.id != except_id)
    if conflicts.first():
        raise HTTPException(status_code=409, detail="The room or faculty member already has a class in this time slot")


@router.post("/create")
def create_timetable(
    timetable: TimetableCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin"]))
):

    validate_slot(db, timetable)
    new_entry = Timetable(
        day=timetable.day,
        start_time=timetable.start_time,
        end_time=timetable.end_time,
        room=timetable.room.strip(),
        subject_id=timetable.subject_id,
        faculty_id=timetable.faculty_id
    )

    try:
        db.add(new_entry)
        db.commit()
        db.refresh(new_entry)
        return new_entry
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Invalid subject_id or faculty_id") from exc


@router.post("/")
def create_timetable_rest(
    timetable: TimetableCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin"]))
):
    return create_timetable(timetable=timetable, db=db)


@router.get("/")
def get_timetable(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=500),
    faculty_id: int = Query(default=None),
    subject_id: int = Query(default=None),
    day: str = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student"]))
):
    query = visible_schedule(db.query(Timetable, Subject.name.label("subject_name"), Faculty.name.label("faculty_name")).outerjoin(Subject, Subject.id == Timetable.subject_id).outerjoin(Faculty, Faculty.id == Timetable.faculty_id), db, _user)
    if faculty_id is not None:
        query = query.filter(Timetable.faculty_id == faculty_id)
    if subject_id is not None:
        query = query.filter(Timetable.subject_id == subject_id)
    if day:
        query = query.filter(Timetable.day.ilike(day))

    total = query.count()
    days = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    weekday = case({day: index for index, day in enumerate(days)}, value=Timetable.day, else_=len(days))
    timetable = query.order_by(weekday, Timetable.start_time, Timetable.id).offset(skip).limit(limit).all()
    return paginated_response([
        {field: getattr(entry, field) for field in ("id", "day", "start_time", "end_time", "room", "subject_id", "faculty_id")}
        | {"subject_name": subject, "faculty_name": faculty}
        for entry, subject, faculty in timetable
    ], total, skip, limit)


@router.get("/faculty/{faculty_id}")
def get_timetable_by_faculty(
    faculty_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):
    return visible_schedule(db.query(Timetable), db, _user).filter(Timetable.faculty_id == faculty_id).all()


@router.get("/student/{student_id}")
def get_timetable_by_student(
    student_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student"]))
):
    check_student_access(db, _user, student_id)
    student = db.get(Student, student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student_schedule(visible_schedule(db.query(Timetable), db, _user), student).all()


@router.get("/{entry_id}")
def get_timetable_entry(
    entry_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student"]))
):
    entry = visible_schedule(db.query(Timetable), db, _user).filter(Timetable.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Timetable entry not found")
    return entry


@router.put("/{entry_id}")
def update_timetable(
    entry_id: int,
    timetable: TimetableCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin"]))
):
    entry = db.query(Timetable).filter(Timetable.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Timetable entry not found")

    validate_slot(db, timetable, except_id=entry_id)
    try:
        entry.day = timetable.day
        entry.start_time = timetable.start_time
        entry.end_time = timetable.end_time
        entry.room = timetable.room.strip()
        entry.subject_id = timetable.subject_id
        entry.faculty_id = timetable.faculty_id
        db.commit()
        db.refresh(entry)
        return entry
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Invalid subject/faculty or conflicting day/time/room",
        ) from exc


@router.delete("/{entry_id}")
def delete_timetable(
    entry_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin"]))
):
    entry = db.query(Timetable).filter(Timetable.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Timetable entry not found")

    db.delete(entry)
    db.commit()
    return {"success": True}