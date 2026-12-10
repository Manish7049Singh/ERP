from uuid import uuid4

from app.core.security import create_access_token, create_refresh_token
from app.models.course import Course
from app.models.department import Department
from app.models.subject import Subject
from app.models.faculty import Faculty
from app.models.student import Student
from app.models.user import User


def access(user):
    return {"Authorization": f"Bearer {create_access_token({'user_id': user.id})}"}


def add_student(db, name, code, email):
    student = Student(name=name, student_id=code, email=email, department="Computer Science", year=1)
    db.add(student)
    db.flush()
    return student


def test_provisioning_and_token_types(client, admin_user, student_user):
    account = {"name": "New Accountant", "email": "accountant@example.org", "role": "accountant", "password": "StrongPassword14"}
    assert client.post("/api/v1/auth/register", json=account).status_code == 401
    assert client.post("/api/v1/auth/register", json=account, headers=access(student_user)).status_code == 403
    assert client.post("/api/v1/auth/register", json=account, headers=access(admin_user)).status_code == 200
    session = client.post("/api/v1/auth/login", json={"email": account["email"], "password": account["password"]}).json()
    assert session["user"]["role"] == "accountant"
    headers = {"Authorization": f"Bearer {session['accessToken']}"}
    assert client.get("/api/v1/dashboard/accountant", headers=headers).status_code == 200
    assert client.get("/api/v1/dashboard/admin", headers=headers).status_code == 403
    assert client.get("/api/v1/reports/summary").status_code == 401
    refresh_only = {"Authorization": f"Bearer {create_refresh_token({'user_id': admin_user.id})}"}
    assert client.get("/api/v1/auth/me", headers=refresh_only).status_code == 401
    assert client.get("/api/v1/users/", headers=refresh_only).status_code == 401


def test_academic_workflow_and_student_visibility(client, db_session, admin_user, faculty_user, student_user):
    student = add_student(db_session, "Linked Student", "S01", student_user.email)
    peer = add_student(db_session, "Peer Student", "S02", "other@example.org")
    course = Course(course_code="CS101", name="Computing", department="Computer Science", semester=1, credits=4)
    db_session.add_all([course, Faculty(faculty_id="F01", name="Instructor", email=faculty_user.email, department=course.department, phone="5550100", designation="Lecturer")])
    db_session.commit()
    admin, faculty, own = access(admin_user), access(faculty_user), access(student_user)
    enrollment = {"student_id": student.id, "course_id": course.id}
    enroll = "/api/v1/enrollments/enroll"
    assert client.post(enroll, headers=admin, json=enrollment).status_code == 200
    assert client.post(enroll, headers=admin, json=enrollment).status_code == 409
    student_enrollments = client.get("/api/v1/enrollments/", headers=own).json()["data"]
    assert [row["course_name"] for row in student_enrollments] == ["Computing"]

    day = "2026-09-14"
    roster = f"/api/v1/attendance/roster/{course.id}"
    response = client.get(roster, headers=faculty, params={"day": day})
    assert response.json() == [{"id": student.id, "name": student.name, "roll_number": "S01", "status": None}]
    batch = {"course_id": course.id, "date": day, "records": [{"student_id": student.id, "status": "Present"}]}
    assert client.put("/api/v1/attendance/batch", headers=faculty, json=batch).json() == {"saved": 1}
    batch["records"].append({"student_id": peer.id, "status": "Late"})
    assert client.put("/api/v1/attendance/batch", headers=faculty, json=batch).status_code == 422
    attendance = client.get("/api/v1/attendance/", headers=own).json()["data"]
    assert attendance[0]["course_name"] == "Computing"
    assert client.get(f"/api/v1/attendance/student/{peer.id}", headers=own).status_code == 403
    assert client.get(f"/api/v1/students/{peer.student_id}", headers=own).status_code == 403

    mark = {**enrollment, "exam_type": "Final", "marks_obtained": 86}
    assert client.post("/api/v1/marks/", headers=faculty, json=mark).status_code == 200
    assert client.post(f"/api/v1/results/generate/{student.id}", headers=admin).json()["grade"] == "A"
    assert client.get("/api/v1/results/", headers=own).json()["data"] == []
    assert client.post(f"/api/v1/results/publish/{student.id}", headers=admin).status_code == 200
    dashboard = client.get("/api/v1/dashboard/student", headers=own).json()
    assert (dashboard["attendance"], dashboard["courses"], dashboard["published_results"]) == (100, 1, 1)


def test_announcements_have_role_visibility_and_per_user_read_state(client, admin_user, faculty_user, student_user):
    payload = {"title": "Exam schedule", "message": "Check your department timetable.", "audience": "student"}
    faculty, student = access(faculty_user), access(student_user)
    assert client.post("/api/v1/notifications/send", headers=faculty, json=payload).status_code == 403
    notification = client.post("/api/v1/notifications/send", headers=access(admin_user), json=payload)
    assert notification.status_code == 201
    read_url = f"/api/v1/notifications/{notification.json()['id']}/read"
    assert client.put(read_url, headers=faculty).status_code == 404
    assert client.get("/api/v1/notifications/unread-count", headers=student).json() == {"count": 1}
    for _ in range(2):
        assert client.put(read_url, headers=student).status_code == 204
    assert client.get("/api/v1/notifications/unread-count", headers=student).json() == {"count": 0}
    assert client.get("/api/v1/notifications/", headers=student).json()["data"][0]["is_read"] is True


def test_payment_receipt_and_retry(client, db_session, admin_user, student_user):
    student = add_student(db_session, "Billed Student", "S01", student_user.email)
    peer = add_student(db_session, "Other Student", "S02", "other@example.org")
    accountant = User(name="Accounts", email="accounts@example.org", password="unused", role="accountant")
    db_session.add(accountant)
    db_session.commit()
    admin, finance, own = access(admin_user), access(accountant), access(student_user)
    bill_url = "/api/v1/fees/"
    fee = client.post(bill_url, headers=admin, json={"student_id": student.id, "total_amount": 125.50}).json()
    peer_fee = client.post(bill_url, headers=admin, json={"student_id": peer.id, "total_amount": 60}).json()
    payment_url = f"{bill_url}{fee['id']}/payments"
    payload = {"request_id": str(uuid4()), "amount": "25.50", "method": "cash"}
    payment = client.post(payment_url, headers=finance, json=payload)
    assert payment.status_code == 201
    duplicate = client.post(payment_url, headers=finance, json=payload)
    assert duplicate.json()["id"] == payment.json()["id"]
    changed = client.post(payment_url, headers=finance, json={**payload, "amount": "20.00"})
    assert changed.status_code == 409
    receipt = client.get(f"{bill_url}payments/{payment.json()['id']}", headers=finance)
    assert receipt.json()["student_name"] == "Billed Student"
    items = client.get(bill_url, headers=own).json()["data"]
    assert [(item["id"], item["balance_amount"]) for item in items] == [(fee["id"], 100)]
    assert client.get(f"{bill_url}{peer_fee['id']}", headers=own).status_code == 403
    assert client.delete(f"{bill_url}{fee['id']}", headers=finance).status_code == 409


def test_timetable_visibility_and_overlap(client, db_session, admin_user, faculty_user, student_user):
    add_student(db_session, "Linked", "S01", student_user.email)
    faculty = Faculty(
        faculty_id="F01", name="Instructor", email=faculty_user.email, phone="5550100",
        designation="Lecturer", department="Computer Science",
    )
    department = Department(name="Computer Science", code="CS")
    db_session.add_all([faculty, department])
    db_session.flush()
    subject = Subject(name="Software Engineering", code="CS101", semester=1, department_id=department.id)
    db_session.add(subject)
    db_session.commit()

    admin, student = access(admin_user), access(student_user)
    url = "/api/v1/timetable/"
    slot = {"day": "Monday", "start_time": "09:00", "end_time": "10:00", "room": "R1",
            "subject_id": subject.id, "faculty_id": faculty.id}
    assert client.post(url, headers=admin, json=slot).status_code == 200
    overlap = {**slot, "start_time": "09:30", "end_time": "10:30", "room": "R2"}
    assert client.post(url, headers=admin, json=overlap).status_code == 409
    assert client.get(url, headers=student).json()["data"][0]["subject_name"] == "Software Engineering"
