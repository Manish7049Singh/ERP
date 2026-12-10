from uuid import uuid4

from app.core.security import create_access_token
from app.main import app


class ApiChecks:
    def __init__(self, client):
        self.client = client
        self.checked = set()

    def request(self, method, template, headers=None, *, params=None, body=None, status=200, **path_params):
        template = f"/api/v1{template}"
        url = template.format(**path_params)
        response = self.client.request(method, url, headers=headers, params=params, json=body)
        assert response.status_code == status, f"{method} {url}: {response.status_code} {response.text}"
        self.checked.add((method.lower(), template))
        return response.json() if response.content else None

    def assert_all_operations_checked(self):
        methods = {"get", "post", "put", "patch", "delete"}
        operations = {
            (method, path)
            for path, definitions in app.openapi()["paths"].items()
            if path.startswith("/api/v1/")
            for method in definitions.keys() & methods
        }
        assert not (operations - self.checked), sorted(operations - self.checked)


def access(user):
    return {"Authorization": f"Bearer {create_access_token({'user_id': user.id})}"}


def test_every_versioned_operation(client, admin_user, faculty_user, student_user):
    api = ApiChecks(client)
    call = api.request
    admin, faculty, student = map(access, (admin_user, faculty_user, student_user))

    accountant_info = {"name": "Test Finance", "role": "accountant", "email": "finance@example.org", "password": "InitialPassword42"}
    call("POST", "/auth/register", admin, body=accountant_info)
    password = {"email": accountant_info["email"], "password": accountant_info["password"]}
    session = call("POST", "/auth/login", body=password)
    new_tokens = call("POST", "/auth/refresh", body={"refreshToken": session["refreshToken"]})
    accountant = {"Authorization": f"Bearer {new_tokens['accessToken']}"}
    assert call("GET", "/auth/me", accountant)["role"] == "accountant"
    assert call("GET", "/auth/users/count", admin)["total_users"] == 4
    assert call("GET", "/users/", admin)["meta"]["total"] == 4
    call("POST", "/users/me/change-password", accountant,
         body={"current_password": password["password"], "new_password": "UpdatedPassword42"}, status=204)
    call("POST", "/auth/login", body={**password, "password": "UpdatedPassword42"})
    call("POST", "/auth/logout", accountant)

    department = {"name": "Computing", "code": "CS"}
    dept = call("POST", "/departments/", admin, body=department)
    spare_dept = call("POST", "/departments/create", admin, body={"name": "Economics", "code": "EC"})
    assert call("GET", "/departments/", admin)["meta"]["total"] == 2
    assert call("GET", "/departments/{department_id}", admin, department_id=dept["id"])["name"] == "Computing"
    call("PUT", "/departments/{department_id}", admin, department_id=spare_dept["id"], body={"name": "Economics", "code": "ECO"})

    profile = {"student_id": "ST-1", "name": "Test Learner", "email": student_user.email,
               "phone": "5550101", "department": department["name"], "year": 1}
    learner = call("POST", "/students/", admin, body=profile)
    spare_student = call("POST", "/students/", admin, body={**profile, "student_id": "ST-2", "email": "spare@example.org"})
    assert call("GET", "/students/", admin, params={"search": "ST-2"})["data"][0]["id"] == spare_student["id"]
    assert call("GET", "/students/me", student)["id"] == learner["id"]
    assert call("GET", "/students/{student_id}", student, student_id=profile["student_id"])["id"] == learner["id"]
    call("PUT", "/students/{student_id}", admin, student_id=profile["student_id"], body={**profile, "year": 2})

    staff = {"faculty_id": "FC-1", "name": "Test Teacher", "email": faculty_user.email,
             "phone": "5550102", "department": department["name"], "designation": "Lecturer"}
    teacher = call("POST", "/faculty/", admin, body=staff)
    spare_staff = {**staff, "faculty_id": "FC-2", "email": "other-faculty@example.org"}
    call("POST", "/faculty/create", admin, body=spare_staff)
    assert call("GET", "/faculty/", admin, params={"search": "FC-1"})["data"][0]["id"] == teacher["id"]
    assert call("GET", "/faculty/me", faculty)["id"] == teacher["id"]
    call("GET", "/faculty/{faculty_id}", admin, faculty_id=staff["faculty_id"])
    call("PUT", "/faculty/{faculty_id}", admin, faculty_id=staff["faculty_id"], body={**staff, "designation": "Professor"})
    call("PUT", "/faculty/update/{faculty_id}", admin, faculty_id=spare_staff["faculty_id"], body=spare_staff)

    course_data = {"course_code": "CS1", "name": "Programming", "department": department["name"], "semester": 1, "credits": 5}
    course = call("POST", "/courses/", admin, body=course_data)
    spare_course = {**course_data, "course_code": "CS2", "name": "Databases"}
    call("POST", "/courses/create", admin, body=spare_course)
    assert len(call("GET", "/courses/", admin, params={"search": "Programming"})["data"]) == 1
    assert call("GET", "/courses/{course_code}", faculty, course_code=course_data["course_code"])["id"] == course["id"]
    call("PUT", "/courses/{course_code}", admin, course_code=course_data["course_code"], body={**course_data, "credits": 6})
    call("PUT", "/courses/update/{course_code}", admin, course_code=spare_course["course_code"], body=spare_course)

    subject_data = {"name": "Programming lab", "code": "CSLAB", "semester": 1, "department_id": dept["id"]}
    subject = call("POST", "/subjects/", admin, body=subject_data)
    spare_subject = call("POST", "/subjects/create", admin, body={**subject_data, "code": "CSSEM"})
    assert call("GET", "/subjects/", admin)["meta"]["total"] == 2
    assert call("GET", "/subjects/{subject_id}", student, subject_id=subject["id"])["department_id"] == dept["id"]
    call("PUT", "/subjects/{subject_id}", admin, subject_id=subject["id"], body={**subject_data, "semester": 2})

    slot = {"day": "Monday", "start_time": "09:00", "end_time": "10:00", "room": "Lab A",
            "subject_id": subject["id"], "faculty_id": teacher["id"]}
    schedule = call("POST", "/timetable/", admin, body=slot)
    second_slot = call("POST", "/timetable/create", admin, body={**slot, "day": "Thursday"})
    assert len(call("GET", "/timetable/", student)["data"]) == 2
    assert len(call("GET", "/timetable/faculty/{faculty_id}", faculty, faculty_id=teacher["id"])) == 2
    assert len(call("GET", "/timetable/student/{student_id}", student, student_id=learner["id"])) == 2
    assert call("GET", "/timetable/{entry_id}", admin, entry_id=schedule["id"])["room"] == "Lab A"
    call("PUT", "/timetable/{entry_id}", admin, entry_id=second_slot["id"], body={**slot, "day": "Friday"})

    combination = {"student_id": learner["id"], "course_id": course["id"]}
    enrolled = call("POST", "/enrollments/enroll", admin, body=combination)
    assert call("GET", "/enrollments/", student)["data"][0]["id"] == enrolled["id"]
    assert len(call("GET", "/enrollments/all", faculty)) == 1
    attendance = {"date": "2026-09-15", "status": "Present", **combination}
    row = call("POST", "/attendance/", admin, body=attendance)
    call("POST", "/attendance/mark", faculty, body={**attendance, "date": "2026-09-16"})
    roster = call("GET", "/attendance/roster/{course_id}", faculty, course_id=course["id"], params={"day": attendance["date"]})
    assert roster[0]["status"] == "Present"
    call("PUT", "/attendance/batch", faculty, body={**attendance, "records": [{"student_id": learner["id"], "status": "Late"}]})
    assert len(call("GET", "/attendance/", admin)["data"]) == 2
    assert len(call("GET", "/attendance/all", faculty)) == 2
    assert len(call("GET", "/attendance/student/{student_id}", student, student_id=learner["id"])) == 2
    assert call("GET", "/attendance/{attendance_id}", student, attendance_id=row["id"])["status"] == "Late"
    call("PUT", "/attendance/{attendance_id}", faculty, attendance_id=row["id"], body=attendance)

    marks = {**combination, "exam_type": "Final", "marks_obtained": 86}
    mark = call("POST", "/marks/", faculty, body=marks)
    second_mark = call("POST", "/marks/add", admin, body={**marks, "exam_type": "Quiz"})
    assert len(call("GET", "/marks/", faculty)["data"]) == 2
    assert len(call("GET", "/marks/all", admin)) == 2
    assert len(call("GET", "/marks/student/{student_id}", student, student_id=learner["id"])) == 2
    assert call("GET", "/marks/{mark_id}", student, mark_id=mark["id"])["marks_obtained"] == 86
    call("PUT", "/marks/{mark_id}", faculty, mark_id=mark["id"], body={**marks, "marks_obtained": 84})

    call("DELETE", "/marks/{mark_id}", faculty, mark_id=second_mark["id"])

    result = call("POST", "/results/generate/{student_id}", admin, student_id=learner["id"])
    assert result["percentage"] == 84
    assert call("GET", "/results/", student)["data"] == []
    call("POST", "/results/publish/{student_id}", admin, student_id=learner["id"])
    assert call("GET", "/results/student/{student_id}", student, student_id=learner["id"])["is_published"]
    assert call("GET", "/reports/summary", admin)["total_results"] == 1
    assert call("GET", "/reports/attendance/{student_id}", admin, student_id=learner["id"])["total_classes"] == 2
    assert call("GET", "/reports/result/{student_id}", admin, student_id=learner["id"])["percentage"] == 84
    assert call("GET", "/reports/top-performers", admin)[0]["id"] == result["id"]

    charge = {"student_id": learner["id"], "total_amount": "125.50"}
    fee = call("POST", "/fees/", accountant, body=charge)
    call("POST", "/fees/create", admin, body=charge)
    legacy_fee = call("POST", "/fees/collect", admin, body=charge)
    assert call("GET", "/fees/", student)["meta"]["total"] == 3
    assert len(call("GET", "/fees/student/{student_id}", student, student_id=learner["id"])) == 3
    call("PUT", "/fees/{fee_id}", accountant, fee_id=fee["id"], body={**charge, "total_amount": "100.00"})
    payment = call("POST", "/fees/{fee_id}/payments", accountant, fee_id=fee["id"], status=201,
                   body={"request_id": str(uuid4()), "amount": "25.00", "method": "cash"})
    assert call("GET", "/fees/{fee_id}", student, fee_id=fee["id"])["balance_amount"] == 75
    assert call("GET", "/fees/payments", accountant)["data"][0]["id"] == payment["id"]
    assert call("GET", "/fees/payments/{payment_id}", accountant, payment_id=payment["id"])["student_name"] == profile["name"]

    announcement = call("POST", "/notifications/send", admin, status=201,
                        body={"title": "Class change", "message": "Check the updated schedule.", "audience": "student"})
    assert call("GET", "/notifications/sent", admin)["meta"]["total"] == 1
    assert call("GET", "/notifications/", student)["data"][0]["is_read"] is False
    assert call("GET", "/notifications/unread-count", student)["count"] == 1
    call("PUT", "/notifications/{notification_id}/read", student, notification_id=announcement["id"], status=204)

    assert call("GET", "/dashboard/admin", admin)["total_students"] == 2
    assert call("GET", "/dashboard/stats", admin)["total_courses"] == 2
    assert call("GET", "/dashboard/faculty", faculty)["classes"] == 2
    assert call("GET", "/dashboard/student", student)["published_results"] == 1
    assert call("GET", "/dashboard/accountant", accountant)["collected"] == 25

    call("DELETE", "/enrollments/{enrollment_id}", admin, enrollment_id=enrolled["id"], status=204)
    call("DELETE", "/attendance/{attendance_id}", faculty, attendance_id=row["id"])
    call("DELETE", "/fees/{fee_id}", accountant, fee_id=legacy_fee["id"])
    call("DELETE", "/timetable/{entry_id}", admin, entry_id=schedule["id"])
    call("DELETE", "/timetable/{entry_id}", admin, entry_id=second_slot["id"])
    call("DELETE", "/subjects/{subject_id}", admin, subject_id=spare_subject["id"])
    call("DELETE", "/departments/{department_id}", admin, department_id=spare_dept["id"])
    call("DELETE", "/students/{student_id}", admin, student_id=spare_student["student_id"])
    call("DELETE", "/faculty/delete/{faculty_id}", admin, faculty_id=spare_staff["faculty_id"])
    call("DELETE", "/faculty/{faculty_id}", admin, faculty_id=staff["faculty_id"])
    call("DELETE", "/courses/delete/{course_code}", admin, course_code=spare_course["course_code"])
    empty_course = {**spare_course, "course_code": "CS3"}
    call("POST", "/courses/", admin, body=empty_course)
    call("DELETE", "/courses/{course_code}", admin, course_code=empty_course["course_code"])

    api.assert_all_operations_checked()
