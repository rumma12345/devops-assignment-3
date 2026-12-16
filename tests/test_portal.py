"""
Automated Test Suite for Assignment Submission Portal
Course: CSC418 - DevOps for Cloud Computing
Student: Ruhma (FA23-BAI-035)
"""

import pytest
from app import app, load_submissions


@pytest.fixture
def client(tmp_path):
    storage_file = tmp_path / "test_submissions.json"
    app.config["TESTING"] = True
    app.config["STORAGE_PATH"] = str(storage_file)
    with app.test_client() as test_client:
        yield test_client


def test_complete_details_and_valid_submission_url(client):
    """Test Case 1: Complete details and valid submission URL -> Submission is saved successfully."""
    payload = {
        "student_name": "Ruhma",
        "registration_number": "FA23-BAI-035",
        "assignment_title": "DevOps Assignment 3",
        "submission_url": "https://github.com/rumma12345/devops-assignment-3",
    }
    response = client.post("/submit", json=payload)
    assert response.status_code == 201
    body = response.get_json()
    assert body["status"] == "success"
    assert body["submission"]["registration_number"] == "FA23-BAI-035"

    saved = load_submissions()
    assert len(saved) == 1
    assert saved[0]["student_name"] == "Ruhma"
    assert saved[0]["submission_url"] == "https://github.com/rumma12345/devops-assignment-3"


def test_missing_registration_number(client):
    """Test Case 2: Missing registration number -> Submission is rejected."""
    payload = {
        "student_name": "Ruhma",
        "registration_number": "",
        "assignment_title": "DevOps Assignment 3",
        "submission_url": "https://github.com/rumma12345/devops-assignment-3",
    }
    response = client.post("/submit", json=payload)
    assert response.status_code == 400
    body = response.get_json()
    assert body["status"] == "error"
    assert any("Registration number" in err for err in body["errors"])
    assert len(load_submissions()) == 0


def test_invalid_submission_url(client):
    """Test Case 3: Invalid submission URL -> Submission is rejected and not saved."""
    payload = {
        "student_name": "Ruhma",
        "registration_number": "FA23-BAI-035",
        "assignment_title": "DevOps Assignment 3",
        "submission_url": "not-a-valid-url",
    }
    response = client.post("/submit", json=payload)
    assert response.status_code == 400
    body = response.get_json()
    assert body["status"] == "error"
    assert any("Submission URL" in err for err in body["errors"])
    assert len(load_submissions()) == 0


def test_display_saved_submissions(client):
    """Verify saved submissions are returned and displayed on the portal page."""
    payload = {
        "student_name": "Ruhma",
        "registration_number": "FA23-BAI-035",
        "assignment_title": "Jenkins Pipeline Automation",
        "submission_url": "https://github.com/rumma12345/devops-assignment-3",
    }
    post_resp = client.post("/submit", data=payload)
    assert post_resp.status_code == 201

    page_resp = client.get("/")
    assert page_resp.status_code == 200
    html = page_resp.data.decode("utf-8")
    assert "Ruhma" in html
    assert "FA23-BAI-035" in html
    assert "Jenkins Pipeline Automation" in html
