"""
conftest.py — Pytest configuration for MetricStream GRC automation.
"""
import sys
from pathlib import Path

# Ensure src/ is importable when running via pytest from project root
sys.path.insert(0, str(Path(__file__).parent))
