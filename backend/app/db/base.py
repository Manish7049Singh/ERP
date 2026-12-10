from app.db.session import Base

from app.models.user import User
from app.models.student import Student
from app.models.faculty import Faculty
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.models.attendance import Attendance
from app.models.marks import Marks
from app.models.result import Result
from app.models.department import Department
from app.models.subject import Subject
from app.models.timetable import Timetable
from app.models.fees import Fee

from app.models.notification import Notification, NotificationRead
from app.models.fee_payment import FeePayment
