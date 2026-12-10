import pytest


def create(client, headers, resource, body):
    response = client.post(f"/api/v1/{resource}/", headers=headers, json=body)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize(
    ("resource", "key", "payload"),
    [
        ("students", "student_id", {"name": "QA Student", "email": "student@example.org", "phone": "5550100", "department": "Science", "year": 1}),
        ("faculty", "faculty_id", {"name": "QA Faculty", "email": "faculty@example.org", "phone": "5550100", "department": "Science", "designation": "Lecturer"}),
        ("courses", "course_code", {"name": "QA Course", "department": "Science", "semester": 1, "credits": 4}),
    ],
)
def test_admin_can_edit_record_codes(client, auth_headers, resource, key, payload):
    original = create(client, auth_headers, resource, {key: "OLD", **payload})
    response = client.put(f"/api/v1/{resource}/OLD", headers=auth_headers, json={key: "NEW", **payload})
    assert response.status_code == 200
    assert response.json()[key] == "NEW"
    result = client.get(f"/api/v1/{resource}/NEW", headers=auth_headers)
    assert result.json()["id"] == original["id"]


def create_linked_records(client, headers):
    dept = create(client, headers, "departments", {"name": "Science", "code": "SCI"})
    student = create(client, headers, "students", {
        "student_id": "QA-1", "name": "QA Student", "email": "learner@example.org", "phone": "5550100",
        "department": dept["name"], "year": 1,
    })
    course = create(client, headers, "courses", {
        "course_code": "COURSE-1", "name": "Study Skills", "department": dept["name"], "semester": 1, "credits": 3,
    })
    return dept, student, course


def test_department_rename_keeps_directory_records_linked(client, auth_headers):
    dept, student, course = create_linked_records(client, auth_headers)
    response = client.put(f"/api/v1/departments/{dept['id']}", headers=auth_headers, json={"name": "Natural Sciences", "code": "SCI"})
    assert response.status_code == 200
    learner = client.get(f"/api/v1/students/{student['student_id']}", headers=auth_headers).json()
    subject = client.get(f"/api/v1/courses/{course['course_code']}", headers=auth_headers).json()
    assert learner["department"] == subject["department"] == "Natural Sciences"


def test_directory_search_matches_course_code(client, auth_headers):
    _, _, course = create_linked_records(client, auth_headers)
    response = client.get("/api/v1/courses/", headers=auth_headers, params={"search": course["course_code"]})
    assert [row["id"] for row in response.json()["data"]] == [course["id"]]


def test_deleting_linked_records_preserves_enrollments(client, auth_headers):
    dept, student, course = create_linked_records(client, auth_headers)
    pair = {"student_id": student["id"], "course_id": course["id"]}
    assert client.post("/api/v1/enrollments/enroll", headers=auth_headers, json=pair).status_code == 200
    for resource, key in (("departments", dept["id"]), ("students", student["student_id"]), ("courses", course["course_code"])):
        response = client.delete(f"/api/v1/{resource}/{key}", headers=auth_headers)
        assert response.status_code == 409, response.text
    assert client.get("/api/v1/enrollments/", headers=auth_headers).json()["meta"]["total"] == 1


def test_published_result_prevents_mark_changes(client, auth_headers):
    _, student, course = create_linked_records(client, auth_headers)
    pair = {"student_id": student["id"], "course_id": course["id"]}
    data = {**pair, "exam_type": "Final", "marks_obtained": 80}
    record = create(client, auth_headers, "marks", data)
    for action in ("generate", "publish"):
        assert client.post(f"/api/v1/results/{action}/{student['id']}", headers=auth_headers).is_success
    response = client.put(f"/api/v1/marks/{record['id']}", headers=auth_headers, json={**data, "marks_obtained": 92})
    assert response.status_code == 409
    response = client.delete(f"/api/v1/marks/{record['id']}", headers=auth_headers)
    assert response.status_code == 409
    response = client.post("/api/v1/marks/", headers=auth_headers, json={**data, "exam_type": "Second assessment"})
    assert response.status_code == 409


def test_unlinked_role_dashboard_has_setup_status(client, faculty_user, student_user):
    from app.core.security import create_access_token

    for role, user in (("faculty", faculty_user), ("student", student_user)):
        token = create_access_token({"user_id": user.id})
        response = client.get(f"/api/v1/dashboard/{role}", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        assert response.json()["profile_linked"] is False


def test_stale_draft_requires_regeneration(client, auth_headers):
    _, student, course = create_linked_records(client, auth_headers)
    data = {"student_id": student["id"], "course_id": course["id"], "exam_type": "Final", "marks_obtained": 80}
    record = create(client, auth_headers, "marks", data)
    generate = f"/api/v1/results/generate/{student['id']}"
    publish = f"/api/v1/results/publish/{student['id']}"
    assert client.post(generate, headers=auth_headers).is_success
    assert client.put(f"/api/v1/marks/{record['id']}", headers=auth_headers, json={**data, "marks_obtained": 92}).is_success
    assert client.post(publish, headers=auth_headers).status_code == 409
    assert client.post(generate, headers=auth_headers).is_success
    assert client.post(publish, headers=auth_headers).json()["percentage"] == 92
