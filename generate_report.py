"""
Generates a structured JSON test report from actual pytest JUnit XML output.
Used by Jenkins Pipeline (Stage 5: Generate Report).
"""

import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone


def get_git_commit() -> str:
    env_commit = os.environ.get("GIT_COMMIT", "").strip()
    if env_commit:
        return env_commit[:12]
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return out or "unknown"
    except Exception:
        return "unknown"


def generate_report(junit_xml_path: str = "test-results.xml", output_json_path: str = "test-report.json") -> dict:
    tests_detail = []
    total = 0
    passed = 0
    failed = 0
    errors = 0
    skipped = 0

    if os.path.exists(junit_xml_path):
        tree = ET.parse(junit_xml_path)
        root = tree.getroot()
        suites = root.findall("testsuite") if root.tag == "testsuites" else [root]

        for suite in suites:
            for testcase in suite.findall("testcase"):
                total += 1
                name = testcase.attrib.get("name", "unknown")
                classname = testcase.attrib.get("classname", "")
                duration = float(testcase.attrib.get("time", 0.0))

                failure_el = testcase.find("failure")
                error_el = testcase.find("error")
                skipped_el = testcase.find("skipped")

                if failure_el is not None:
                    status = "FAILED"
                    failed += 1
                    message = failure_el.attrib.get("message", (failure_el.text or "").strip())
                elif error_el is not None:
                    status = "ERROR"
                    errors += 1
                    message = error_el.attrib.get("message", (error_el.text or "").strip())
                elif skipped_el is not None:
                    status = "SKIPPED"
                    skipped += 1
                    message = skipped_el.attrib.get("message", "")
                else:
                    status = "PASSED"
                    passed += 1
                    message = ""

                tests_detail.append({
                    "name": name,
                    "classname": classname,
                    "status": status,
                    "duration_seconds": duration,
                    "message": message,
                })

    overall_status = "PASSED" if (total > 0 and failed == 0 and errors == 0) else "FAILED"

    report = {
        "student_name": "Ruhma",
        "registration_number": "FA23-BAI-035",
        "job_name": os.environ.get("JOB_NAME", "fa23-bai-035-assignment-pipeline"),
        "build_number": os.environ.get("BUILD_NUMBER", "local"),
        "agent_name": os.environ.get("NODE_NAME", "local"),
        "git_commit": get_git_commit(),
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "overall_status": overall_status,
        "summary": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "skipped": skipped,
        },
        "tests": tests_detail,
    }

    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(
        f"Generated JSON report at {output_json_path}: {overall_status} "
        f"(total={total}, passed={passed}, failed={failed}, errors={errors})"
    )
    return report


if __name__ == "__main__":
    xml_in = sys.argv[1] if len(sys.argv) > 1 else "test-results.xml"
    json_out = sys.argv[2] if len(sys.argv) > 2 else "test-report.json"
    generate_report(xml_in, json_out)
