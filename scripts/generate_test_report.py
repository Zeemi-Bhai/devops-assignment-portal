import argparse
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def git_value(*arguments):
    completed = subprocess.run(
        ["git", *arguments],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return completed.stdout.strip() if completed.returncode == 0 else ""


def repository_name():
    repository_url = os.environ.get("GIT_URL", "").strip()
    if repository_url:
        path = urlparse(repository_url).path.rstrip("/")
        if path:
            return path.rsplit("/", 1)[-1].removesuffix(".git")
    return PROJECT_ROOT.name


def collect_ci_metadata():
    timestamp = datetime.now(timezone.utc).isoformat()
    branch = (
        os.environ.get("BRANCH_NAME")
        or os.environ.get("GIT_BRANCH")
        or git_value("branch", "--show-current")
        or "unknown"
    )
    if branch.startswith("origin/"):
        branch = branch.removeprefix("origin/")

    return {
        "repository": repository_name(),
        "branch": branch,
        "commit_sha": os.environ.get("GIT_COMMIT") or git_value("rev-parse", "HEAD") or "unknown",
        "run_id": os.environ.get("BUILD_TAG")
        or os.environ.get("BUILD_NUMBER")
        or f"local-{timestamp}",
        "timestamp": timestamp,
    }


def collect_test_results(junit_file):
    results = []

    exit_code = os.environ.get("PYTEST_EXIT_CODE", "0")
    if junit_file.is_file():
        root = ET.parse(junit_file).getroot()
        for case in root.iter("testcase"):
            failure = case.find("failure")
            error = case.find("error")
            skipped = case.find("skipped")
            problem = failure if failure is not None else error
            if problem is not None:
                result = "failed"
                details = [
                    problem.get("message", "").strip(),
                    (problem.text or "").strip(),
                ]
                failure_message = "\n".join(part for part in details if part) or None
            elif skipped is not None:
                result = "skipped"
                failure_message = None
            else:
                result = "passed"
                failure_message = None

            classname = case.get("classname", "").strip()
            name = case.get("name", "").strip()
            results.append(
                {
                    "name": f"{classname}::{name}" if classname else name,
                    "result": result,
                    "failure_message": failure_message,
                }
            )
    elif exit_code == "0":
        raise FileNotFoundError(f"JUnit report not found: {junit_file}")

    if exit_code != "0" and not any(item["result"] == "failed" for item in results):
        results.append(
            {
                "name": "pytest.execution",
                "result": "failed",
                "failure_message": (
                    "Pytest exited unsuccessfully without reporting an individual "
                    "failed test. Check the Jenkins console output."
                ),
            }
        )
    return results


def create_report(junit_file):
    tests = collect_test_results(junit_file)
    passed = sum(test["result"] == "passed" for test in tests)
    failed = sum(test["result"] == "failed" for test in tests)
    return {
        **collect_ci_metadata(),
        "tests": tests,
        "total": len(tests),
        "passed": passed,
        "failed": failed,
        "status": "failed" if failed else "passed",
    }


def main():
    parser = argparse.ArgumentParser(description="Build a JSON report from pytest JUnit XML.")
    parser.add_argument("--junitxml", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()

    try:
        report = create_report(arguments.junitxml)
        arguments.output.write_text(
            json.dumps(report, indent=2) + "\n",
            encoding="utf-8",
        )
    except (OSError, ET.ParseError, ValueError) as error:
        print(f"Unable to generate test report: {error}", file=sys.stderr)
        return 1

    print(
        f"Generated {arguments.output}: {report['total']} tests, "
        f"{report['passed']} passed, {report['failed']} failed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
