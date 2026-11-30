"""
Professional B2B Game QA Report Generator.
Exports interactive HTML dashboards and Jira/GitHub ready Markdown bug tickets
with embedded screenshots, repro steps, and video replay links.
"""

import os
import json
from typing import List
from gameqa.models import TestSessionReport, BugEvent

class QAReportGenerator:
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate_html_dashboard(self, report: TestSessionReport) -> str:
        html_path = os.path.join(self.output_dir, f"qa_audit_{report.session_id}.html")
        
        bug_rows = ""
        for b in report.bugs:
            badge_color = "#dc3545" if b.severity == "CRITICAL" else "#fd7e14" if b.severity == "HIGH" else "#ffc107"
            rel_shot = os.path.relpath(b.screenshot_path, self.output_dir) if b.screenshot_path else ""
            rel_video = os.path.relpath(b.video_clip_path, self.output_dir) if b.video_clip_path else ""

            bug_rows += f"""
            <div class="bug-card">
                <div class="bug-header">
                    <span class="badge" style="background-color: {badge_color};">{b.severity}</span>
                    <span class="bug-cat">[{b.category}]</span>
                    <h3>{b.title}</h3>
                </div>
                <p class="bug-desc">{b.description}</p>
                <div class="bug-details">
                    <div><strong>Coordinates:</strong> X={b.coordinates.get('x', 0):.1f}, Y={b.coordinates.get('y', 0):.1f} (Step: {b.step})</div>
                    <div><strong>Reproduction Input Sequence:</strong> <code>{' &rarr; '.join(b.repro_sequence)}</code></div>
                </div>
                <div class="bug-media">
                    {f'<a href="{rel_shot}" target="_blank"><img src="{rel_shot}" alt="Bug Screenshot" class="thumb"></a>' if rel_shot else ''}
                    {f'<a href="{rel_video}" class="video-btn" target="_blank">&#9658; View 5s Video Reproduction Clip</a>' if rel_video else ''}
                </div>
            </div>
            """

        status_class = "fail" if report.total_bugs_found > 0 else "pass"
        status_text = f"FAIL ({report.total_bugs_found} Anomalies Found)" if report.total_bugs_found > 0 else "PASS (0 Regressions)"

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>GameQA AI Audit Report - {report.game_title}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 2rem; }}
        .container {{ max-width: 1100px; margin: 0 auto; }}
        .header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #334155; padding-bottom: 1.5rem; }}
        h1 {{ margin: 0; font-size: 1.8rem; color: #38bdf8; }}
        .stats-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin: 2rem 0; }}
        .stat-card {{ background: #1e293b; padding: 1.25rem; border-radius: 8px; border: 1px solid #334155; }}
        .stat-val {{ font-size: 1.8rem; font-weight: bold; margin-top: 0.5rem; }}
        .pass {{ color: #22c55e; }}
        .fail {{ color: #ef4444; }}
        .bug-card {{ background: #1e293b; border: 1px solid #334155; border-radius: 8px; padding: 1.5rem; margin-bottom: 1.5rem; }}
        .bug-header {{ display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.75rem; }}
        .badge {{ padding: 0.25rem 0.6rem; border-radius: 4px; font-size: 0.75rem; font-weight: bold; color: white; }}
        .bug-cat {{ color: #94a3b8; font-family: monospace; }}
        .bug-details {{ background: #0f172a; padding: 0.75rem; border-radius: 6px; margin: 1rem 0; font-size: 0.9rem; }}
        code {{ color: #38bdf8; }}
        .bug-media {{ display: flex; align-items: center; gap: 1rem; margin-top: 1rem; }}
        .thumb {{ height: 120px; border-radius: 6px; border: 1px solid #475569; }}
        .video-btn {{ background: #2563eb; color: white; padding: 0.6rem 1rem; text-decoration: none; border-radius: 6px; font-weight: 500; font-size: 0.9rem; }}
        .video-btn:hover {{ background: #1d4ed8; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <h1>🎮 GameQA AI: Automated Playtesting & Bug Audit</h1>
                <p style="color: #94a3b8; margin: 0.25rem 0 0;">Build: {report.target_build} | Game: {report.game_title}</p>
            </div>
            <div class="stat-val {status_class}">{status_text}</div>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <div>Test Duration</div>
                <div class="stat-val">{report.duration_seconds:.2f}s</div>
            </div>
            <div class="stat-card">
                <div>Total Frames Tested</div>
                <div class="stat-val">{report.total_frames}</div>
            </div>
            <div class="stat-card">
                <div>Total Bugs Detected</div>
                <div class="stat-val {status_class}">{report.total_bugs_found}</div>
            </div>
            <div class="stat-card">
                <div>Critical Blockers</div>
                <div class="stat-val {status_class}">{report.critical_count}</div>
            </div>
        </div>

        <h2>Detected Anomalies & Regressions ({len(report.bugs)})</h2>
        {bug_rows if bug_rows else '<p style="color: #22c55e;">No bugs or softlocks detected during test execution.</p>'}
    </div>
</body>
</html>
"""
        with open(html_path, "w") as f:
            f.write(html_content)
        return html_path

    def generate_markdown_ticket(self, bug: BugEvent) -> str:
        """
        Exports a Jira / GitHub Issues ready ticket for a specific bug.
        """
        return f"""### [{bug.severity}] {bug.title}

**Category:** `{bug.category}`  
**Step / Frame:** `{bug.step}`  
**Coordinates:** `X={bug.coordinates.get('x', 0):.1f}, Y={bug.coordinates.get('y', 0):.1f}`

#### Description
{bug.description}

#### Steps to Reproduce
1. Launch game build.
2. Execute directional input sequence:
   ```text
   {' -> '.join(bug.repro_sequence)}
   ```
3. Observe player trapped in collision geometry at coordinate.

#### Evidence
- **Screenshot:** `{bug.screenshot_path}`
- **Reproduction Video Clip:** `{bug.video_clip_path}`
"""
