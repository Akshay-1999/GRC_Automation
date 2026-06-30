"""
run_automation.py - Standalone runner for the MetricStream GRC automation.
Launches Playwright directly (no pytest needed) for simple execution.

Usage:
  python run_automation.py
"""

from __future__ import annotations

import io
import sys
import time
from pathlib import Path

# Force UTF-8 output on Windows terminals (avoids UnicodeEncodeError with cp1252)
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

from playwright.sync_api import sync_playwright

# Make sure src/ is importable
sys.path.insert(0, str(Path(__file__).parent))

from src.config import config
from src.pages.login_page import LoginPage
from src.pages.process_library_page import ProcessLibraryPage
from src.pages.process_form_page import ProcessFormPage
from src.pages.area_of_compliance_form_page import AreaOfComplianceFormPage
from src.reporter import RunReport, generate_html_report
from src.helpers import screenshot, screenshot_on_error


def run() -> None:
    """Execute the full GRC automation flow."""
    print("=" * 60)
    print("  MetricStream GRC Automation -- Process Creation Flow")
    print("=" * 60)
    print(f"  Target URL  : {config.credentials.url}")
    print(f"  Username    : {config.credentials.username}")
    print(f"  Headless    : {config.browser.headless}")
    print(f"  Report Dir  : {config.report.report_dir}")
    print("=" * 60 + "\n")

    run_report = RunReport()
    run_start = time.time()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=config.browser.headless,
            slow_mo=config.browser.slow_mo,
            args=["--start-maximized", "--ignore-certificate-errors"],
        )
        context = browser.new_context(
            viewport={"width": 1600, "height": 900},
            ignore_https_errors=True,
            record_video_dir=str(config.report.report_dir / "videos"),
        )
        page = context.new_page()
        page.set_default_timeout(config.browser.timeout)

        login_page = LoginPage(page)
        process_library = ProcessLibraryPage(page)
        process_form = ProcessFormPage(page)
        data = config.process
        rel = config.relationship

        try:
            # ── 1. Login ──────────────────────────────────────────────────
            t0 = time.time()
            try:
                login_page.navigate()
                login_page.login()
                login_page.verify_login_success()
                run_report.add_checkpoint(
                    1, "Login Successful", "PASS",
                    f"Logged in as {config.credentials.username}",
                    screenshot(page, "checkpoint_1"), time.time() - t0,
                )
            except Exception as e:
                run_report.add_checkpoint(
                    1, "Login Successful", "FAIL", str(e),
                    screenshot_on_error(page, "checkpoint_1"), time.time() - t0,
                )
                raise SystemExit(f"FATAL: Login failed - {e}")

            # ── 2. Navigate to Process Library & Open Form ------------------
            t0 = time.time()
            try:
                process_library.navigate_from_top_menu()
                run_report.add_checkpoint(
                    2, "Process Library / Create Form Reached", "PASS",
                    "GRC Libraries -> Forms -> Process navigated",
                    screenshot(page, "checkpoint_2"), time.time() - t0,
                )
            except Exception as e:
                run_report.add_checkpoint(
                    2, "Process Library / Create Form Reached", "FAIL", str(e),
                    screenshot_on_error(page, "checkpoint_2"), time.time() - t0,
                )
                raise SystemExit(f"FATAL: Navigation failed - {e}")

            aoc_form = AreaOfComplianceFormPage(page)

            # ── 4. Fill Details & Description ---------------------------------
            t0 = time.time()
            try:
                aoc_form.fill_details(name="Estuate-demo", description="test-case des")
                run_report.add_checkpoint(4, "Details Filled", "PASS", "Name and Description filled", None, time.time() - t0)
            except Exception as e:
                run_report.add_checkpoint(4, "Details Filled", "FAIL", str(e), screenshot_on_error(page, "checkpoint_4"), time.time() - t0)

            # ── 5. Classification ---------------------------------------------
            t0 = time.time()
            try:
                aoc_form.fill_classification()
                run_report.add_checkpoint(5, "Classification Filled", "PASS", "First choice selected", None, time.time() - t0)
            except Exception as e:
                run_report.add_checkpoint(5, "Classification Filled", "FAIL", str(e), screenshot_on_error(page, "checkpoint_5"), time.time() - t0)

            # ── 6. Validity ---------------------------------------------------
            t0 = time.time()
            try:
                aoc_form.fill_validity()
                run_report.add_checkpoint(6, "Validity Filled", "PASS", "Today and Tomorrow set", None, time.time() - t0)
            except Exception as e:
                run_report.add_checkpoint(6, "Validity Filled", "FAIL", str(e), screenshot_on_error(page, "checkpoint_6"), time.time() - t0)

            # ── 7. Ownership & Security ---------------------------------------
            t0 = time.time()
            try:
                aoc_form.fill_ownership()
                run_report.add_checkpoint(7, "Ownership Filled", "PASS", "Owner Orgs, Owners, Restrict Access set", None, time.time() - t0)
            except Exception as e:
                run_report.add_checkpoint(7, "Ownership Filled", "FAIL", str(e), screenshot_on_error(page, "checkpoint_7"), time.time() - t0)

            # ── 8. Relationships ----------------------------------------------
            t0 = time.time()
            try:
                aoc_form.add_relationships()
                run_report.add_checkpoint(8, "Relationships Added", "PASS", "Iterated through dropdowns", None, time.time() - t0)
            except Exception as e:
                run_report.add_checkpoint(8, "Relationships Added", "FAIL", str(e), screenshot_on_error(page, "checkpoint_8"), time.time() - t0)

            # ── 9. Additional Details (File Upload) ---------------------------
            t0 = time.time()
            try:
                aoc_form.upload_pdf_from_downloads()
                run_report.add_checkpoint(9, "File Uploaded", "PASS", "PDF from Downloads uploaded", None, time.time() - t0)
            except Exception as e:
                run_report.add_checkpoint(9, "File Uploaded", "FAIL", str(e), screenshot_on_error(page, "checkpoint_9"), time.time() - t0)

            # ── 10. Pause for Review ------------------------------------------
            print("\n[OK] Form filled. Pausing for user review. Script will exit cleanly.")
            screenshot(page, "final_form_state")

        finally:
            context.close()
            browser.close()

            run_report.end_time = time.strftime("%Y-%m-%d %H:%M:%S")
            run_report.total_duration_sec = time.time() - run_start
            report_path = generate_html_report(run_report)

            # Summary
            passed = run_report.pass_count
            failed = run_report.fail_count
            total = len(run_report.checkpoints)
            print(f"\n{'='*60}")
            print(f"  RESULT : {run_report.overall_status}")
            print(f"  Passed : {passed}/{total}")
            print(f"  Failed : {failed}/{total}")
            print(f"  Report : {report_path}")
            print(f"{'='*60}\n")

            if run_report.overall_status == "FAIL":
                sys.exit(1)


def _run_step(page, report: RunReport, num: int, name: str, fn, *args, fatal: bool = True, **kwargs) -> None:
    """Helper to run a step, catch errors, and log to the report."""
    t0 = time.time()
    try:
        fn(*args, **kwargs)
        report.add_checkpoint(
            num, name, "PASS", "",
            screenshot(page, f"checkpoint_{num}"), time.time() - t0,
        )
    except Exception as e:
        status = "FAIL" if fatal else "WARN"
        report.add_checkpoint(
            num, name, status, str(e),
            screenshot_on_error(page, f"checkpoint_{num}"), time.time() - t0,
        )
        if fatal:
            raise SystemExit(f"FATAL at checkpoint {num} ({name}): {e}")


if __name__ == "__main__":
    run()
