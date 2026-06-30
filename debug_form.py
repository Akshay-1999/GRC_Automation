"""Debug: Inspect Area of Compliance Form."""
import sys, traceback
sys.path.insert(0, '.')
from playwright.sync_api import sync_playwright
from src.config import config

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=False, slow_mo=300,
                                  args=['--ignore-certificate-errors'])
    ctx = browser.new_context(ignore_https_errors=True,
                              viewport={'width': 1600, 'height': 900})
    page = ctx.new_page()
    try:
        # Login
        page.goto(config.credentials.url, wait_until='domcontentloaded')
        page.wait_for_load_state('networkidle')
        page.locator('#username').click()
        page.locator('#username').click(click_count=3)
        page.keyboard.type(config.credentials.username, delay=50)
        page.locator('#passwordHolder').click()
        page.locator('#passwordHolder').click(click_count=3)
        page.keyboard.type(config.credentials.password, delay=50)
        page.locator('button.btn-signin').click()
        page.wait_for_load_state('networkidle', timeout=20000)
        page.wait_for_timeout(2000)

        # Navigate to GRC Libraries
        page.locator("text='GRC Libraries'").first.click()
        page.wait_for_load_state('networkidle', timeout=10000)
        page.wait_for_timeout(1000)
        
        # Click Forms -> Area of Compliance
        page.locator("button:has-text('Forms')").first.click()
        page.wait_for_timeout(500)
        page.locator("a[data-name='MS_GRC_AREA_OF_COMPLIANCE']").first.click()
        page.wait_for_load_state('networkidle', timeout=10000)
        page.wait_for_timeout(3000)
        print("Form loaded. Dumping field identifiers...\n")
        
        # Dump input fields (Name, Description, Dates)
        print("--- INPUT FIELDS ---")
        inputs = page.locator('input[type="text"], input:not([type="hidden"]), textarea').all()
        for i, el in enumerate(inputs):
            try:
                if el.is_visible():
                    ident = el.get_attribute('id') or el.get_attribute('name') or el.get_attribute('class') or ''
                    placeholder = el.get_attribute('placeholder') or ''
                    print(f"  Input [{i}]: id/name={ident!r:30s} placeholder={placeholder!r}")
            except Exception:
                pass
                
        # Dump dropdowns/selects
        print("\n--- DROPDOWNS / SELECTS ---")
        selects = page.locator('select, [class*="select2-selection"], [role="combobox"]').all()
        for i, el in enumerate(selects):
            try:
                if el.is_visible():
                    ident = el.get_attribute('id') or el.get_attribute('name') or el.get_attribute('class') or ''
                    text = el.inner_text().strip()
                    print(f"  Select [{i}]: id/class={ident!r:40s} text={text!r}")
            except Exception:
                pass

        # Dump relationship buttons (+ icons or specific tabs)
        print("\n--- BUTTONS (+ icons, tabs, sections) ---")
        buttons = page.locator('button, [class*="btn"], a[role="button"], [class*="nav-link"], li[role="presentation"]').all()
        for i, el in enumerate(buttons):
            try:
                if el.is_visible():
                    text = el.inner_text().strip()
                    if text and ('Organization' in text or '+' in text or 'Asset' in text or 'Add' in text):
                        print(f"  Button [{i}]: text={text!r:40s} html={el.evaluate('el => el.outerHTML')[:100]}")
            except Exception:
                pass
                
        # File upload
        print("\n--- FILE UPLOAD FIELDS ---")
        files = page.locator('input[type="file"], [class*="upload"]').all()
        for i, el in enumerate(files):
            try:
                ident = el.get_attribute('id') or el.get_attribute('class') or ''
                print(f"  File [{i}]: id/class={ident!r:30s}")
            except Exception:
                pass
                
        page.screenshot(path='reports/screenshots/debug_aoc_form.png', full_page=True)
        print("\nScreenshot saved to debug_aoc_form.png")

    except Exception:
        traceback.print_exc()
    finally:
        ctx.close()
        browser.close()

print('Done.')
