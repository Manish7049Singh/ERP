from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.api.deps import check_student_access, faculty_profile, student_profile, teaching_course
from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.attendance import Attendance
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.student import Student
from app.schemas.common import paginated_response
from app.schemas.attendance import AttendanceBatch, AttendanceCreate

router = APIRouter()


def in_department(query, db: Session, user):
    if user.role == "faculty":
        return query.filter(Attendance.course.has(Course.department == faculty_profile(db, user).department))
    return query



@router.get("/roster/{course_id}")
def attendance_roster(
    course_id: int, day: date, db: Session = Depends(get_db),
    user=Depends(require_roles(["admin", "faculty"])),
):
    teaching_course(db, user, course_id)
    records = db.query(Student.id, Student.name, Student.student_id, Attendance.status).join(
        Enrollment, Enrollment.student_id == Student.id,
    ).outerjoin(Attendance, (Attendance.student_id == Student.id) & (
        Attendance.course_id == course_id
    ) & (Attendance.date == day)).filter(Enrollment.course_id == course_id).order_by(Student.name, Student.id).all()
    return [{"id": student_id, "name": name, "roll_number": code, "status": status} for student_id, name, code, status in records]


@router.put("/batch")
def save_attendance_batch(
    payload: AttendanceBatch, db: Session = Depends(get_db),
    user=Depends(require_roles(["admin", "faculty"])),
):
    teaching_course(db, user, payload.course_id)
    roster_ids = {item.student_id for item in payload.records}
    if len(roster_ids) != len(payload.records):
        raise HTTPException(status_code=422, detail="Each student can only appear once")
    enrolled = {row[0] for row in db.query(Enrollment.student_id).filter(
        Enrollment.course_id == payload.course_id, Enrollment.student_id.in_(roster_ids),
    )}
    if enrolled != roster_ids:
        raise HTTPException(status_code=422, detail="One or more students are not enrolled in this course")
    existing = {item.student_id: item for item in db.query(Attendance).filter(
        Attendance.course_id == payload.course_id, Attendance.date == payload.date, Attendance.student_id.in_(roster_ids),
    ).all()}
    for decision in payload.records:
        entry = existing.get(decision.student_id)
        if entry:
            entry.status = decision.status
        else:
            db.add(Attendance(
                student_id=decision.student_id, course_id=payload.course_id, date=payload.date, status=decision.status,
            ))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Attendance changed while saving. Reload the roster and try again.") from exc
    return {"saved": len(payload.records)}


# MARK ATTENDANCE
@router.post("/mark")
def mark_attendance(
    attendance: AttendanceCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):

    new_attendance = Attendance(
        student_id=attendance.student_id,
        course_id=attendance.course_id,
        date=attendance.date,
        status=attendance.status
    )

    teaching_course(db, _user, attendance.course_id)
    if not db.get(Student, attendance.student_id):
        raise HTTPException(status_code=404, detail="Student not found")
    try:
        db.add(new_attendance)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Attendance already exists for this student, course and date") from exc
    db.refresh(new_attendance)

    return new_attendance


@router.post("/")
def mark_attendance_rest(
    attendance: AttendanceCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):
    return mark_attendance(attendance=attendance, db=db, _user=_user)


# GET ATTENDANCE
@router.get("/all")
def get_all_attendance(
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):

    records = in_department(db.query(Attendance), db, _user).all()

    return records



@router.get("/")
def get_attendance(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=500),
    student_id: int | None = None,
    course_id: int | None = None,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student"]))
):
    query = db.query(Attendance, Course.name.label("course_name"), Student.name.label("student_name")).outerjoin(Course, Course.id == Attendance.course_id).outerjoin(Student, Student.id == Attendance.student_id)
    query = in_department(query, db, _user)
    if _user.role == "student":
        query = query.filter(Attendance.student_id == student_profile(db, _user).id)
    if student_id is not None:
        query = query.filter(Attendance.student_id == student_id)
    if course_id is not None:
        query = query.filter(Attendance.course_id == course_id)

    total = query.count()
    attendance = query.order_by(Attendance.id).offset(skip).limit(limit).all()
    rows = [
        {"id": record.id, "student_id": record.student_id, "course_id": record.course_id,
         "date": record.date, "status": record.status, "course_name": course, "student_name": student}
        for record, course, student in attendance
    ]
    return paginated_response(rows, total, skip, limit)


@router.get("/student/{student_id}")
def get_attendance_by_student(
    student_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student"]))
):
    check_student_access(db, _user, student_id)
    return in_department(db.query(Attendance), db, _user).filter(Attendance.student_id == student_id).all()


@router.get("/{attendance_id}")
def get_attendance_by_id(
    attendance_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student"]))
):
    record = db.query(Attendance).filter(Attendance.id == attendance_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")
    check_student_access(db, _user, record.student_id)
    if _user.role == "faculty":
        teaching_course(db, _user, record.course_id)
    return record


@router.put("/{attendance_id}")
def update_attendance(
    attendance_id: int,
    attendance: AttendanceCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):
    record = db.query(Attendance).filter(Attendance.id == attendance_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")
    teaching_course(db, _user, record.course_id)
    teaching_course(db, _user, attendance.course_id)
    if not db.get(Student, attendance.student_id):
        raise HTTPException(status_code=404, detail="Student not found")

    try:
        record.student_id = attendance.student_id
        record.course_id = attendance.course_id
        record.date = attendance.date
        record.status = attendance.status
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Attendance for this student/course/date already exists",
        ) from exc


@router.delete("/{attendance_id}")
def delete_attendance(
    attendance_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):
    record = db.query(Attendance).filter(Attendance.id == attendance_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attendance record not found")
    teaching_course(db, _user, record.course_id)

    db.delete(record)
    db.commit()
    return {"success": True}