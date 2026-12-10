from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import or_

from app.api.deps import check_staff_student, faculty_profile, student_profile
from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.student import Student
from app.schemas.common import paginated_response
from app.schemas.student import StudentCreate

router = APIRouter()


def lookup_student(db: Session, key: str) -> Student | None:
    student = db.query(Student).filter(Student.student_id == key).first()
    if student is None and key.isascii() and key.isdecimal() and len(key) <= 10:
        student_id = int(key)
        if str(student_id) == key and student_id <= 2_147_483_647:
            return db.get(Student, student_id)
    return student


@router.post("/")
def create_student(
    student: StudentCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin"]))
):
    try:
        new_student = Student(
            student_id=student.student_id,
            name=student.name,
            email=student.email,
            phone=student.phone,
            department=student.department,
            year=student.year
        )
        db.add(new_student)
        db.commit()
        db.refresh(new_student)
        return new_student
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Student with this email or ID already exists",
        ) from exc


@router.get("/")
def get_students(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=500),
    search: str = Query(default=None),
    email: str = Query(default=None),
    department: str = Query(default=None),
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "accountant"]))
):

    query = db.query(Student)
    if _user.role == "faculty":
        query = query.filter(Student.department == faculty_profile(db, _user).department)

    # SEARCH
    if search:

        query = query.filter(
            or_(Student.name.ilike(f"%{search}%"), Student.student_id.ilike(f"%{search}%"), Student.email.ilike(f"%{search}%"))
        )
    if email:
        query = query.filter(Student.email == email)
    if department:
        query = query.filter(Student.department == department)

    total = query.count()
    students = query.order_by(Student.id).offset(skip).limit(limit).all()
    return paginated_response(students, total, skip, limit)


@router.get("/me")
def get_own_student_profile(
    db: Session = Depends(get_db), user=Depends(require_roles(["student"])),
):
    return student_profile(db, user)


@router.get("/{student_id}")
def get_student_by_id(
    student_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student", "accountant"]))
):
    student = lookup_student(db, student_id)
    if not student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")
    if _user.role == "student" and student.id != student_profile(db, _user).id:
        raise HTTPException(status_code=403, detail="You can only access your own student profile")
    check_staff_student(db, _user, student)
    return student


@router.put("/{student_id}")
def update_student(
    student_id: str,
    student: StudentCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin"]))
):
    db_student = lookup_student(db, student_id)
    if not db_student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    try:
        db_student.student_id = student.student_id
        db_student.name = student.name
        db_student.email = student.email
        db_student.phone = student.phone
        db_student.department = student.department
        db_student.year = student.year
        db.commit()
        db.refresh(db_student)
        return db_student
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Student with this email or ID already exists",
        ) from exc


@router.delete("/{student_id}")
def delete_student(
    student_id: str,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin"]))
):
    db_student = lookup_student(db, student_id)
    if not db_student:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

    linked = db.query(Student.id).filter(Student.id == db_student.id, or_(
        Student.enrollments.any(), Student.attendance_records.any(), Student.marks.any(),
        Student.fees.any(), Student.results.any(),
    )).first()
    if linked:
        raise HTTPException(status_code=409, detail="This student has linked academic or fee records")
    db.delete(db_student)
    db.commit()
    return {"success": True}