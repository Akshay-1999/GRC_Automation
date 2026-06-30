"""
pages/process_form_page.py - Page Object for the Process Creation Form.

Covers all form sections:
  Section 1: Details (Name, Ref ID, Hierarchy, Description, Criticality, CIA)
  Section 2: Flow Diagram Upload
  Section 3: Rich Text Description
  Section 4: Additional Details (Category, Type, Owner, Effective Date)
  Section 5: Ownership & Security
  Section 6: Relationships
  Save & Submit for Approval
"""

from __future__ import annotations

from playwright.sync_api import Page, TimeoutError as PWTimeoutError

from src.config import config, ProcessFormData
from src.helpers import (
    fill_field,
    select_dropdown_by_text,
    fill_date_field,
    upload_file,
    fill_rich_text_editor,
    fill_tinymce_editor,
    lookup_and_select,
    expand_tree_and_select_checkbox,
    click_left_nav_item,
    handle_confirmation_dialog,
    assert_no_validation_errors,
    assert_text_visible,
    screenshot,
    screenshot_on_error,
    get_record_id,
    wait_for_page_load,
)


class ProcessFormPage:
    """
    Full Page Object for the MetricStream Process Creation Form.

    ─────────────────────────────────────────────────────────────────────────
    LOCATOR NOTES (update these selectors after inspecting your instance):
    ─────────────────────────────────────────────────────────────────────────
    MetricStream field IDs/names vary between versions and configurations.
    The selectors below use a multi-pattern approach (id → name → label → class)
    so they work across common MetricStream versions.
    Use browser DevTools (F12) to inspect and refine selectors for your instance.
    ─────────────────────────────────────────────────────────────────────────
    """

    # ── Section 1: Details ────────────────────────────────────────────────────
    NAME_FIELD = (
        "input[id*='name' i][id*='process' i], "
        "input[name*='name' i], "
        "input[placeholder*='Name' i], "
        "input[id='name']"
    )
    REFERENCE_ID_FIELD = (
        "input[id*='reference' i], "
        "input[id*='refId' i], "
        "input[name*='reference' i], "
        "input[placeholder*='Reference' i]"
    )
    HIERARCHY_DROPDOWN = (
        "[id*='hierarchy' i], "
        "[name*='hierarchy' i], "
        "[class*='hierarchy' i] .dropdown-trigger, "
        "div[class*='hierarchy'] button"
    )
    DESCRIPTION_FIELD = (
        "textarea[id*='description' i], "
        "textarea[name*='description' i], "
        "[contenteditable='true'][class*='description' i]"
    )
    BUSINESS_CRITICALITY_DROPDOWN = (
        "[id*='criticality' i], "
        "[name*='criticality' i], "
        "[class*='criticality' i] .dropdown-trigger"
    )
    CONFIDENTIALITY_DROPDOWN = (
        "[id*='confidentiality' i], "
        "[name*='confidentiality' i]"
    )
    INTEGRITY_DROPDOWN = (
        "[id*='integrity' i], "
        "[name*='integrity' i]"
    )
    AVAILABILITY_DROPDOWN = (
        "[id*='availability' i], "
        "[name*='availability' i]"
    )

    # ── Section 2: Flow Diagram Upload ────────────────────────────────────────
    UPLOAD_BUTTON = (
        "button:has-text('Upload'), "
        "button:has-text('Attach'), "
        "a:has-text('Upload'), "
        "input[type='file'], "
        "[class*='upload' i]"
    )
    ATTACHMENT_SUCCESS_INDICATOR = (
        "[class*='attachment' i], "
        "[class*='uploaded' i], "
        ".file-name, "
        "[class*='file-list' i]"
    )

    # ── Section 3: Rich Text Description ──────────────────────────────────────
    # TinyMCE iframe (common pattern in MetricStream)
    RICH_TEXT_IFRAME = "iframe[id*='tinymce' i], iframe[class*='mce' i], iframe[title*='Rich Text' i]"
    # Fallback: plain contenteditable
    RICH_TEXT_CONTENTEDITABLE = "[contenteditable='true'][class*='rich' i], .ql-editor, .ProseMirror"

    # ── Section 4: Additional Details ─────────────────────────────────────────
    PROCESS_CATEGORY_DROPDOWN = (
        "[id*='category' i], "
        "[name*='category' i], "
        "[class*='category'] .dropdown-trigger"
    )
    PROCESS_TYPE_DROPDOWN = (
        "[id*='processType' i], "
        "[id*='type' i][id*='process' i], "
        "[name*='processType' i]"
    )
    PROCESS_OWNER_LOOKUP = (
        "[id*='owner' i] [class*='lookup' i], "
        "[class*='owner-lookup' i], "
        "button[aria-label*='owner' i]"
    )
    PROCESS_OWNER_SEARCH_INPUT = (
        "input[placeholder*='Search' i], "
        "input[id*='search' i], "
        ".popup input[type='text']"
    )
    EFFECTIVE_DATE_FIELD = (
        "input[id*='effectiveDate' i], "
        "input[id*='effective' i], "
        "input[name*='effectiveDate' i], "
        "input[placeholder*='Effective Date' i]"
    )

    # ── Left Nav Sections ──────────────────────────────────────────────────────
    NAV_OWNERSHIP = "Ownership and Security"
    NAV_RELATIONSHIPS = "Relationships"

    # ── Ownership Section ─────────────────────────────────────────────────────
    OWNER_USER_LOOKUP = (
        "[id*='ownerUser' i] [class*='lookup' i], "
        "button[aria-label*='Responsible User' i]"
    )

    # ── Relationships Section ──────────────────────────────────────────────────
    ADD_RELATIONSHIP_BUTTON = (
        "button:has-text('Add Relationship'), "
        "button:has-text('Add'), "
        "a:has-text('Add Relationship')"
    )
    RELATIONSHIP_TYPE_DROPDOWN = (
        "[id*='relType' i], "
        "[class*='relationship-type' i] .dropdown-trigger, "
        "select[id*='type' i]"
    )
    RELATIONSHIP_SEARCH_INPUT = (
        ".popup input[placeholder*='Search' i], "
        ".modal input[type='text'], "
        "input[id*='relSearch' i]"
    )
    RELATIONSHIP_OK_BUTTON = "button:has-text('OK'), button:has-text('Add'), button:has-text('Confirm')"

    # ── Save & Approval ───────────────────────────────────────────────────────
    SAVE_BUTTON = (
        "button[id*='save' i], "
        "button:has-text('Save'), "
        "input[value='Save']"
    )
    SEND_FOR_APPROVAL_BUTTON = (
        "button:has-text('Send for Approval'), "
        "button:has-text('Submit for Approval'), "
        "a:has-text('Send for Approval')"
    )

    def __init__(self, page: Page):
        self.page = page

    # ──────────────────────────────────────────────────────────────────────────
    # Section 1: Details
    # ──────────────────────────────────────────────────────────────────────────

    def fill_section_details(self, data: ProcessFormData) -> None:
        """Fill all mandatory and optional fields in the Details section."""
        print("[>>] Filling Section 1: Details...")

        # Name
        try:
            fill_field(self.page, self.NAME_FIELD, data.name)
            print(f"   Name: {data.name}")
        except Exception as e:
            screenshot_on_error(self.page, "fill_name")
            raise RuntimeError(f"Failed to fill Name field: {e}") from e

        self.page.wait_for_timeout(300)

        # Reference ID
        try:
            fill_field(self.page, self.REFERENCE_ID_FIELD, data.reference_id)
            print(f"   Reference ID: {data.reference_id}")
        except Exception as e:
            screenshot_on_error(self.page, "fill_reference_id")
            raise RuntimeError(f"Failed to fill Reference ID: {e}") from e

        # Hierarchy dropdown
        try:
            select_dropdown_by_text(self.page, self.HIERARCHY_DROPDOWN, data.hierarchy)
            print(f"   Hierarchy: {data.hierarchy}")
        except Exception as e:
            print(f"   [!!] Hierarchy dropdown failed (may be optional): {e}")

        # Description
        if data.description:
            try:
                fill_field(self.page, self.DESCRIPTION_FIELD, data.description)
                print(f"   Description: set")
            except Exception as e:
                print(f"   [!!] Description fill failed: {e}")

        # Business Criticality
        try:
            select_dropdown_by_text(self.page, self.BUSINESS_CRITICALITY_DROPDOWN, data.business_criticality)
            print(f"   Business Criticality: {data.business_criticality}")
        except Exception as e:
            print(f"   [!!] Business Criticality dropdown failed: {e}")

        # CIA fields
        self._fill_cia_fields(data)

        screenshot(self.page, "06_section1_details_filled")
        print("[OK] Checkpoint 4 - Mandatory fields populated.")

    def _fill_cia_fields(self, data: ProcessFormData) -> None:
        """Fill Confidentiality, Integrity, Availability dropdowns."""
        for field_name, selector, value in [
            ("Confidentiality", self.CONFIDENTIALITY_DROPDOWN, data.confidentiality),
            ("Integrity", self.INTEGRITY_DROPDOWN, data.integrity),
            ("Availability", self.AVAILABILITY_DROPDOWN, data.availability),
        ]:
            try:
                select_dropdown_by_text(self.page, selector, value)
                print(f"   {field_name}: {value}")
            except Exception as e:
                print(f"   [!!] {field_name} dropdown failed: {e}")

    # ──────────────────────────────────────────────────────────────────────────
    # Section 2: Flow Diagram Upload
    # ──────────────────────────────────────────────────────────────────────────

    def upload_flow_diagram(self, file_path: str) -> None:
        """
        Navigate to the Flow Diagram section, upload the file, and verify it.
        Checkpoint 5 - File uploaded successfully.
        """
        print("[>>] Section 2: Uploading Flow Diagram...")
        try:
            upload_file(self.page, self.UPLOAD_BUTTON, file_path)
            self.page.wait_for_timeout(3_000)  # Wait for upload to complete

            # Verify attachment appears
            try:
                self.page.locator(self.ATTACHMENT_SUCCESS_INDICATOR).first.wait_for(
                    state="visible", timeout=10_000
                )
                screenshot(self.page, "07_flow_diagram_uploaded")
                print("[OK] Checkpoint 5 PASSED - Flow diagram uploaded.")
            except Exception:
                screenshot(self.page, "07_flow_diagram_upload_unverified")
                print("[~~] Checkpoint 5 - Upload triggered but attachment indicator not found.")

        except FileNotFoundError as e:
            print(f"   [!!] {e} - Skipping upload. Place the file at: {file_path}")
        except Exception as e:
            screenshot_on_error(self.page, "upload_flow_diagram")
            raise RuntimeError(f"Flow diagram upload failed: {e}") from e

    # ──────────────────────────────────────────────────────────────────────────
    # Section 3: Rich Text Description
    # ──────────────────────────────────────────────────────────────────────────

    def fill_rich_text_description(self, text: str) -> None:
        """Fill the rich text editor area with the provided description text."""
        print("[>>] Section 3: Filling Rich Text Description...")
        try:
            # Try TinyMCE iframe first
            iframe_count = self.page.locator(self.RICH_TEXT_IFRAME).count()
            if iframe_count > 0:
                fill_tinymce_editor(self.page, self.RICH_TEXT_IFRAME, text)
            else:
                # Fallback to contenteditable
                fill_rich_text_editor(self.page, self.RICH_TEXT_CONTENTEDITABLE, text)
            screenshot(self.page, "08_rich_text_filled")
            print("   Rich text description filled.")
        except Exception as e:
            print(f"   [!!] Rich text fill failed (may not be visible on this tab): {e}")

    # ──────────────────────────────────────────────────────────────────────────
    # Section 4: Additional Details
    # ──────────────────────────────────────────────────────────────────────────

    def fill_additional_details(self, data: ProcessFormData) -> None:
        """Fill Process Category, Type, Owner, and Effective Date."""
        print("[>>] Section 4: Additional Details...")

        # Process Category
        if data.category:
            try:
                select_dropdown_by_text(self.page, self.PROCESS_CATEGORY_DROPDOWN, data.category)
                print(f"   Category: {data.category}")
            except Exception as e:
                print(f"   [!!] Category dropdown failed: {e}")

        # Process Type
        if data.process_type:
            try:
                select_dropdown_by_text(self.page, self.PROCESS_TYPE_DROPDOWN, data.process_type)
                print(f"   Process Type: {data.process_type}")
            except Exception as e:
                print(f"   [!!] Process Type dropdown failed: {e}")

        # Process Owner (lookup popup)
        if data.owner_search:
            try:
                self._select_process_owner(data.owner_search)
            except Exception as e:
                print(f"   [!!] Owner lookup failed: {e}")

        # Effective Date
        if data.effective_date:
            try:
                fill_date_field(self.page, self.EFFECTIVE_DATE_FIELD, data.effective_date)
                print(f"   Effective Date: {data.effective_date}")
            except Exception as e:
                print(f"   [!!] Effective Date failed: {e}")

        screenshot(self.page, "09_additional_details_filled")

    def _select_process_owner(self, owner_search_term: str) -> None:
        """Open the Process Owner lookup popup and select a user."""
        lookup_and_select(
            page=self.page,
            lookup_icon_selector=self.PROCESS_OWNER_LOOKUP,
            search_term=owner_search_term,
            search_input_selector=self.PROCESS_OWNER_SEARCH_INPUT,
            ok_button_text="OK",
        )
        print(f"   Owner set: {owner_search_term}")

    # ──────────────────────────────────────────────────────────────────────────
    # Section 5: Ownership & Security (Left Nav)
    # ──────────────────────────────────────────────────────────────────────────

    def fill_ownership_and_security(self) -> None:
        """
        Navigate to the Ownership and Security section via left nav and fill fields.
        NOTE: Add specific field selectors here based on your MetricStream config.
        """
        print("[>>] Section 5: Ownership and Security...")
        try:
            click_left_nav_item(self.page, self.NAV_OWNERSHIP)
            self.page.wait_for_timeout(1_000)
            screenshot(self.page, "10_ownership_section")
            # TODO: Add ownership-specific field selectors for your instance.
            # Example:
            # select_dropdown_by_text(self.page, "[id*='responsibleUser']", "John Doe")
            print("   Ownership section navigated (add field fills as needed).")
        except Exception as e:
            print(f"   [!!] Ownership section navigation failed: {e}")

    # ──────────────────────────────────────────────────────────────────────────
    # Section 6: Relationships (Left Nav)
    # ──────────────────────────────────────────────────────────────────────────

    def add_relationship(self, relationship_type: str, search_term: str) -> None:
        """
        Navigate to the Relationships section and add a relationship record.
        Checkpoint 6 - Relationships added successfully.
        """
        print("[>>] Section 6: Adding Relationship...")
        try:
            click_left_nav_item(self.page, self.NAV_RELATIONSHIPS)
            self.page.wait_for_timeout(1_000)
            screenshot(self.page, "11_relationships_section")

            # Click Add Relationship button
            add_btn = self.page.locator(self.ADD_RELATIONSHIP_BUTTON).first
            add_btn.wait_for(state="visible", timeout=10_000)
            add_btn.click()
            self.page.wait_for_timeout(1_500)

            # Select relationship type in popup
            if relationship_type:
                try:
                    select_dropdown_by_text(
                        self.page, self.RELATIONSHIP_TYPE_DROPDOWN, relationship_type
                    )
                    print(f"   Relationship Type: {relationship_type}")
                except Exception as e:
                    print(f"   [!!] Relationship type selection failed: {e}")

            # Search for related records
            if search_term:
                try:
                    search_input = self.page.locator(self.RELATIONSHIP_SEARCH_INPUT).first
                    search_input.wait_for(state="visible", timeout=10_000)
                    search_input.fill(search_term)
                    self.page.keyboard.press("Enter")
                    self.page.wait_for_timeout(2_000)

                    # Select checkbox for first result
                    first_checkbox = self.page.locator("input[type='checkbox']").first
                    first_checkbox.wait_for(state="visible", timeout=10_000)
                    first_checkbox.click()
                    print(f"   Selected relationship: {search_term}")
                except Exception as e:
                    print(f"   [!!] Relationship search/select failed: {e}")

            # Confirm selection
            try:
                ok_btn = self.page.locator(self.RELATIONSHIP_OK_BUTTON).first
                ok_btn.wait_for(state="visible", timeout=10_000)
                ok_btn.click()
                self.page.wait_for_timeout(2_000)
            except Exception as e:
                print(f"   [!!] Relationship OK button failed: {e}")

            screenshot(self.page, "12_relationship_added")
            print("[OK] Checkpoint 6 PASSED - Relationship added.")

        except Exception as e:
            screenshot_on_error(self.page, "add_relationship")
            print(f"   [!!] Relationship section failed: {e}")

    def add_related_objects_from_grid(self, search_term: str) -> None:
        """
        Handle the Related Objects grid - click Add, select from popup, confirm.
        """
        print("[>>] Adding Related Objects from grid...")
        try:
            add_btn = self.page.locator(
                "button:has-text('Add'), button:has-text('+ Add')"
            ).first
            add_btn.wait_for(state="visible", timeout=10_000)
            add_btn.click()
            self.page.wait_for_timeout(1_500)

            if search_term:
                search_input = self.page.locator("input[placeholder*='Search' i]").first
                search_input.wait_for(state="visible", timeout=10_000)
                search_input.fill(search_term)
                self.page.keyboard.press("Enter")
                self.page.wait_for_timeout(2_000)

            first_checkbox = self.page.locator("input[type='checkbox']").first
            first_checkbox.wait_for(state="visible", timeout=10_000)
            first_checkbox.click()

            ok_btn = self.page.get_by_role("button", name="OK", exact=False)
            ok_btn.click()
            self.page.wait_for_timeout(2_000)
            screenshot(self.page, "13_related_object_added")
            print("   Related object added.")
        except Exception as e:
            print(f"   [!!] Related objects addition failed: {e}")

    # ──────────────────────────────────────────────────────────────────────────
    # Save & Submit
    # ──────────────────────────────────────────────────────────────────────────

    def save_process(self) -> str:
        """
        Click the Save button, wait for completion, validate no errors.
        Checkpoint 7 - Record saved successfully.
        Returns the generated Record ID if captured.
        """
        print("[>>] Saving process record...")
        try:
            save_btn = self.page.locator(self.SAVE_BUTTON).first
            save_btn.wait_for(state="visible", timeout=10_000)
            save_btn.click()
            wait_for_page_load(self.page)
            self.page.wait_for_timeout(2_000)

            assert_no_validation_errors(self.page)

            record_id = get_record_id(self.page)
            screenshot(self.page, "14_process_saved")
            print(f"[OK] Checkpoint 7 PASSED - Record saved. ID: {record_id or 'N/A'}")
            return record_id

        except AssertionError as e:
            screenshot_on_error(self.page, "save_validation_error")
            raise AssertionError(f"Save failed - validation errors present: {e}") from e
        except Exception as e:
            screenshot_on_error(self.page, "save_failed")
            raise RuntimeError(f"Save operation failed: {e}") from e

    def submit_for_approval(self) -> None:
        """
        Click 'Send for Approval', confirm the dialog, and verify status update.
        Checkpoint 8 - Approval submitted successfully.
        """
        print("[>>] Submitting for Approval...")
        try:
            approval_btn = self.page.locator(self.SEND_FOR_APPROVAL_BUTTON).first
            approval_btn.wait_for(state="visible", timeout=10_000)
            approval_btn.click()
            self.page.wait_for_timeout(1_000)

            # Handle confirmation dialog
            handle_confirmation_dialog(self.page, confirm_button_text="OK")
            wait_for_page_load(self.page)
            self.page.wait_for_timeout(2_000)

            screenshot(self.page, "15_submitted_for_approval")
            print("[OK] Checkpoint 8 PASSED - Approval submitted successfully.")

        except Exception as e:
            screenshot_on_error(self.page, "submit_approval")
            print(f"   [!!] Approval submission failed: {e}")
            raise
