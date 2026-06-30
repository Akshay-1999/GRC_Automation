"""
reporter.py - HTML report generator for MetricStream GRC automation runs.
Produces a self-contained HTML file with:
  - Pass/Fail summary badge
  - Per-checkpoint result table
  - Embedded screenshots
  - Run metadata (timestamp, URL, username)
"""

from __future__ import annotations

import base64
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from src.config import config


@dataclass
class CheckpointResult:
    number: int
    name: str
    status: str          # "PASS", "FAIL", "SKIP", "WARN"
    message: str = ""
    screenshot_path: Optional[str] = None
    duration_sec: float = 0.0


@dataclass
class RunReport:
    start_time: str = field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M:%S"))
    end_time: str = ""
    total_duration_sec: float = 0.0
    url: str = field(default_factory=lambda: config.credentials.url)
    username: str = field(default_factory=lambda: config.credentials.username)
    checkpoints: List[CheckpointResult] = field(default_factory=list)

    def add_checkpoint(
        self,
        number: int,
        name: str,
        status: str,
        message: str = "",
        screenshot_path: Optional[str] = None,
        duration_sec: float = 0.0,
    ) -> None:
        self.checkpoints.append(
            CheckpointResult(
                number=number,
                name=name,
                status=status,
                message=message,
                screenshot_path=screenshot_path,
                duration_sec=duration_sec,
            )
        )

    @property
    def overall_status(self) -> str:
        if any(c.status == "FAIL" for c in self.checkpoints):
            return "FAIL"
        if all(c.status == "PASS" for c in self.checkpoints):
            return "PASS"
        return "PARTIAL"

    @property
    def pass_count(self) -> int:
        return sum(1 for c in self.checkpoints if c.status == "PASS")

    @property
    def fail_count(self) -> int:
        return sum(1 for c in self.checkpoints if c.status == "FAIL")


def _embed_image(path: Optional[str]) -> str:
    """Return an HTML <img> tag with base64-embedded image, or empty string."""
    if not path or not Path(path).exists():
        return "<span style='color:#888;font-size:12px'>No screenshot</span>"
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    return (
        f'<img src="data:image/png;base64,{data}" '
        f'style="max-width:480px;border:1px solid #ddd;border-radius:6px;cursor:pointer" '
        f'onclick="this.style.maxWidth=this.style.maxWidth===\'100%\' ? \'480px\' : \'100%\'" '
        f'title="Click to expand"/>'
    )


def _status_badge(status: str) -> str:
    colors = {
        "PASS": ("#22c55e", "#f0fdf4"),
        "FAIL": ("#ef4444", "#fef2f2"),
        "SKIP": ("#f59e0b", "#fffbeb"),
        "WARN": ("#f97316", "#fff7ed"),
        "PARTIAL": ("#6366f1", "#eef2ff"),
    }
    color, bg = colors.get(status, ("#6b7280", "#f9fafb"))
    return (
        f'<span style="display:inline-block;padding:4px 14px;border-radius:999px;'
        f'font-weight:700;font-size:13px;color:{color};background:{bg};'
        f'border:1.5px solid {color}">{status}</span>'
    )


def generate_html_report(report: RunReport, output_dir: Optional[Path] = None) -> str:
    """
    Generate a self-contained HTML report and save it to output_dir.
    Returns the absolute path to the generated HTML file.
    """
    out_dir = output_dir or config.report.report_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d_%H%M%S")
    report_path = out_dir / f"grc_automation_report_{ts}.html"

    # Build checkpoint rows
    checkpoint_rows = ""
    for cp in report.checkpoints:
        checkpoint_rows += f"""
        <tr>
          <td style="text-align:center;font-weight:600">{cp.number}</td>
          <td>{cp.name}</td>
          <td style="text-align:center">{_status_badge(cp.status)}</td>
          <td style="color:#555;font-size:13px">{cp.message or '-'}</td>
          <td style="text-align:right;color:#888;font-size:12px">{cp.duration_sec:.1f}s</td>
        </tr>
        <tr>
          <td colspan="5" style="padding:8px 20px 16px;background:#fafafa">
            {_embed_image(cp.screenshot_path)}
          </td>
        </tr>
        """

    overall_badge = _status_badge(report.overall_status)
    overall_color = "#22c55e" if report.overall_status == "PASS" else "#ef4444"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>GRC Automation Report - {report.start_time}</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet"/>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Inter', sans-serif; background: #f1f5f9; color: #1e293b; }}
    .container {{ max-width: 960px; margin: 40px auto; padding: 0 20px 60px; }}
    .header {{ background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
               border-radius: 16px; padding: 36px 40px; margin-bottom: 28px;
               box-shadow: 0 8px 32px rgba(0,0,0,0.18); color: #fff; }}
    .header h1 {{ font-size: 26px; font-weight: 700; margin-bottom: 6px; }}
    .header .subtitle {{ font-size: 14px; color: #94a3b8; }}
    .summary-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
                     gap: 16px; margin-bottom: 28px; }}
    .summary-card {{ background: #fff; border-radius: 12px; padding: 20px 24px;
                     box-shadow: 0 2px 8px rgba(0,0,0,0.07); }}
    .summary-card .label {{ font-size: 12px; color: #64748b; text-transform: uppercase;
                             letter-spacing: 0.05em; margin-bottom: 6px; }}
    .summary-card .value {{ font-size: 22px; font-weight: 700; color: #1e293b; }}
    .overall {{ border-left: 4px solid {overall_color}; }}
    .table-card {{ background: #fff; border-radius: 12px; padding: 24px;
                   box-shadow: 0 2px 8px rgba(0,0,0,0.07); }}
    .table-card h2 {{ font-size: 17px; font-weight: 600; margin-bottom: 16px;
                      color: #1e293b; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    th {{ background: #f8fafc; color: #64748b; font-weight: 600; font-size: 12px;
          text-transform: uppercase; letter-spacing: 0.05em;
          padding: 10px 14px; text-align: left; border-bottom: 2px solid #e2e8f0; }}
    td {{ padding: 12px 14px; border-bottom: 1px solid #f1f5f9; vertical-align: middle; }}
    tr:last-child td {{ border-bottom: none; }}
    .meta {{ font-size: 13px; color: #64748b; margin-top: 20px; line-height: 1.7; }}
    .footer {{ text-align: center; font-size: 12px; color: #94a3b8; margin-top: 32px; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>🛡️ MetricStream GRC Automation Report</h1>
      <div class="subtitle">Process Creation &amp; Approval Flow · Run at {report.start_time}</div>
    </div>

    <div class="summary-grid">
      <div class="summary-card overall">
        <div class="label">Overall Status</div>
        <div class="value">{overall_badge}</div>
      </div>
      <div class="summary-card">
        <div class="label">Checkpoints Passed</div>
        <div class="value" style="color:#22c55e">{report.pass_count}</div>
      </div>
      <div class="summary-card">
        <div class="label">Checkpoints Failed</div>
        <div class="value" style="color:#ef4444">{report.fail_count}</div>
      </div>
      <div class="summary-card">
        <div class="label">Total Duration</div>
        <div class="value">{report.total_duration_sec:.0f}s</div>
      </div>
    </div>

    <div class="table-card">
      <h2>📋 Checkpoint Results</h2>
      <table>
        <thead>
          <tr>
            <th style="width:60px">#</th>
            <th>Checkpoint</th>
            <th style="width:100px;text-align:center">Status</th>
            <th>Details</th>
            <th style="width:80px;text-align:right">Time</th>
          </tr>
        </thead>
        <tbody>
          {checkpoint_rows}
        </tbody>
      </table>
    </div>

    <div class="meta">
      <strong>Run Metadata</strong><br/>
      🌐 URL: {report.url}<br/>
      👤 User: {report.username}<br/>
      🕐 Start: {report.start_time} &nbsp;|&nbsp; End: {report.end_time}<br/>
    </div>

    <div class="footer">Generated by MetricStream GRC Automation Suite</div>
  </div>
</body>
</html>"""

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"\n[REPORT] HTML Report saved: {report_path}")
    return str(report_path)
