from fastapi import Depends, Header, HTTPException, status
from jose import JWTError, jwt
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models.course import Course
from app.models.faculty import Faculty
from app.models.student import Student
from app.models.user import User


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing access token")
    try:
        payload = jwt.decode(authorization.split(" ", 1)[1], settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token") from exc

    user_id = payload.get("user_id")
    user = db.get(User, user_id) if isinstance(user_id, int) and payload.get("type") == "access" else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token")
    return user


def find_student_profile(db: Session, user: User) -> Student | None:
    return db.query(Student).filter(func.lower(Student.email) == user.email.lower()).first()


def student_profile(db: Session, user: User) -> Student:
    profile = find_student_profile(db, user)
    if not profile:
        raise HTTPException(status_code=404, detail="No student profile is linked to this account")
    return profile


def find_faculty_profile(db: Session, user: User) -> Faculty | None:
    return db.query(Faculty).filter(func.lower(Faculty.email) == user.email.lower()).first()


def faculty_profile(db: Session, user: User) -> Faculty:
    profile = find_faculty_profile(db, user)
    if not profile:
        raise HTTPException(status_code=404, detail="No faculty profile is linked to this account")
    return profile


def check_student_access(db: Session, user: User, student_id: int) -> None:
    if user.role == "student" and student_profile(db, user).id != student_id:
        raise HTTPException(status_code=403, detail="You can only access your own student records")


def teaching_course(db: Session, user: User, course_id: int) -> Course:
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if user.role == "faculty" and course.department != faculty_profile(db, user).department:
        raise HTTPException(status_code=403, detail="Course belongs to a different department")
    return course


def check_staff_student(db: Session, user: User, student: Student) -> None:
    if user.role == "faculty" and student.department != faculty_profile(db, user).department:
        raise HTTPException(status_code=403, detail="Student belongs to a different department")
