from datetime import datetime, timezone
from math import isclose

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import check_staff_student, check_student_access, faculty_profile, student_profile
from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.marks import Marks
from app.models.result import Result
from app.models.student import Student
from app.schemas.common import paginated_response

router = APIRouter()


def calculate_grade(percentage):

    if percentage >= 90:
        return "A+"
    elif percentage >= 80:
        return "A"
    elif percentage >= 70:
        return "B"
    elif percentage >= 60:
        return "C"
    elif percentage >= 50:
        return "D"
    else:
        return "F"


def marks_summary(db: Session, student_id: int) -> tuple[int, float, str]:
    count, total = db.query(func.count(Marks.id), func.sum(Marks.marks_obtained)).filter(
        Marks.student_id == student_id,
    ).one()
    if not count:
        raise HTTPException(status_code=404, detail="No marks found for this student")
    percentage = total / count
    return total, percentage, calculate_grade(percentage)


# GENERATE RESULT
@router.post("/generate/{student_id}")
def generate_result(
    student_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty"]))
):

    student = db.query(Student).filter(Student.id == student_id).with_for_update().first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    check_staff_student(db, _user, student)
    existing_result = db.query(Result).filter(
        Result.student_id == student_id
    ).first()

    # LOCK CHECK
    if existing_result and existing_result.is_published:

        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Result already published and locked")

    total_marks, percentage, grade = marks_summary(db, student_id)

    # UPDATE existing result
    if existing_result:

        existing_result.total_marks = total_marks
        existing_result.percentage = percentage
        existing_result.grade = grade

        db.commit()

        db.refresh(existing_result)
        return existing_result

    # CREATE new result
    new_result = Result(
        student_id=student_id,
        total_marks=total_marks,
        percentage=percentage,
        grade=grade
    )

    db.add(new_result)
    db.commit()
    db.refresh(new_result)
    return new_result


# GET RESULT
@router.get("/student/{student_id}")
def get_result(
    student_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student"]))
):

    check_student_access(db, _user, student_id)
    if _user.role == "faculty":
        student = db.get(Student, student_id)
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        check_staff_student(db, _user, student)
    query = db.query(Result).filter(Result.student_id == student_id)
    if _user.role == "student":
        query = query.filter(Result.is_published.is_(True))
    result = query.first()

    if not result:

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Result not found")

    return result


# PUBLISH RESULT (ADMIN ONLY)
@router.post("/publish/{student_id}")
def publish_result(
    student_id: int,
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin"]))
):

    db.query(Student.id).filter(Student.id == student_id).with_for_update().first()
    result = db.query(Result).filter(
        Result.student_id == student_id
    ).first()

    if not result:

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Result not found")

    if result.is_published:
        return result
    total, percentage, grade = marks_summary(db, student_id)
    if result.total_marks != total or result.percentage is None or not isclose(result.percentage, percentage) or result.grade != grade:
        raise HTTPException(status_code=409, detail="Marks changed after generation. Regenerate the result before publishing.")
    result.is_published = True
    result.published_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(result)
    return result



@router.get("/")
def get_results(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=500),
    db: Session = Depends(get_db),
    _user=Depends(require_roles(["admin", "faculty", "student"]))
):
    query = db.query(Result)
    if _user.role == "student":
        query = query.filter(Result.student_id == student_profile(db, _user).id, Result.is_published.is_(True))
    if _user.role == "faculty":
        query = query.filter(Result.student.has(Student.department == faculty_profile(db, _user).department))
    total = query.count()
    results = query.order_by(Result.id).offset(skip).limit(limit).all()
    return paginated_response(results, total, skip, limit)