"""Debug: Inspect Relationship Modal."""
import sys, traceback
sys.path.insert(0, '.')
from playwright.sync_api import sync_playwright
from src.config import config

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=False, slow_mo=100,
                                  args=['--ignore-certificate-errors'])
    ctx = browser.new_context(ignore_https_errors=True,
                              viewport={'width': 1600, 'height': 900})
    page = ctx.new_page()
    try:
        # Login
        page.goto(config.credentials.url, wait_until='domcontentloaded')
        page.wait_for_load_state('networkidle')
        page.locator('#username').click()
        page.keyboard.type(config.credentials.username, delay=50)
        page.locator('#passwordHolder').click()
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
        
        # Open Classification Types Dropdown and dump options
        print("\n--- CLASSIFICATION TYPES ---")
        try:
            page.evaluate("""
                let el = document.querySelector('[id*="AOC_TYPE"] .select2-choice, .AOC_TYPE .select2-choice');
                if(!el) el = document.querySelector('.select2-choice');
                if(el) el.click();
            """)
            page.wait_for_timeout(1000)
            options = page.locator(".select2-results:visible li").all()
            for i, opt in enumerate(options):
                try:
                    text = opt.inner_text().strip()
                    classes = opt.get_attribute("class")
                    print(f"Option [{i}]: text='{text}' class='{classes}'")
                except Exception:
                    pass
            page.keyboard.press("Escape")
        except Exception as e:
            print(f"Failed to dump Classification Types: {e}")

        # Open Relationship Modal
        print("\n--- RELATIONSHIP MODAL ('Applies to Organizations') ---")
        rel_container = page.locator("text='Add:'").locator("..").first
        rel_link = rel_container.locator("a:has-text('Applies to Organizations'), span:has-text('Applies to Organizations')").first
        rel_link.click()
        page.wait_for_timeout(3000)
        
        modal = page.locator(".modal:visible, .popup:visible, [role='dialog']:visible, .window:visible").first
        if modal.is_visible():
            # Wait for tree nodes (attached because they are hidden inputs)
            page.wait_for_selector(".modal .hideNodeInput", state="attached", timeout=5000)
            
            # Dump checkboxes or likely elements
            print("Visible modal HTML (partial):")
            html = modal.evaluate("el => el.innerHTML")
            # print snippets that contain 'checkbox' or 'ABCD1'
            import re
            for match in re.finditer(r'<[^>]*checkbox[^>]*>', html, re.IGNORECASE):
                print(f"  Match: {match.group(0)}")
            for match in re.finditer(r'<[^>]*ABCD1[^>]*>', html, re.IGNORECASE):
                print(f"  Match: {match.group(0)}")
                
            # dump input elements
            inputs = modal.locator("input").all()
            for i, inp in enumerate(inputs):
                try:
                    typ = inp.get_attribute("type")
                    cls = inp.get_attribute("class")
                    print(f"Input [{i}]: type={typ} class={cls}")
                except:
                    pass
                    
            # dump li elements (if it's a tree)
            lis = modal.locator("li").all()
            for i, li in enumerate(lis[:5]): # just first 5
                try:
                    cls = li.get_attribute("class")
                    print(f"LI [{i}]: class={cls}")
                except:
                    pass
        else:
            print("Modal did not appear!")

        page.screenshot(path='reports/screenshots/debug_rel_modal.png', full_page=True)
        print("\nScreenshot saved to debug_rel_modal.png")

    except Exception:
        traceback.print_exc()
    finally:
        ctx.close()
        browser.close()

print('Done.')
