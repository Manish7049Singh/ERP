from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import find_faculty_profile, find_student_profile
from app.core.permissions import require_roles
from app.db.session import get_db
from app.models.attendance import Attendance
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.faculty import Faculty
from app.models.fees import Fee
from app.models.result import Result
from app.models.student import Student
from app.models.timetable import Timetable

router = APIRouter()


def attendance_rate(query):
    total = query.count()
    present = query.filter(func.lower(Attendance.status) == "present").count()
    return round(100 * present / total, 1) if total else 0


@router.get("/stats")
def dashboard_stats(db: Session = Depends(get_db), _user=Depends(require_roles(["admin"]))):
    return {
        "total_students": db.query(Student).count(),
        "total_faculty": db.query(Faculty).count(),
        "total_courses": db.query(Course).count(),
        "total_enrollments": db.query(Enrollment).count(),
        "total_results": db.query(Result).count(),
        "published_results": db.query(Result).filter(Result.is_published.is_(True)).count(),
        "attendance_percentage": attendance_rate(db.query(Attendance)),
    }


@router.get("/admin")
def admin_dashboard(db: Session = Depends(get_db), user=Depends(require_roles(["admin"]))):
    stats = dashboard_stats(db, user)
    return {
        **stats,
        "totalStudents": stats["total_students"],
        "totalFaculty": stats["total_faculty"],
        "totalCourses": stats["total_courses"],
        "totalEnrollments": stats["total_enrollments"],
        "recentActivities": [],
    }


@router.get("/student")
def student_dashboard(db: Session = Depends(get_db), user=Depends(require_roles(["student"]))):
    student = find_student_profile(db, user)
    if student is None:
        return {"profile_linked": False}
    return {
        "attendance": attendance_rate(db.query(Attendance).filter(Attendance.student_id == student.id)),
        "courses": db.query(Enrollment).filter(Enrollment.student_id == student.id).count(),
        "published_results": db.query(Result).filter(Result.student_id == student.id, Result.is_published.is_(True)).count(),
        "fee_balance": round(db.query(func.sum(Fee.balance_amount)).filter(Fee.student_id == student.id).scalar() or 0, 2),
    }


@router.get("/faculty")
def faculty_dashboard(db: Session = Depends(get_db), user=Depends(require_roles(["faculty"]))):
    faculty = find_faculty_profile(db, user)
    if faculty is None:
        return {"profile_linked": False}
    return {
        "classes": db.query(Timetable).filter(Timetable.faculty_id == faculty.id).count(),
        "students": db.query(Student).filter(Student.department == faculty.department).count(),
        "courses": db.query(Course).filter(Course.department == faculty.department).count(),
    }


@router.get("/accountant")
def accountant_dashboard(db: Session = Depends(get_db), _user=Depends(require_roles(["admin", "accountant"]))):
    billed, paid, balance = db.query(
        func.sum(Fee.total_amount), func.sum(Fee.paid_amount), func.sum(Fee.balance_amount),
    ).one()
    return {
        "totalFees": round(billed or 0, 2),
        "collected": round(paid or 0, 2),
        "pending": round(balance or 0, 2),
        "open_records": db.query(Fee).filter(Fee.balance_amount > 0).count(),
    }
