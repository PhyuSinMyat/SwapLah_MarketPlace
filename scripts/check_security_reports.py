"""Fail the pipeline if any GitLab security report has a Critical/High finding.

Run in the `security-gate` CI stage, after SAST, Secret Detection, and
Dependency Scanning have produced their reports in the previous stage.
"""
import json
import sys

REPORT_PATHS = [
    "gl-sast-report.json",
    "gl-secret-detection-report.json",
    "gl-dependency-scanning-report.json",
]

BLOCKING_SEVERITIES = {"Critical", "High"}


def blocking_findings(path):
    """Return this report's vulnerabilities at Critical/High severity.

    A missing file means that scan didn't run in this pipeline (e.g. it was
    skipped for the language/stage) — treated as no findings, not an error.
    """
    try:
        with open(path, encoding="utf-8") as report_file:
            report = json.load(report_file)
    except FileNotFoundError:
        return []

    return [
        vulnerability
        for vulnerability in report.get("vulnerabilities", [])
        if vulnerability.get("severity") in BLOCKING_SEVERITIES
    ]


def main():
    """Print every blocking finding across all reports; exit 1 if any exist."""
    any_blocking = False

    for path in REPORT_PATHS:
        findings = blocking_findings(path)
        if not findings:
            continue

        any_blocking = True
        print(f"{path}: {len(findings)} blocking finding(s)")
        for finding in findings:
            name = finding.get("name") or finding.get("message") or "(unnamed)"
            location = finding.get("location", {})
            file_line = f"{location.get('file')}:{location.get('start_line')}"
            rule_ids = ",".join(
                identifier.get("value", "")
                for identifier in finding.get("identifiers", [])
            )
            print(f"  - [{finding.get('severity')}] {file_line} ({rule_ids}) {name}")

    if any_blocking:
        print("Critical/High severity findings detected — failing the pipeline.")
        sys.exit(1)

    print("No Critical/High severity findings in SAST / Secret Detection / "
          "Dependency Scanning reports.")


if __name__ == "__main__":
    main()
