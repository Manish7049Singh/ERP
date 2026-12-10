from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.api.deps import check_student_access, faculty_profile, student_profile, teaching_course
from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.course import Course
from app.models.student import Student
from app.models.marks import Marks
from app.models.result import Result
from app.schemas.common import paginated_response
from app.schemas.marks import MarksCreate


router = APIRouter()


def in_department(query, db: Session, user):
    if user.role == "faculty":
        return query.filter(Marks.course.has(Course.department == faculty_profile(db, user).department))
    return query



def ensure_marks_editable(db: Session, *student_ids: int) -> None:
    targets = set(student_ids)
    students = db.query(Student.id).filter(Student.id.in_(targets)).order_by(Student.id).with_for_update().all()
    if len(students) != len(targets):
        raise HTTPException(status_code=404, detail="Student not found")
    published = db.query(Result.id).filter(
        Result.student_id.in_(targets), Result.is_published.is_(True),
    ).first()
    if published:
        raise HTTPException(status_code=409, detail="Marks are locked because the student's result is published")


# ADD MARKS
@router.post("/add")
def add_marks(
    marks: MarksCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):

    new_marks = Marks(
        student_id=marks.student_id,
        course_id=marks.course_id,
        exam_type=marks.exam_type,
        marks_obtained=marks.marks_obtained
    )

    teaching_course(db, _user, marks.course_id)
    ensure_marks_editable(db, marks.student_id)
    try:
        db.add(new_marks)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Marks already exist for this student, course and exam") from exc
    db.refresh(new_marks)

    return new_marks


@router.post("/")
def add_marks_rest(
    marks: MarksCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):
    return add_marks(marks=marks, db=db, _user=_user)


# GET ALL MARKS
@router.get("/all")
def get_all_marks(
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):

    records = in_department(db.query(Marks), db, _user).all()

    return records


@router.get("/student/{student_id}")
def get_marks_by_student(
    student_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student"]))
):
    check_student_access(db, _user, student_id)
    records = in_department(db.query(Marks), db, _user).filter(Marks.student_id == student_id).all()
    return records


@router.get("/")
def get_marks(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=500),
    student_id: int | None = None,
    course_id: int | None = None,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student"]))
):
    query = in_department(db.query(Marks), db, _user)
    if _user.role == "student":
        query = query.filter(Marks.student_id == student_profile(db, _user).id)
    if student_id is not None:
        query = query.filter(Marks.student_id == student_id)
    if course_id is not None:
        query = query.filter(Marks.course_id == course_id)

    total = query.count()
    marks = query.order_by(Marks.id).offset(skip).limit(limit).all()
    return paginated_response(marks, total, skip, limit)


@router.get("/{mark_id}")
def get_mark_by_id(
    mark_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student"]))
):
    record = db.query(Marks).filter(Marks.id == mark_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mark record not found")
    check_student_access(db, _user, record.student_id)
    if _user.role == "faculty":
        teaching_course(db, _user, record.course_id)
    return record


@router.put("/{mark_id}")
def update_marks(
    mark_id: int,
    marks: MarksCreate,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):
    record = db.query(Marks).filter(Marks.id == mark_id).with_for_update().first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mark record not found")
    teaching_course(db, _user, record.course_id)
    teaching_course(db, _user, marks.course_id)
    ensure_marks_editable(db, record.student_id, marks.student_id)

    try:
        record.student_id = marks.student_id
        record.course_id = marks.course_id
        record.exam_type = marks.exam_type
        record.marks_obtained = marks.marks_obtained
        db.commit()
        db.refresh(record)
        return record
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Marks for this student/course/exam already exist",
        ) from exc


@router.delete("/{mark_id}")
def delete_marks(
    mark_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):
    record = db.query(Marks).filter(Marks.id == mark_id).with_for_update().first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mark record not found")
    teaching_course(db, _user, record.course_id)

    ensure_marks_editable(db, record.student_id)
    db.delete(record)
    db.commit()
    return {"success": True}