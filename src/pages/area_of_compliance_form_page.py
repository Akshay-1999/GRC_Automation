"""
pages/area_of_compliance_form_page.py -- Page Object for Area of Compliance Form
"""

import os
import glob
from datetime import datetime, timedelta
from typing import Optional

from playwright.sync_api import Page, TimeoutError as PWTimeoutError

from src.helpers import (
    fill_field,
    screenshot,
    screenshot_on_error,
    wait_for_page_load,
)


class AreaOfComplianceFormPage:
    def __init__(self, page: Page):
        self.page = page

    # =========================================================================
    # Section 1: Details & Description
    # =========================================================================

    def fill_details(self, name: str, description: str) -> None:
        """Fills Name and Description."""
        page = self.page
        print(f"   [>>] Filling Name: {name}")
        
        # Name field
        name_locator = page.locator("input[placeholder='Name'], input[name*='mandatory'], input#name").first
        name_locator.wait_for(state="visible", timeout=10_000)
        name_locator.click()
        name_locator.fill("")
        name_locator.type(name, delay=50)

        # Description field
        print("   [>>] Filling Description...")
        desc_locator = page.locator("textarea[placeholder='Description'], iframe.cke_wysiwyg_frame, [contenteditable='true']").first
        if desc_locator.is_visible():
            if desc_locator.evaluate("el => el.tagName.toLowerCase() === 'iframe'"):
                # It's an iframe (rich text)
                frame = desc_locator.content_frame
                body = frame.locator("body")
                body.click()
                body.fill("")
                body.type(description, delay=30)
            else:
                desc_locator.click()
                desc_locator.fill("")
                desc_locator.type(description, delay=30)
        else:
            print("   [!!] Could not find a clear description field. Trying fallback...")
            try:
                page.evaluate(f"document.querySelector('textarea').value = '{description}'")
            except Exception:
                pass

        screenshot(page, "step_aoc_details_filled")

    # =========================================================================
    # Section 2: Classification
    # =========================================================================

    def fill_classification(self) -> None:
        """Selects the first option in the Classification Type dropdown."""
        page = self.page
        print("   [>>] Selecting Classification Type...")
        
        # Set the underlying select element directly
        try:
            page.evaluate("""
                let selectEl = document.querySelector('select.AOC_TYPE') || document.querySelector('select[id*="AOC_TYPE"]');
                if (selectEl && selectEl.options.length > 1) {
                    selectEl.selectedIndex = 1; // select the first actual option
                    // Dispatch change event so select2 and Angular/React catch it
                    selectEl.dispatchEvent(new Event('change', { bubbles: true }));
                    
                    // Also try to update select2 visually if jQuery is present
                    if (window.jQuery && jQuery(selectEl).data('select2')) {
                        jQuery(selectEl).trigger('change');
                    }
                }
            """)
            print("   [OK] Selected first Classification Type via DOM.")
            page.wait_for_timeout(500)
        except Exception as e:
            print(f"   [!!] Failed to set Classification dropdown: {e}")

    # =========================================================================
    # Section 3: Validity
    # =========================================================================

    def fill_validity(self) -> None:
        """Fills Valid From (today) and Valid Until (tomorrow)."""
        page = self.page
        print("   [>>] Filling Validity dates...")
        
        today = datetime.now()
        tomorrow = today + timedelta(days=1)
        
        # Date format depends on locale, assuming MM/DD/YYYY based on typical MS setups
        today_str = today.strftime("%m/%d/%Y")
        tomorrow_str = tomorrow.strftime("%m/%d/%Y")

        valid_from = page.locator("input[placeholder*='MM/DD/YYYY'], input[placeholder='Valid From'], input[name='VALID_FROM']").first
        if valid_from.is_visible():
            valid_from.evaluate(f"el => {{ el.value = '{today_str}'; el.dispatchEvent(new Event('input', {{bubbles: true}})); el.dispatchEvent(new Event('change', {{bubbles: true}})); el.blur(); }}")
            page.wait_for_timeout(500)
            
        valid_until = page.locator("input[placeholder='Valid Until'], input[name='VALID_UNTIL']").first
        if valid_until.is_visible():
            valid_until.evaluate(f"el => {{ el.value = '{tomorrow_str}'; el.dispatchEvent(new Event('input', {{bubbles: true}})); el.dispatchEvent(new Event('change', {{bubbles: true}})); el.blur(); }}")
            page.wait_for_timeout(500)
            
        screenshot(page, "step_aoc_validity_filled")

    # =========================================================================
    # Section 4: Ownership & Security
    # =========================================================================

    def fill_ownership(self) -> None:
        """Fills Owner Organizations, Owners, and Restrict Access."""
        page = self.page
        print("   [>>] Filling Ownership and Security...")

        # 1. Owner Organizations (+ button)
        print("   [>>] Selecting Owner Organization...")
        org_section = page.locator("text='Owner Organization', [data-name*='ORGANIZATION']").locator("..").locator("..")
        plus_btn = org_section.locator("button:has-text('+'), button .icn-add").first
        if not plus_btn.is_visible():
            # Fallback for generic Add button in grids
            plus_btn = page.locator("button[title='Add'], button[data-original-title='Add']").first
            
        if plus_btn.is_visible():
            plus_btn.click()
            page.wait_for_timeout(2000)
            # Wait for modal and click first tree node
            first_node = page.locator(".modal:visible, .popup:visible, [role='dialog']:visible, .window:visible").locator("div.node-content").first
            try:
                first_node.wait_for(state="attached", timeout=10000)
                page.evaluate("""
                    let cbs = document.querySelectorAll('.modal input[type=checkbox]');
                    if(cbs.length > 1) {
                        let cb = cbs[1];
                        if (!cb.classList.contains('hideNodeInput')) cb = cbs[0];
                        cb.checked = true;
                        cb.dispatchEvent(new Event('change', {bubbles: true}));
                        cb.dispatchEvent(new Event('click', {bubbles: true}));
                    } else if (cbs.length === 1) {
                        cbs[0].checked = true;
                        cbs[0].dispatchEvent(new Event('change', {bubbles: true}));
                        cbs[0].dispatchEvent(new Event('click', {bubbles: true}));
                    }
                    let nodeIcon = document.querySelector('.modal div.node-content');
                    if(nodeIcon) nodeIcon.click();
                """)
                page.wait_for_timeout(500)
                page.locator(".modal:visible, .popup:visible, [role='dialog']:visible, .window:visible").locator("button:has-text('Done'):visible, button:has-text('Save'):visible, button:has-text('Add'):visible").first.click(force=True)
                page.wait_for_timeout(1500)
            except PWTimeoutError:
                print("   [!!] Owner Org modal or data not found.")
                page.keyboard.press("Escape")

        # 2. Owners dropdown -> Test_AllRoles
        print("   [>>] Selecting Owner (Test_AllRoles)...")
        owners_dd = page.locator("[id*='OWNERS'], [class*='OWNERS']").first
        if owners_dd.is_visible():
            owners_dd.click()
            page.wait_for_timeout(500)
            search_input = page.locator(".select2-search input").first
            if search_input.is_visible():
                search_input.fill("Test_AllRoles")
                page.wait_for_timeout(1000)
                page.keyboard.press("Enter")

        # 3. Restrict Access To -> No Restriction
        print("   [>>] Setting Restrict Access To (No Restriction)...")
        restrict_dd = page.locator("[id*='RESTRICT_ACCESS_TO'], [class*='RESTRICT_ACCESS_TO']").first
        if restrict_dd.is_visible():
            restrict_dd.click()
            page.wait_for_timeout(500)
            search_input = page.locator(".select2-search input").first
            if search_input.is_visible():
                search_input.fill("No Restriction")
                page.wait_for_timeout(500)
                page.keyboard.press("Enter")

        screenshot(page, "step_aoc_ownership_filled")

    # =========================================================================
    # Section 5: Relationships
    # =========================================================================

    def add_relationships(self) -> None:
        """Iterates through the Add dropdown to add first item of each relationship type."""
        page = self.page
        print("   [>>] Adding Relationships...")
        
        relationships = [
            "Applies to Organizations", "Assets", "Controls", "Framework References",
            "Functions", "Processes", "Products", "References", "Regulatory Bodies",
            "Requirements", "Risks", "Standards"
        ]

        # Search across the whole page or a broader container since "Add:" text might not be strictly formatted
        for rel in relationships:
            print(f"   [>>] Checking relationship: {rel}...")
            
            # Click the specific relationship link
            rel_link = page.locator(f"a:has-text('{rel}'), span:has-text('{rel}')").first
            # wait briefly to see if it becomes visible or attached
            try:
                rel_link.wait_for(state="attached", timeout=2000)
            except Exception:
                pass

            if rel_link.is_visible() or rel_link.count() > 0:
                try:
                    rel_link.click(force=True)
                except Exception:
                    print(f"      [--] Option '{rel}' found but could not click.")
                    continue
                page.wait_for_timeout(2000)
                
                # Deal with modal
                try:
                    # Wait for any modal to become visible
                    modal = page.locator(".modal:visible, .popup:visible, [role='dialog']:visible, .window:visible").first
                    modal.wait_for(state="visible", timeout=8000)
                    
                    # Check first visible tree node
                    node = modal.locator("div.node-content").first
                    try:
                        # Wait up to 10 seconds for AJAX tree to load
                        node.wait_for(state="attached", timeout=10000)
                        
                        # Definitively trigger the selection using JS on multiple possible targets
                        page.evaluate("""
                            // Force check the input
                            let cbs = document.querySelectorAll('.modal input[type=checkbox]');
                            if(cbs.length > 1) {
                                // Index 1 is often the first actual node, as index 0 might be a filter text input or something
                                let cb = cbs[1];
                                if (!cb.classList.contains('hideNodeInput')) cb = cbs[0]; // fallback
                                
                                cb.checked = true;
                                cb.dispatchEvent(new Event('change', {bubbles: true}));
                                cb.dispatchEvent(new Event('click', {bubbles: true}));
                            } else if (cbs.length === 1) {
                                cbs[0].checked = true;
                                cbs[0].dispatchEvent(new Event('change', {bubbles: true}));
                                cbs[0].dispatchEvent(new Event('click', {bubbles: true}));
                            }
                            
                            // Try to click the node visually as well
                            let nodeIcon = document.querySelector('.modal div.node-content');
                            if(nodeIcon) nodeIcon.click();
                        """)
                        page.wait_for_timeout(500)
                        
                        print(f"      [OK] Selected first {rel}.")
                    except Exception:
                        print(f"      [--] No data found for {rel}.")
                        
                    # Click Add / Done / Save
                    done_btn = modal.locator("button:has-text('Add'):visible, button:has-text('Done'):visible, button:has-text('Save'):visible").first
                    if done_btn.is_visible():
                        done_btn.click(force=True)
                    else:
                        page.keyboard.press("Escape")
                    page.wait_for_timeout(1500)
                except PWTimeoutError:
                    print(f"      [!!] Modal for {rel} did not appear.")
            else:
                print(f"      [--] Option '{rel}' not found.")

        screenshot(page, "step_aoc_relationships_filled")

    # =========================================================================
    # Section 6: Additional Details (File Upload)
    # =========================================================================

    def upload_pdf_from_downloads(self) -> None:
        """Finds the first PDF in the local Downloads folder and uploads it."""
        page = self.page
        print("   [>>] Uploading PDF from Downloads...")

        downloads_dir = os.path.expanduser("~/Downloads")
        pdf_files = glob.glob(os.path.join(downloads_dir, "*.pdf"))
        
        if not pdf_files:
            print("   [!!] No PDF files found in Downloads folder. Skipping upload.")
            return
            
        target_file = pdf_files[0]
        print(f"   [>>] Selected file: {target_file}")

        file_input = page.locator("input[type='file']").first
        
        try:
            # File inputs are often hidden in the UI (e.g. opacity 0, display none)
            # So wait for it to be attached to the DOM, not necessarily visible.
            file_input.wait_for(state="attached", timeout=5000)
            file_input.set_input_files(target_file)
            print("   [OK] File upload triggered.")
            page.wait_for_timeout(2000)
            screenshot(page, "step_aoc_file_uploaded")
        except Exception as e:
            print(f"   [!!] Failed to upload file or element not found: {e}")
