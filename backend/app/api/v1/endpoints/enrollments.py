from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import student_profile
from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.student import Student
from app.schemas.common import paginated_response
from app.schemas.enrollment import EnrollmentCreate

router = APIRouter()


@router.post("/enroll")
def enroll_student(
    enrollment: EnrollmentCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin"])),
):
    if not db.get(Student, enrollment.student_id) or not db.get(Course, enrollment.course_id):
        raise HTTPException(status_code=404, detail="Student or course not found")
    record = Enrollment(**enrollment.model_dump())
    db.add(record)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="This student is already enrolled in the course") from exc
    db.refresh(record)
    return record


@router.get("/all")
def get_all_enrollments(db: Session = Depends(get_db), _user=Depends(require_roles(["admin", "faculty"]))):
    return db.query(Enrollment).order_by(Enrollment.id).all()


@router.get("/")
def get_enrollments(
    skip: int = Query(0, ge=0), limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db), user=Depends(require_roles(["admin", "faculty", "student"])),
):
    query = db.query(Enrollment, Student.name, Course.name).join(Student).join(Course)
    if user.role == "student":
        query = query.filter(Enrollment.student_id == student_profile(db, user).id)
    rows = query.order_by(Enrollment.id.desc()).offset(skip).limit(limit).all()
    return paginated_response([
        {"id": item.id, "student_id": item.student_id, "course_id": item.course_id,
         "student_name": student, "course_name": course}
        for item, student, course in rows
    ], query.count(), skip, limit)


@router.delete("/{enrollment_id}", status_code=204)
def remove_enrollment(enrollment_id: int, db: Session = Depends(get_db), _user=Depends(require_roles(["admin"]))):
    record = db.get(Enrollment, enrollment_id)
    if not record:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    db.delete(record)
    db.commit()
