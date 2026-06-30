"""
pages/process_library_page.py -- Step-by-step navigation page object.

Current step: After login, click the 'Operational Risk' button.
Next steps will be added as the user provides instructions.
"""

from __future__ import annotations

from playwright.sync_api import Page, TimeoutError as PWTimeoutError

from src.helpers import (
    screenshot,
    screenshot_on_error,
    wait_for_page_load,
)


class ProcessLibraryPage:
    """
    Handles step-by-step navigation after login.
    Each method represents one confirmed, tested navigation step.
    """

    # ── Locators (confirmed from live MetricStream instance) ─────────────────
    # "GRC Libraries" button in the top nav
    GRC_LIBRARIES_SELECTORS = [
        "text='GRC Libraries'",
        "a:has-text('GRC Libraries')",
        "button:has-text('GRC Libraries')",
        "[title='GRC Libraries']",
    ]

    # Forms dropdown button on the Manage page
    FORMS_BUTTON = "button:has-text('Forms')"

    # Area of Compliance item inside the Forms dropdown
    AREA_OF_COMPLIANCE_LINK = "a[data-name='MS_GRC_AREA_OF_COMPLIANCE']"

    def __init__(self, page: Page):
        self.page = page

    # ──────────────────────────────────────────────────────────────────────────
    # STEP 1 (after login): Click GRC Libraries
    # ──────────────────────────────────────────────────────────────────────────

    def click_grc_libraries(self) -> None:
        """
        Click the 'GRC Libraries' button in the top navigation menu.
        """
        page = self.page
        print("   [>>] Looking for 'GRC Libraries' button...")

        clicked = False
        
        # Try finding it directly
        for selector in self.GRC_LIBRARIES_SELECTORS:
            try:
                el = page.locator(selector).first
                if el.is_visible():
                    el.click()
                    clicked = True
                    print(f"   [OK] Clicked 'GRC Libraries' directly using: {selector}")
                    break
            except Exception:
                continue

        if not clicked:
            # Last resort: JavaScript click
            try:
                page.evaluate("""
                    const els = [...document.querySelectorAll('a, button, li, span')];
                    const target = els.find(el =>
                        el.textContent.trim() === 'GRC Libraries' ||
                        el.getAttribute('title') === 'GRC Libraries'
                    );
                    if (target) target.click();
                    else throw new Error('GRC Libraries element not found in DOM');
                """)
                clicked = True
                print("   [OK] Clicked 'GRC Libraries' via JavaScript fallback.")
            except Exception as e:
                screenshot_on_error(page, "grc_libraries_not_found")
                raise RuntimeError(
                    f"Could not find 'GRC Libraries' button. "
                    f"Please check the page and update the selector. Error: {e}"
                )

        # Wait for page to respond after click
        try:
            wait_for_page_load(page)
        except Exception:
            pass
        page.wait_for_timeout(2_000)
        print(f"   URL after click: {page.url}")

    # ──────────────────────────────────────────────────────────────────────────
    # STEP 2: Click Forms Dropdown -> Area of Compliance
    # ──────────────────────────────────────────────────────────────────────────

    def click_forms_and_select_area_of_compliance(self) -> None:
        """
        Click the 'Forms' button, then select 'Area of Compliance'.
        """
        page = self.page

        print("   [>>] Clicking 'Forms' dropdown...")
        forms_btn = page.locator(self.FORMS_BUTTON).first
        forms_btn.wait_for(state="visible", timeout=10_000)
        forms_btn.click()
        page.wait_for_timeout(800)

        print("   [>>] Clicking 'Area of Compliance' in Forms dropdown...")
        aoc_link = page.locator(self.AREA_OF_COMPLIANCE_LINK).first
        aoc_link.wait_for(state="visible", timeout=10_000)
        aoc_link.click()
        
        try:
            wait_for_page_load(page)
        except Exception:
            pass
        page.wait_for_timeout(1_500)
        print(f"   URL after selecting Area of Compliance: {page.url}")
        screenshot(page, "step_area_of_compliance_form_loaded")

    # ──────────────────────────────────────────────────────────────────────────
    # Alias used by run_automation.py
    # ──────────────────────────────────────────────────────────────────────────

    def navigate_from_top_menu(self) -> None:
        """Called by run_automation.py — runs the confirmed navigation steps."""
        self.click_grc_libraries()
        self.click_forms_and_select_area_of_compliance()

    def click_create_new(self) -> None:
        """
        Placeholder for next step. User will provide instructions.
        Currently just takes a screenshot of current state.
        """
        screenshot(self.page, "step_after_area_of_compliance")
        print("[OK] Checkpoint 3 -- Area of Compliance form is active.")
