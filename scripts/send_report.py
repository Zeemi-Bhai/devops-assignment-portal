import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPORT_URL = "http://127.0.0.1:5001/report"


def send_report(report_file, report_url):
    try:
        report = json.loads(report_file.read_text(encoding="utf-8"))
    except OSError as error:
        raise RuntimeError(f"Unable to read test report {report_file}: {error}") from error
    except json.JSONDecodeError as error:
        raise RuntimeError(f"Test report is not valid JSON: {error}") from error

    if not isinstance(report, dict):
        raise RuntimeError("Test report must be a JSON object.")

    request = Request(
        report_url,
        data=json.dumps(report).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=15) as response:
        if not 200 <= response.status < 300:
            raise RuntimeError(f"Report receiver returned HTTP {response.status}.")


def main():
    parser = argparse.ArgumentParser(description="Send a test report to the local receiver.")
    parser.add_argument(
        "--report",
        type=Path,
        default=PROJECT_ROOT / "test-report.json",
    )
    arguments = parser.parse_args()
    report_url = os.environ.get("REPORT_URL", DEFAULT_REPORT_URL).strip()

    try:
        send_report(arguments.report, report_url)
    except (OSError, RuntimeError, URLError) as error:
        print(f"Unable to deliver test report: {error}", file=sys.stderr)
        return 1

    print(f"Test report delivered to {report_url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
