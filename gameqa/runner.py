"""
GameQA Unified Test Runner Engine.
Orchestrates automated game testing, telemetry recording, bug detection,
and automated QA reporting.
"""

import time
import os
import uuid
import numpy as np
from typing import Any, Dict, Optional

from gameqa.models import TestSessionReport, BugEvent
from gameqa.detectors import BugDetector
from gameqa.agent import ExploratoryTester
from gameqa.reporting import QAReportGenerator

class GameQAHarness:
    def __init__(
        self,
        game_title: str = "Demo Game",
        target_build: str = "build-0.1.0",
        output_dir: str = "reports"
    ):
        self.game_title = game_title
        self.target_build = target_build
        self.output_dir = output_dir
        self.detector = BugDetector()
        self.reporter = QAReportGenerator(output_dir=output_dir)

    def run_qa_session(
        self,
        env,
        action_names: list,
        max_steps: int = 600,
        render: bool = False
    ) -> TestSessionReport:
        agent = ExploratoryTester(action_names)
        session_id = str(uuid.uuid4())[:8]
        report = TestSessionReport(
            session_id=session_id,
            game_title=self.game_title,
            target_build=self.target_build,
            duration_seconds=0.0,
            total_frames=0,
            total_bugs_found=0,
            critical_count=0
        )

        obs, info = env.reset()
        start_time = time.time()
        fps_clock = time.time()

        for step in range(1, max_steps + 1):
            now = time.time()
            instant_fps = 1.0 / max(now - fps_clock, 1e-4)
            fps_clock = now

            x = float(info.get("x_pos", info.get("x", step)))
            y = float(info.get("y_pos", info.get("y", 79)))

            act_idx, act_label = agent.select_action(x, y, step)
            obs, reward, terminated, truncated, info = env.step(act_idx)

            # Analyze frame with BugDetector
            raw_rgb = obs if isinstance(obs, np.ndarray) and obs.ndim == 3 else np.zeros((240, 256, 3), dtype=np.uint8)
            bug = self.detector.update(
                frame=raw_rgb,
                action_name=act_label,
                x=x,
                y=y,
                step=step,
                fps=instant_fps,
                game_metadata=info
            )

            if bug:
                print(f"🚨 [BUG DETECTED] {bug.severity} - {bug.title}")
                # Export video clip and screenshot
                self.detector.export_repro_media(bug, os.path.join(self.output_dir, "evidence"))
                report.bugs.append(bug)
                if bug.severity == "CRITICAL":
                    report.critical_count += 1

            if terminated or truncated:
                obs, info = env.reset()

        report.duration_seconds = time.time() - start_time
        report.total_frames = max_steps
        report.total_bugs_found = len(report.bugs)

        # Generate HTML Dashboard
        dashboard_path = self.reporter.generate_html_dashboard(report)
        print(f"\n📊 QA Audit Complete! Interactive HTML Report: {dashboard_path}")
        return report
