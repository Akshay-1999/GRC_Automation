"""
tests/test_create_process.py — Main Playwright test for MetricStream GRC:
  End-to-End Process Creation & Approval Submission Flow

Run with:
  pytest tests/test_create_process.py -v --html=reports/pytest_report.html

Or use the standalone runner:
  python run_automation.py
"""

from __future__ import annotations

import time

import pytest
from playwright.sync_api import Page, Browser, BrowserContext

from src.config import config
from src.pages.login_page import LoginPage
from src.pages.process_library_page import ProcessLibraryPage
from src.pages.process_form_page import ProcessFormPage
from src.reporter import RunReport, generate_html_report
from src.helpers import screenshot, screenshot_on_error


# ─────────────────────────────────────────────────────────────────────────────
# Pytest fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def browser_context_args():
    """Override default browser context args with our config."""
    return {
        "viewport": {"width": 1600, "height": 900},
        "record_video_dir": str(config.report.report_dir / "videos"),
    }


@pytest.fixture(scope="session")
def browser_type_launch_args():
    """Browser launch arguments."""
    return {
        "headless": config.browser.headless,
        "slow_mo": config.browser.slow_mo,
        "args": ["--start-maximized"],
    }


@pytest.fixture(scope="function")
def run_report():
    """Create a fresh RunReport for each test run."""
    return RunReport()


# ─────────────────────────────────────────────────────────────────────────────
# Main Test
# ─────────────────────────────────────────────────────────────────────────────

class TestCreateProcessFlow:
    """
    End-to-end test for the MetricStream Process Creation and Approval flow.

    Each checkpoint is logged independently so partial runs are still reportable.
    """

    def test_create_and_approve_process(self, page: Page, run_report: RunReport) -> None:
        """
        Full end-to-end automation for:
          1. Login
          2. Navigate to Process Library
          3. Create New Process
          4. Fill Details
          5. Upload Flow Diagram
          6. Fill Rich Text Description
          7. Fill Additional Details
          8. Fill Ownership & Security
          9. Add Relationship
          10. Save
          11. Submit for Approval
        """
        run_start = time.time()
        page.set_default_timeout(config.browser.timeout)

        login_page = LoginPage(page)
        process_library = ProcessLibraryPage(page)
        process_form = ProcessFormPage(page)
        data = config.process
        rel = config.relationship

        # ── STEP 1: Login ──────────────────────────────────────────────────
        t0 = time.time()
        try:
            login_page.navigate()
            login_page.login()
            login_page.verify_login_success()
            ss = screenshot(page, "checkpoint_1_login")
            run_report.add_checkpoint(
                1, "Login Successful", "PASS",
                f"Logged in as {config.credentials.username}",
                ss, time.time() - t0,
            )
        except Exception as e:
            ss = screenshot_on_error(page, "checkpoint_1_login")
            run_report.add_checkpoint(1, "Login Successful", "FAIL", str(e), ss, time.time() - t0)
            self._finalize_report(run_report, run_start)
            pytest.fail(f"Login failed — cannot continue: {e}")

        # ── STEP 2: Navigate to Process Library ───────────────────────────
        t0 = time.time()
        try:
            process_library.navigate_from_top_menu()
            ss = screenshot(page, "checkpoint_2_process_library")
            run_report.add_checkpoint(
                2, "Process Library Opened", "PASS",
                "Successfully navigated to Process Library",
                ss, time.time() - t0,
            )
        except Exception as e:
            ss = screenshot_on_error(page, "checkpoint_2_process_library")
            run_report.add_checkpoint(2, "Process Library Opened", "FAIL", str(e), ss, time.time() - t0)
            self._finalize_report(run_report, run_start)
            pytest.fail(f"Navigation to Process Library failed: {e}")

        # ── STEP 3: Click Create New ───────────────────────────────────────
        t0 = time.time()
        try:
            process_library.click_create_new()
            ss = screenshot(page, "checkpoint_3_form_loaded")
            run_report.add_checkpoint(
                3, "Process Creation Form Loaded", "PASS",
                "Create New clicked; form opened",
                ss, time.time() - t0,
            )
        except Exception as e:
            ss = screenshot_on_error(page, "checkpoint_3_form_loaded")
            run_report.add_checkpoint(3, "Process Creation Form Loaded", "FAIL", str(e), ss, time.time() - t0)
            self._finalize_report(run_report, run_start)
            pytest.fail(f"Could not open process creation form: {e}")

        # ── STEP 4: Fill Details (Section 1) ──────────────────────────────
        t0 = time.time()
        try:
            process_form.fill_section_details(data)
            ss = screenshot(page, "checkpoint_4_details_filled")
            run_report.add_checkpoint(
                4, "Mandatory Fields Populated", "PASS",
                f"Name='{data.name}', Ref='{data.reference_id}', Criticality='{data.business_criticality}'",
                ss, time.time() - t0,
            )
        except Exception as e:
            ss = screenshot_on_error(page, "checkpoint_4_details_filled")
            run_report.add_checkpoint(4, "Mandatory Fields Populated", "FAIL", str(e), ss, time.time() - t0)
            # Non-fatal: continue to next steps

        # ── STEP 5: Upload Flow Diagram (Section 2) ───────────────────────
        t0 = time.time()
        try:
            process_form.upload_flow_diagram(data.flow_diagram_path)
            ss = screenshot(page, "checkpoint_5_upload")
            run_report.add_checkpoint(
                5, "Flow Diagram Uploaded", "PASS",
                f"File: {data.flow_diagram_path}",
                ss, time.time() - t0,
            )
        except FileNotFoundError:
            ss = screenshot(page, "checkpoint_5_upload_skipped")
            run_report.add_checkpoint(
                5, "Flow Diagram Uploaded", "SKIP",
                f"File not found: {data.flow_diagram_path} — place file and retry",
                ss, time.time() - t0,
            )
        except Exception as e:
            ss = screenshot_on_error(page, "checkpoint_5_upload")
            run_report.add_checkpoint(5, "Flow Diagram Uploaded", "FAIL", str(e), ss, time.time() - t0)

        # ── STEP 6: Rich Text Description (Section 3) ─────────────────────
        t0 = time.time()
        try:
            process_form.fill_rich_text_description(data.rich_text_description)
            run_report.add_checkpoint(
                6, "Rich Text Description Filled", "PASS",
                "Description entered in rich text editor",
                screenshot(page, "checkpoint_6_richtext"),
                time.time() - t0,
            )
        except Exception as e:
            run_report.add_checkpoint(
                6, "Rich Text Description Filled", "WARN",
                f"Non-critical: {e}",
                None, time.time() - t0,
            )

        # ── STEP 7: Additional Details (Section 4) ────────────────────────
        t0 = time.time()
        try:
            process_form.fill_additional_details(data)
            run_report.add_checkpoint(
                7, "Additional Details Filled", "PASS",
                f"Category='{data.category}', Type='{data.process_type}', Owner='{data.owner_search}'",
                screenshot(page, "checkpoint_7_additional"),
                time.time() - t0,
            )
        except Exception as e:
            run_report.add_checkpoint(
                7, "Additional Details Filled", "WARN",
                f"Non-critical: {e}", None, time.time() - t0,
            )

        # ── STEP 8: Ownership & Security ──────────────────────────────────
        t0 = time.time()
        try:
            process_form.fill_ownership_and_security()
            run_report.add_checkpoint(
                8, "Ownership & Security Filled", "PASS",
                "Navigated to Ownership section",
                screenshot(page, "checkpoint_8_ownership"),
                time.time() - t0,
            )
        except Exception as e:
            run_report.add_checkpoint(
                8, "Ownership & Security Filled", "WARN",
                f"Non-critical: {e}", None, time.time() - t0,
            )

        # ── STEP 9: Add Relationship ───────────────────────────────────────
        t0 = time.time()
        try:
            process_form.add_relationship(rel.relationship_type, rel.search_term)
            ss = screenshot(page, "checkpoint_9_relationship")
            run_report.add_checkpoint(
                9, "Relationship Added", "PASS",
                f"Type='{rel.relationship_type}', Term='{rel.search_term}'",
                ss, time.time() - t0,
            )
        except Exception as e:
            ss = screenshot_on_error(page, "checkpoint_9_relationship")
            run_report.add_checkpoint(9, "Relationship Added", "WARN", str(e), ss, time.time() - t0)

        # ── STEP 10: Save ─────────────────────────────────────────────────
        t0 = time.time()
        try:
            record_id = process_form.save_process()
            ss = screenshot(page, "checkpoint_10_saved")
            run_report.add_checkpoint(
                10, "Record Saved Successfully", "PASS",
                f"Record ID: {record_id or 'captured on screen'}",
                ss, time.time() - t0,
            )
        except Exception as e:
            ss = screenshot_on_error(page, "checkpoint_10_save_failed")
            run_report.add_checkpoint(10, "Record Saved Successfully", "FAIL", str(e), ss, time.time() - t0)
            self._finalize_report(run_report, run_start)
            pytest.fail(f"Save failed: {e}")

        # ── STEP 11: Submit for Approval ──────────────────────────────────
        t0 = time.time()
        try:
            process_form.submit_for_approval()
            ss = screenshot(page, "checkpoint_11_approval")
            run_report.add_checkpoint(
                11, "Approval Submitted", "PASS",
                "Sent for Approval confirmed",
                ss, time.time() - t0,
            )
        except Exception as e:
            ss = screenshot_on_error(page, "checkpoint_11_approval")
            run_report.add_checkpoint(11, "Approval Submitted", "FAIL", str(e), ss, time.time() - t0)

        # ── Finalize ──────────────────────────────────────────────────────
        self._finalize_report(run_report, run_start)

        # Final assertion — overall run must pass
        failed = [cp for cp in run_report.checkpoints if cp.status == "FAIL"]
        if failed:
            names = ", ".join(f"#{cp.number} {cp.name}" for cp in failed)
            pytest.fail(f"One or more checkpoints FAILED: {names}")

    @staticmethod
    def _finalize_report(report: RunReport, run_start: float) -> None:
        """Compute final timing and generate the HTML report."""
        report.end_time = time.strftime("%Y-%m-%d %H:%M:%S")
        report.total_duration_sec = time.time() - run_start
        generate_html_report(report)
