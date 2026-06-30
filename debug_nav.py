"""Debug: Inspect Home Dropdown."""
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

        # Click the Home dropdown (next to logo)
        print("Clicking Home dropdown...")
        home_dropdown = page.locator('.icn-home-dropdown, .home-dropdown, .app-launcher, .mega-menu-trigger, [class*="home"] [class*="dropdown"], [class*="header"] [class*="dropdown"]').first
        
        # If we can't find it easily, let's just click the home area
        if not home_dropdown.is_visible():
             home_dropdown = page.locator('header [class*="dropdown"], nav [class*="dropdown"]').first
             
        if home_dropdown.is_visible():
            home_dropdown.click()
            page.wait_for_timeout(1500)
            page.screenshot(path='reports/screenshots/debug_home_dropdown.png', full_page=True)
            print('Screenshot: debug_home_dropdown.png')
            
            # List dropdown options
            print('\n--- Home Dropdown items ---')
            items = page.locator('a, button, [role="menuitem"]').all()
            for i, el in enumerate(items):
                try:
                    text = el.inner_text().strip()
                    href = el.get_attribute('href') or ''
                    vis = el.is_visible()
                    if text and vis:
                        print(f'  [{i}] text={text!r:40s} href={href!r}')
                except Exception:
                    pass
        else:
            print("Home dropdown not visible!")

    except Exception:
        traceback.print_exc()
    finally:
        ctx.close()
        browser.close()

print('Done.')
