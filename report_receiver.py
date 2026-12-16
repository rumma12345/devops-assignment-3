"""
Local Flask Report Receiver (runs on host machine outside Docker)
Listens on 0.0.0.0:5001 and receives JSON test reports from Jenkins Agent
via http://host.docker.internal:5001/report

Student: Ruhma (FA23-BAI-035)
"""

import json
import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request

app = Flask(__name__)

REPORTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "received_reports")
os.makedirs(REPORTS_DIR, exist_ok=True)


@app.route("/report", methods=["POST"])
def receive_report():
    report = request.get_json(silent=True)
    if not report or not isinstance(report, dict):
        return jsonify({"status": "error", "message": "Invalid JSON payload"}), 400

    received_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    report["received_at"] = received_at

    build_num = str(report.get("build_number", "unknown")).replace("/", "_")
    overall_status = report.get("overall_status", "UNKNOWN")
    summary = report.get("summary", {})

    filename = f"report_build_{build_num}_{overall_status.lower()}.json"
    filepath = os.path.join(REPORTS_DIR, filename)
    latest_path = os.path.join(REPORTS_DIR, "latest_report.json")

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    with open(latest_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("=" * 70, flush=True)
    print(f"[REPORT RECEIVED] {received_at}", flush=True)
    print(f"  Job Name    : {report.get('job_name')}", flush=True)
    print(f"  Build #     : {build_num}", flush=True)
    print(f"  Agent Name  : {report.get('agent_name')}", flush=True)
    print(f"  Status      : {overall_status}", flush=True)
    print(f"  Results     : total={summary.get('total')}, passed={summary.get('passed')}, failed={summary.get('failed')}", flush=True)
    print(f"  Saved To    : {filepath}", flush=True)
    print("=" * 70, flush=True)

    return jsonify({
        "status": "received",
        "saved_file": filename,
        "overall_status": overall_status,
        "build_number": build_num,
    }), 200


@app.route("/reports", methods=["GET"])
def list_reports():
    files = sorted(f for f in os.listdir(REPORTS_DIR) if f.endswith(".json"))
    reports = []
    for fname in files:
        if fname == "latest_report.json":
            continue
        with open(os.path.join(REPORTS_DIR, fname), "r", encoding="utf-8") as f:
            reports.append({"file": fname, "report": json.load(f)})
    return jsonify({"count": len(reports), "reports": reports}), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "local-report-receiver", "port": 5001}), 200


if __name__ == "__main__":
    print("Starting Local Report Receiver on http://0.0.0.0:5001/report ...", flush=True)
    app.run(host="0.0.0.0", port=5001, debug=False)
