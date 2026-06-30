"""
helpers.py — Reusable Playwright utility functions for MetricStream GRC automation.
Covers: waits, screenshots, dropdown selection, popup handling,
date picker, file upload, rich text editor, tree selection, and reporting.
"""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Optional

from playwright.sync_api import Page, Locator, TimeoutError as PWTimeoutError

from src.config import config


# ─────────────────────────────────────────────────────────────────────────────
# Screenshot helpers
# ─────────────────────────────────────────────────────────────────────────────

def screenshot(page: Page, name: str) -> str:
    """
    Capture a full-page screenshot and save it to the reports/screenshots dir.
    Returns the absolute path to the saved file.
    """
    screenshots_dir = config.report.report_dir / "screenshots"
    screenshots_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    filepath = screenshots_dir / f"{ts}_{name}.png"
    page.screenshot(path=str(filepath), full_page=True)
    return str(filepath)


def screenshot_on_error(page: Page, step_name: str) -> str:
    """Call this inside an except block to capture a failure screenshot."""
    return screenshot(page, f"FAIL_{step_name}")


# ─────────────────────────────────────────────────────────────────────────────
# Wait helpers
# ─────────────────────────────────────────────────────────────────────────────

def wait_for_page_load(page: Page, timeout: int = 30_000) -> None:
    """Wait until the page network activity is idle."""
    page.wait_for_load_state("networkidle", timeout=timeout)


def wait_for_selector_visible(page: Page, selector: str, timeout: int = 30_000) -> Locator:
    """Wait for an element to be visible and return it."""
    locator = page.locator(selector)
    locator.wait_for(state="visible", timeout=timeout)
    return locator


def wait_for_url_contains(page: Page, fragment: str, timeout: int = 30_000) -> None:
    """Wait until the current URL contains the given string fragment."""
    page.wait_for_url(f"**{fragment}**", timeout=timeout)


# ─────────────────────────────────────────────────────────────────────────────
# Text input helpers
# ─────────────────────────────────────────────────────────────────────────────

def fill_field(page: Page, selector: str, value: str, clear_first: bool = True) -> None:
    """
    Click a text input, optionally clear it, then type the value.
    Uses .first to avoid strict-mode violations when selector matches multiple elements.
    Works for both <input> and contenteditable fields.
    """
    locator = page.locator(selector).first
    locator.wait_for(state="visible", timeout=config.browser.timeout)
    locator.click()
    if clear_first:
        locator.select_all()
        locator.press("Delete")
    locator.fill(value)


def fill_field_by_label(page: Page, label_text: str, value: str) -> None:
    """Fill an input that is associated with a visible label containing label_text."""
    page.get_by_label(label_text, exact=False).fill(value)


# ─────────────────────────────────────────────────────────────────────────────
# Dropdown helpers
# ─────────────────────────────────────────────────────────────────────────────

def select_dropdown_by_text(page: Page, trigger_selector: str, option_text: str, timeout: int = 15_000) -> None:
    """
    Generic handler for custom (non-native <select>) dropdowns in MetricStream.
    Steps:
      1. Click the dropdown trigger.
      2. Wait for the options list to appear.
      3. Click the matching option by visible text.
    """
    page.locator(trigger_selector).click()
    # MetricStream typically renders options in a UL/LI list or role=option elements
    option_locator = page.get_by_role("option", name=option_text, exact=False)
    try:
        option_locator.wait_for(state="visible", timeout=timeout)
        option_locator.click()
        return
    except PWTimeoutError:
        pass

    # Fallback: look for list items containing the text
    option_locator = page.locator(f"li:has-text('{option_text}')")
    option_locator.first.wait_for(state="visible", timeout=timeout)
    option_locator.first.click()


def select_native_dropdown(page: Page, selector: str, option_text: str) -> None:
    """Select an option in a native HTML <select> element by visible text."""
    page.locator(selector).select_option(label=option_text)


# ─────────────────────────────────────────────────────────────────────────────
# Date picker helper
# ─────────────────────────────────────────────────────────────────────────────

def fill_date_field(page: Page, selector: str, date_str: str) -> None:
    """
    Fill a date input field. Tries direct fill first; if the calendar popup
    appears, it types directly into the field after clicking it.
    date_str format should match what MetricStream expects, e.g. '12/31/2025'.
    """
    locator = page.locator(selector)
    locator.wait_for(state="visible", timeout=config.browser.timeout)
    locator.click()
    # Give the datepicker a moment to open
    page.wait_for_timeout(500)
    # Check if a popup calendar opened; if so, type directly in the field
    locator.fill(date_str)
    page.keyboard.press("Escape")  # Close the calendar if it opened


# ─────────────────────────────────────────────────────────────────────────────
# File upload helper
# ─────────────────────────────────────────────────────────────────────────────

def upload_file(page: Page, upload_button_selector: str, file_path: str) -> None:
    """
    Handle file upload dialogs. Uses Playwright's set_input_files for <input type='file'>
    elements; falls back to expect_file_chooser for button-triggered dialogs.
    """
    file_abs = str(Path(file_path).resolve())
    if not Path(file_abs).exists():
        raise FileNotFoundError(f"Upload file not found: {file_abs}")

    upload_trigger = page.locator(upload_button_selector)
    upload_trigger.wait_for(state="visible", timeout=config.browser.timeout)

    # Try direct <input type='file'> assignment
    input_elements = page.locator("input[type='file']").all()
    if input_elements:
        input_elements[0].set_input_files(file_abs)
        return

    # Fallback: intercept the file chooser dialog
    with page.expect_file_chooser() as fc_info:
        upload_trigger.click()
    file_chooser = fc_info.value
    file_chooser.set_files(file_abs)


# ─────────────────────────────────────────────────────────────────────────────
# Rich text editor helper
# ─────────────────────────────────────────────────────────────────────────────

def fill_rich_text_editor(page: Page, editor_selector: str, text: str) -> None:
    """
    Type text into a rich-text / contenteditable editor (e.g., TinyMCE, CKEditor,
    or a plain contenteditable div as used in many GRC platforms).
    """
    editor = page.locator(editor_selector)
    editor.wait_for(state="visible", timeout=config.browser.timeout)
    editor.click()
    editor.fill(text)


def fill_tinymce_editor(page: Page, iframe_selector: str, text: str) -> None:
    """
    Fill a TinyMCE iframe-based rich text editor.
    iframe_selector — the CSS selector for the TinyMCE iframe.
    """
    frame = page.frame_locator(iframe_selector)
    body = frame.locator("body")
    body.wait_for(state="visible", timeout=config.browser.timeout)
    body.click()
    body.fill(text)


# ─────────────────────────────────────────────────────────────────────────────
# Popup / dialog helper
# ─────────────────────────────────────────────────────────────────────────────

def handle_confirmation_dialog(page: Page, confirm_button_text: str = "OK", timeout: int = 10_000) -> None:
    """
    Click the confirmation/OK button in a modal dialog.
    Works for both native browser dialogs and custom HTML modals.
    """
    try:
        # Native browser dialog
        page.on("dialog", lambda d: d.accept())
    except Exception:
        pass

    # Custom HTML modal confirm button
    confirm = page.get_by_role("button", name=confirm_button_text, exact=False)
    try:
        confirm.wait_for(state="visible", timeout=timeout)
        confirm.click()
    except PWTimeoutError:
        # Try other common confirm text patterns
        for alt_text in ["Confirm", "Yes", "Submit", "OK"]:
            try:
                btn = page.get_by_role("button", name=alt_text, exact=False)
                btn.wait_for(state="visible", timeout=3_000)
                btn.click()
                return
            except PWTimeoutError:
                continue


# ─────────────────────────────────────────────────────────────────────────────
# Lookup / tree-selection popup helper
# ─────────────────────────────────────────────────────────────────────────────

def lookup_and_select(
    page: Page,
    lookup_icon_selector: str,
    search_term: str,
    search_input_selector: Optional[str] = None,
    search_button_selector: Optional[str] = None,
    result_text: Optional[str] = None,
    ok_button_text: str = "OK",
    timeout: int = 20_000,
) -> None:
    """
    Generic handler for MetricStream lookup/search popups.
    Steps:
      1. Click the lookup icon to open the popup.
      2. Optionally search for a term.
      3. Select the first matching result (or result_text if specified).
      4. Click OK/Add to confirm.
    """
    # Open the popup
    page.locator(lookup_icon_selector).click()
    page.wait_for_timeout(1_000)  # Allow popup animation

    # Search if a search input is provided
    if search_input_selector and search_term:
        search_box = page.locator(search_input_selector)
        search_box.wait_for(state="visible", timeout=timeout)
        search_box.fill(search_term)
        if search_button_selector:
            page.locator(search_button_selector).click()
        else:
            page.keyboard.press("Enter")
        page.wait_for_timeout(1_500)

    # Select result
    if result_text:
        result = page.get_by_text(result_text, exact=False)
    else:
        # Select the first checkbox or result row
        result = page.locator("input[type='checkbox']").first
    result.wait_for(state="visible", timeout=timeout)
    result.click()

    # Confirm
    ok_btn = page.get_by_role("button", name=ok_button_text, exact=False)
    ok_btn.wait_for(state="visible", timeout=timeout)
    ok_btn.click()
    page.wait_for_timeout(1_000)


def expand_tree_and_select_checkbox(
    page: Page,
    tree_container_selector: str,
    node_text: str,
    timeout: int = 20_000,
) -> None:
    """
    Expand a tree node in a popup and select the checkbox next to it.
    Used for hierarchical relationship selection.
    """
    tree = page.locator(tree_container_selector)
    tree.wait_for(state="visible", timeout=timeout)

    # Expand node by clicking on the expand arrow next to the node text
    node = tree.get_by_text(node_text, exact=False)
    node.wait_for(state="visible", timeout=timeout)

    # Click the expand toggle (usually a span/icon preceding the node text)
    expand_toggle = node.locator("xpath=preceding-sibling::*[1]")
    try:
        expand_toggle.click()
        page.wait_for_timeout(800)
    except Exception:
        pass  # Node may already be expanded

    # Select the checkbox next to the node
    checkbox = node.locator("xpath=preceding-sibling::input[@type='checkbox']")
    try:
        checkbox.click()
    except Exception:
        # Fallback: click the node row itself
        node.click()


# ─────────────────────────────────────────────────────────────────────────────
# Navigation helpers
# ─────────────────────────────────────────────────────────────────────────────

def click_menu_item(page: Page, *menu_labels: str) -> None:
    """
    Navigate a multi-level menu by clicking each label in sequence.
    Example: click_menu_item(page, "Operational Risk", "Libraries", "Process")
    """
    for label in menu_labels:
        locator = page.get_by_role("menuitem", name=label, exact=False)
        try:
            locator.wait_for(state="visible", timeout=10_000)
            locator.click()
        except PWTimeoutError:
            # Fallback to text-based click
            page.get_by_text(label, exact=False).first.click()
        page.wait_for_timeout(500)


def click_left_nav_item(page: Page, nav_label: str, timeout: int = 10_000) -> None:
    """Click a left-navigation panel item by its visible text."""
    nav = page.get_by_role("link", name=nav_label, exact=False)
    try:
        nav.wait_for(state="visible", timeout=timeout)
        nav.click()
        return
    except PWTimeoutError:
        pass
    page.get_by_text(nav_label, exact=False).first.click()
    page.wait_for_timeout(500)


# ─────────────────────────────────────────────────────────────────────────────
# Validation helpers
# ─────────────────────────────────────────────────────────────────────────────

def assert_no_validation_errors(page: Page) -> None:
    """
    Raise AssertionError if any error/alert messages are visible on the page.
    Checks common MetricStream error patterns.
    """
    error_selectors = [
        ".error-message",
        ".validation-error",
        "[class*='error']",
        "[class*='alert-danger']",
        "[role='alert']",
    ]
    for sel in error_selectors:
        elements = page.locator(sel).all()
        for el in elements:
            if el.is_visible():
                text = el.inner_text().strip()
                if text:
                    raise AssertionError(f"Validation error found on page: '{text}'")


def assert_text_visible(page: Page, text: str, timeout: int = 10_000) -> None:
    """Assert that a specific text string is visible somewhere on the page."""
    locator = page.get_by_text(text, exact=False)
    locator.wait_for(state="visible", timeout=timeout)
    assert locator.is_visible(), f"Expected text not visible: '{text}'"


def assert_element_visible(page: Page, selector: str, timeout: int = 10_000) -> None:
    """Assert that an element matching the selector is visible."""
    locator = page.locator(selector)
    locator.wait_for(state="visible", timeout=timeout)
    assert locator.is_visible(), f"Expected element not visible: '{selector}'"


def get_record_id(page: Page, id_selector: str = "[class*='record-id'], [id*='recordId']") -> str:
    """
    After saving a record, attempt to capture the generated Record ID.
    Returns empty string if not found.
    """
    try:
        el = page.locator(id_selector).first
        el.wait_for(state="visible", timeout=5_000)
        return el.inner_text().strip()
    except Exception:
        return ""
