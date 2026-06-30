# MetricStream GRC Automation Suite 🛡️

End-to-end Playwright (Python) automation for the MetricStream **Process Creation & Approval** flow.

---

## Project Structure

```
GRC-automation/
├── src/
│   ├── config.py              # Env-based config loader
│   ├── helpers.py             # Reusable Playwright utilities
│   ├── reporter.py            # HTML report generator
│   └── pages/
│       ├── login_page.py      # Login Page Object
│       ├── process_library_page.py   # Process Library POM
│       └── process_form_page.py      # Process Creation Form POM
├── tests/
│   └── test_create_process.py  # Main pytest test
├── test_data/
│   └── sample_flow_diagram.png # Replace with your actual diagram
├── reports/                    # Auto-created on first run
│   ├── screenshots/            # Per-checkpoint screenshots
│   ├── videos/                 # Browser recordings
│   └── grc_automation_report_*.html
├── .env.example               # Template — copy to .env
├── .gitignore
├── conftest.py
├── pytest.ini
├── requirements.txt
└── run_automation.py          # Standalone runner (no pytest needed)
```

---

## Quick Start

### 1. Install dependencies

```powershell
cd "d:\Akshay\Work and Document\Training\LLM AND AI\citation\GRC-automation"
pip install -r requirements.txt
playwright install chromium
```

### 2. Configure your environment

```powershell
# Copy the template
copy .env.example .env

# Open .env in any editor and fill in:
# - MS_URL         → your MetricStream URL
# - MS_USERNAME    → your login username  
# - MS_PASSWORD    → your login password
# - All PROCESS_*  → your test data values
```

### 3. Add your flow diagram

Replace `test_data/sample_flow_diagram.png` with your actual process flow diagram file.
Or update `FLOW_DIAGRAM_PATH` in `.env` to point to any file.

### 4. Run the automation

**Option A — Standalone runner (recommended for first run):**
```powershell
python run_automation.py
```

**Option B — via pytest:**
```powershell
pytest tests/test_create_process.py -v
```

---

## Automation Checkpoints

| # | Checkpoint | Fatal? |
|---|-----------|--------|
| 1 | Login Successful | ✅ Yes |
| 2 | Process Library Opened | ✅ Yes |
| 3 | Process Creation Form Loaded | ✅ Yes |
| 4 | Mandatory Fields Populated | ⚠️ Logged |
| 5 | Flow Diagram Uploaded | ⚠️ Logged |
| 6 | Rich Text Description Filled | ⚠️ Logged |
| 7 | Additional Details Filled | ⚠️ Logged |
| 8 | Ownership & Security Filled | ⚠️ Logged |
| 9 | Relationship Added | ⚠️ Logged |
| 10 | Record Saved Successfully | ✅ Yes |
| 11 | Approval Submitted | ⚠️ Logged |

---

## Configuration Reference (`.env`)

| Variable | Description | Example |
|----------|-------------|---------|
| `MS_URL` | MetricStream login URL | `https://company.metricstream.com` |
| `MS_USERNAME` | Your username | `john.doe` |
| `MS_PASSWORD` | Your password | `P@ssword123` |
| `PROCESS_NAME` | Process name | `Credit Risk Process` |
| `PROCESS_REFERENCE_ID` | Reference ID | `PROC-001` |
| `PROCESS_HIERARCHY` | Hierarchy level | `Level 1` |
| `PROCESS_BUSINESS_CRITICALITY` | Criticality | `Medium` |
| `PROCESS_CONFIDENTIALITY` | CIA — Confidentiality | `High` |
| `PROCESS_INTEGRITY` | CIA — Integrity | `Medium` |
| `PROCESS_AVAILABILITY` | CIA — Availability | `Low` |
| `FLOW_DIAGRAM_PATH` | Relative path to diagram | `test_data/flow.png` |
| `PROCESS_CATEGORY` | Process category | `Core Process` |
| `PROCESS_TYPE` | Process type | `Operational` |
| `PROCESS_OWNER_SEARCH` | Owner name to search | `John Doe` |
| `PROCESS_EFFECTIVE_DATE` | Date (MM/DD/YYYY) | `12/31/2025` |
| `RELATIONSHIP_TYPE` | Relationship type | `Risk` |
| `RELATIONSHIP_SEARCH_TERM` | Search keyword | `Cyber Risk` |
| `HEADLESS` | Run headless? | `false` |
| `SLOW_MO_MS` | Slow motion ms | `200` |

---

## Customizing Locators

MetricStream element IDs/classes vary between versions and tenants.
If a selector doesn't work:

1. Open the page in Chrome (with `HEADLESS=false`)
2. Press **F12** → Inspect the element
3. Copy the `id`, `name`, or unique attribute
4. Update the relevant selector constant in the Page Object (`src/pages/`)

Each Page Object has a **`# Locators`** section at the top with clear constants.

---

## HTML Report

After each run, open the generated report:
```
reports/grc_automation_report_YYYYMMDD_HHMMSS.html
```

The report includes:
- Overall PASS/FAIL status
- Per-checkpoint status badges
- Embedded screenshots (click to expand)
- Run duration and metadata

---

## Troubleshooting

| Issue | Solution |
|-------|---------|
| `EnvironmentError: Required env var missing` | Copy `.env.example` → `.env` and fill values |
| Element not found / timeout | Update the selector in the Page Object. Use `HEADLESS=false` + `SLOW_MO_MS=500` |
| File not found for upload | Check `FLOW_DIAGRAM_PATH` in `.env` |
| Popup not closing | Add `page.wait_for_timeout(1000)` after the OK click in `helpers.py` |
| Login redirect loop | Verify your `MS_URL` and credentials |

---

## Architecture

```
run_automation.py  (orchestrator)
       │
       ├── LoginPage          → login_page.py
       ├── ProcessLibraryPage → process_library_page.py
       ├── ProcessFormPage    → process_form_page.py
       └── Reporter           → reporter.py
                │
                └── Helpers   → helpers.py  (shared utilities)
                                Config      → config.py (.env)
```
