"""Provision and sign in a disposable student account in a local development database."""

import argparse
from getpass import getpass
from uuid import uuid4

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--admin-email", default="admin@college.edu")
    args = parser.parse_args()

    with httpx.Client(base_url="http://localhost:8000/api/v1", timeout=10) as client:
        sign_in = client.post("/auth/login", json={
            "email": args.admin_email,
            "password": getpass("Local administrator password: "),
        })
        sign_in.raise_for_status()
        test_user = {
            "name": "Local Smoke Test",
            "email": f"local-smoke-{uuid4().hex[:10]}@example.org",
            "password": uuid4().hex,
            "role": "student",
        }
        headers = {"Authorization": f"Bearer {sign_in.json()['accessToken']}"}
        client.post("/auth/register", headers=headers, json=test_user).raise_for_status()

        student_session = client.post("/auth/login", json={
            "email": test_user["email"], "password": test_user["password"],
        })
        student_session.raise_for_status()
        assert student_session.json()["user"]["role"] == "student"
        print(f"Provisioning and sign-in passed for {test_user['email']}.")


if __name__ == "__main__":
    main()
