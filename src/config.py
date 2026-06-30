"""
config.py — Centralised configuration loader for MetricStream GRC Automation.
Reads all values from .env (or environment variables) and exposes them
as a typed Config object used throughout the automation suite.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the project root (one level up from this file)
_ROOT = Path(__file__).parent.parent
load_dotenv(_ROOT / ".env")


def _require(key: str) -> str:
    """Fetch a required env variable; raise clearly if missing."""
    value = os.getenv(key)
    if not value:
        raise EnvironmentError(
            f"Required environment variable '{key}' is not set. "
            f"Please copy .env.example → .env and fill in your values."
        )
    return value


def _optional(key: str, default: str = "") -> str:
    return os.getenv(key, default)


@dataclass
class BrowserConfig:
    headless: bool = field(default_factory=lambda: _optional("HEADLESS", "false").lower() == "true")
    slow_mo: int = field(default_factory=lambda: int(_optional("SLOW_MO_MS", "200")))
    timeout: int = field(default_factory=lambda: int(_optional("BROWSER_TIMEOUT_MS", "30000")))
    screenshot_on_failure: bool = field(
        default_factory=lambda: _optional("SCREENSHOT_ON_FAILURE", "true").lower() == "true"
    )


@dataclass
class Credentials:
    url: str = field(default_factory=lambda: _require("MS_URL"))
    username: str = field(default_factory=lambda: _require("MS_USERNAME"))
    password: str = field(default_factory=lambda: _require("MS_PASSWORD"))


@dataclass
class ProcessFormData:
    name: str = field(default_factory=lambda: _require("PROCESS_NAME"))
    reference_id: str = field(default_factory=lambda: _require("PROCESS_REFERENCE_ID"))
    hierarchy: str = field(default_factory=lambda: _optional("PROCESS_HIERARCHY", "Level 1"))
    description: str = field(default_factory=lambda: _optional("PROCESS_DESCRIPTION", ""))
    business_criticality: str = field(default_factory=lambda: _optional("PROCESS_BUSINESS_CRITICALITY", "Medium"))
    confidentiality: str = field(default_factory=lambda: _optional("PROCESS_CONFIDENTIALITY", "High"))
    integrity: str = field(default_factory=lambda: _optional("PROCESS_INTEGRITY", "Medium"))
    availability: str = field(default_factory=lambda: _optional("PROCESS_AVAILABILITY", "Low"))
    flow_diagram_path: str = field(
        default_factory=lambda: str(_ROOT / _optional("FLOW_DIAGRAM_PATH", "test_data/sample_flow_diagram.png"))
    )
    rich_text_description: str = field(
        default_factory=lambda: _optional(
            "PROCESS_RICH_TEXT",
            "Detailed operational risk process description."
        )
    )
    category: str = field(default_factory=lambda: _optional("PROCESS_CATEGORY", ""))
    process_type: str = field(default_factory=lambda: _optional("PROCESS_TYPE", ""))
    owner_search: str = field(default_factory=lambda: _optional("PROCESS_OWNER_SEARCH", ""))
    effective_date: str = field(default_factory=lambda: _optional("PROCESS_EFFECTIVE_DATE", ""))


@dataclass
class RelationshipData:
    relationship_type: str = field(default_factory=lambda: _optional("RELATIONSHIP_TYPE", "Risk"))
    search_term: str = field(default_factory=lambda: _optional("RELATIONSHIP_SEARCH_TERM", ""))


@dataclass
class ReportConfig:
    report_dir: Path = field(default_factory=lambda: _ROOT / _optional("REPORT_DIR", "reports"))


@dataclass
class Config:
    browser: BrowserConfig = field(default_factory=BrowserConfig)
    credentials: Credentials = field(default_factory=Credentials)
    process: ProcessFormData = field(default_factory=ProcessFormData)
    relationship: RelationshipData = field(default_factory=RelationshipData)
    report: ReportConfig = field(default_factory=ReportConfig)


# Singleton — import and use this throughout the project
config = Config()
