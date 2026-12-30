"""
Assignment Submission Portal - Midterm Starter Project
Course: CSC418 - DevOps for Cloud Computing
Student: Ruhma (FA23-BAI-035)
"""

import json
import os
import re
from datetime import datetime, timezone
from urllib.parse import urlparse
from flask import Flask, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)

DEFAULT_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def get_data_dir() -> str:
    data_dir = os.environ.get("DATA_DIR", DEFAULT_DATA_DIR)
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def get_storage_path() -> str:
    if app.config.get("STORAGE_PATH"):
        return app.config["STORAGE_PATH"]
    return os.path.join(get_data_dir(), "submissions.json")


def load_submissions() -> list:
    path = get_storage_path()
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_submissions(submissions: list) -> None:
    path = get_storage_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(submissions, f, indent=2)
    os.replace(tmp_path, path)


def is_valid_url(url: str) -> bool:
    if not url or not isinstance(url, str):
        return False
    url = url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    if not parsed.netloc or "." not in parsed.netloc:
        return False
    if " " in url:
        return False
    return True


def validate_submission(data: dict) -> tuple[bool, list[str]]:
    """Validate submission payload and return (is_valid, errors)."""
    errors = []

    student_name = (data.get("student_name") or "").strip()
    registration_number = (data.get("registration_number") or "").strip()
    assignment_title = (data.get("assignment_title") or "").strip()
    submission_url = (data.get("submission_url") or "").strip()

    if not student_name:
        errors.append("Student name is required.")

    if not registration_number:
        errors.append("Registration number is required.")
    elif not re.match(r"^[A-Za-z0-9-]+$", registration_number):
        errors.append("Registration number contains invalid characters.")

    if not assignment_title:
        errors.append("Assignment title is required.")

    if not submission_url:
        errors.append("Submission URL is required.")
    elif not is_valid_url(submission_url):
        errors.append("Submission URL must be a valid http:// or https:// URL.")

    return len(errors) == 0, errors


def add_submission(data: dict) -> tuple[bool, dict | list[str]]:
    is_valid, errors = validate_submission(data)
    if not is_valid:
        return False, errors

    submissions = load_submissions()
    entry = {
        "id": len(submissions) + 1,
        "student_name": data["student_name"].strip(),
        "registration_number": data["registration_number"].strip().upper(),
        "assignment_title": data["assignment_title"].strip(),
        "submission_url": data["submission_url"].strip(),
        "submitted_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
    }
    submissions.append(entry)
    save_submissions(submissions)
    return True, entry


@app.route("/", methods=["GET"])
def index():
    submissions = load_submissions()
    return render_template("index.html", submissions=submissions, errors=[], form_data={}, success_message=None)


@app.route("/submit", methods=["POST"])
def submit():
    if request.is_json:
        payload = request.get_json(silent=True) or {}
        ok, result = add_submission(payload)
        if not ok:
            return jsonify({"status": "error", "errors": result}), 400
        return jsonify({"status": "success", "submission": result}), 201

    form_data = {
        "student_name": request.form.get("student_name", ""),
        "registration_number": request.form.get("registration_number", ""),
        "assignment_title": request.form.get("assignment_title", ""),
        "submission_url": request.form.get("submission_url", ""),
    }
    ok, result = add_submission(form_data)
    submissions = load_submissions()
    if not ok:
        return (
            render_template(
                "index.html",
                submissions=submissions,
                errors=result,
                form_data=form_data,
                success_message=None,
            ),
            400,
        )

    return render_template(
        "index.html",
        submissions=submissions,
        errors=[],
        form_data={},
        success_message=f"Submission saved successfully for {result['student_name']} ({result['registration_number']}).",
    ), 201


@app.route("/api/submissions", methods=["GET"])
def api_submissions():
    return jsonify({"submissions": load_submissions()}), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "assignment-submission-portal"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
