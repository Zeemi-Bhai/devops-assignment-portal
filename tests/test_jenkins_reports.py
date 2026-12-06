import json

from receiver.server import app, validate_report
from scripts.generate_test_report import create_report


def test_junit_report_contains_real_test_results_and_is_accepted_by_receiver(
    tmp_path, monkeypatch
):
    junit_file = tmp_path / "test-results.xml"
    junit_file.write_text(
        """\
<testsuites>
  <testsuite>
    <testcase classname="tests.test_submissions" name="test_valid_submission" />
    <testcase classname="tests.test_submissions" name="test_invalid_submission">
      <failure message="assertion failed">expected valid value</failure>
    </testcase>
    <testcase classname="tests.test_submissions" name="test_skipped">
      <skipped message="not applicable" />
    </testcase>
  </testsuite>
</testsuites>
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("GIT_URL", "https://github.com/student/portal.git")
    monkeypatch.setenv("BRANCH_NAME", "main")
    monkeypatch.setenv("GIT_COMMIT", "abc123")
    monkeypatch.setenv("BUILD_TAG", "portal-12")
    monkeypatch.setenv("PYTEST_EXIT_CODE", "1")

    report = create_report(junit_file)

    assert report["repository"] == "portal"
    assert report["branch"] == "main"
    assert report["commit_sha"] == "abc123"
    assert report["run_id"] == "portal-12"
    assert report["total"] == 3
    assert report["passed"] == 1
    assert report["failed"] == 1
    assert report["status"] == "failed"
    assert report["tests"][1]["failure_message"] == "assertion failed\nexpected valid value"
    assert validate_report(report) is None

    report_file = tmp_path / "test-report.json"
    monkeypatch.setattr("receiver.server.REPORT_FILE", report_file)
    response = app.test_client().post("/report", json=report)

    assert response.status_code == 200
    assert json.loads(report_file.read_text(encoding="utf-8")) == report


def test_nonzero_pytest_exit_without_junit_test_failures_is_reported_as_failed(
    tmp_path, monkeypatch
):
    junit_file = tmp_path / "test-results.xml"
    monkeypatch.setenv("PYTEST_EXIT_CODE", "1")

    report = create_report(junit_file)

    assert report["tests"] == [
        {
            "name": "pytest.execution",
            "result": "failed",
            "failure_message": (
                "Pytest exited unsuccessfully without reporting an individual "
                "failed test. Check the Jenkins console output."
            ),
        }
    ]
    assert report["total"] == report["failed"] == 1
    assert report["passed"] == 0
    assert report["status"] == "failed"
    assert validate_report(json.loads(json.dumps(report))) is None
