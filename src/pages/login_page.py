"""
pages/login_page.py - Page Object for the MetricStream Login page.
"""

from __future__ import annotations

from playwright.sync_api import Page

from src.config import config
from src.helpers import (
    fill_field,
    screenshot,
    wait_for_page_load,
    assert_element_visible,
)


class LoginPage:
    """
    Encapsulates all interactions with the MetricStream Login page.

    Locator Strategy Notes:
      MetricStream login fields are typically standard <input> elements.
      The selectors below use common patterns; adjust if your instance differs.
      Priority order: id → name → placeholder → label → CSS class.
    """

    # ── Locators ──────────────────────────────────────────────────────────────
    # Exact IDs confirmed by DOM inspection on this MetricStream instance:
    #   Username input  -> id="username"
    #   Password input  -> id="passwordHolder"  (NOT id="password" - that's a hidden field)
    #   Sign In button  -> class="btn-signin", type="button"
    USERNAME_INPUT = "#username"
    PASSWORD_INPUT = "#passwordHolder"
    SIGNIN_BUTTON  = "button.btn-signin, button:has-text('Sign In')"
    DASHBOARD_INDICATOR = (
        "[class*='dashboard'], "
        "[class*='home'], "
        "nav, "
        ".main-menu, "
        "[class*='header']"
    )

    def __init__(self, page: Page):
        self.page = page

    def navigate(self) -> None:
        """Open the MetricStream login URL."""
        self.page.goto(config.credentials.url, wait_until="domcontentloaded")
        wait_for_page_load(self.page)
        screenshot(self.page, "01_login_page_opened")

    def login(self, username: str | None = None, password: str | None = None) -> None:
        """
        Fill the login form and submit.
        Uses type() (keystroke simulation) rather than fill() because MetricStream
        inputs are JS-driven and may not register programmatic value assignment.
        """
        _username = username or config.credentials.username
        _password = password or config.credentials.password

        # --- Username ---
        usr_field = self.page.locator(self.USERNAME_INPUT)
        usr_field.wait_for(state="visible", timeout=config.browser.timeout)
        usr_field.click()
        usr_field.click(click_count=3)  # select-all then type (triple_click not in PW 1.44)
        self.page.keyboard.type(_username, delay=50)
        self.page.wait_for_timeout(300)

        # --- Password ---
        pwd_field = self.page.locator(self.PASSWORD_INPUT)
        pwd_field.wait_for(state="visible", timeout=config.browser.timeout)
        pwd_field.click()
        pwd_field.click(click_count=3)
        self.page.keyboard.type(_password, delay=50)
        self.page.wait_for_timeout(300)

        screenshot(self.page, "02_credentials_entered")
        print(f"   Username typed: {_username}")

        # --- Click Sign In ---
        self.page.locator(self.SIGNIN_BUTTON).first.click()

    def verify_login_success(self) -> None:
        """
        Checkpoint 1 - Verify login succeeded.
        Checks URL changed away from signin page, and no error message is shown.
        """
        wait_for_page_load(self.page)
        self.page.wait_for_timeout(3_000)  # Allow redirect to complete

        current_url = self.page.url
        print(f"   Post-login URL: {current_url}")

        # Check for visible error messages
        error_locators = [
            "text=Invalid credentials",
            "text=Invalid username",
            "text=Login failed",
            "text=incorrect",
            "[class*='login-error']",
            "[class*='auth-error']",
            "[class*='alert-danger']",
            ".error-message",
        ]
        for sel in error_locators:
            try:
                el = self.page.locator(sel).first
                if el.is_visible():
                    raise AssertionError(
                        f"Login failed - error visible: '{el.inner_text().strip()}'"
                    )
            except AssertionError:
                raise
            except Exception:
                pass  # Locator didn't match, continue

        # Check URL changed away from sign-in page
        # Known good post-login URL pattern: /ui
        if "signin" in current_url.lower() or "login" in current_url.lower():
            raise AssertionError(
                f"Login failed - still on login URL: {current_url}\n"
                f"Check credentials in .env: MS_USERNAME / MS_PASSWORD"
            )

        screenshot(self.page, "03_login_success")
        print("[OK] Checkpoint 1 PASSED - Login successful.")
