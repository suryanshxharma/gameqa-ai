"""
Godot-specific QA Harness runner.
Launches Godot, interfaces via GodotEngineBridge, drives exploration,
collects bugs, and produces QA audit reports.
"""

from __future__ import annotations

import os
import time
import uuid
from typing import List, Optional

import numpy as np

from gameqa.adapters.godot_bridge import GodotEngineBridge, GodotTelemetry
from gameqa.agent import ExploratoryTester
from gameqa.detectors import BugDetector
from gameqa.models import BugEvent, TestSessionReport
from gameqa.reporting import QAReportGenerator


class GodotQAHarness:
    def __init__(
        self,
        godot_bin: str,
        project_path: str,
        game_title: str = "Godot Benchmark Game",
        target_build: str = "godot-4.3",
        output_dir: str = "reports",
        headless: bool = True,
    ):
        self.godot_bin = godot_bin
        self.project_path = project_path
        self.game_title = game_title
        self.target_build = target_build
        self.output_dir = output_dir
        self.headless = headless
        self.bridge = GodotEngineBridge()
        self.detector = BugDetector()
        self.reporter = QAReportGenerator(output_dir=output_dir)

    def run_qa_session(self, duration_steps: int = 400, tick_rate: float = 0.02) -> TestSessionReport:
        session_id = str(uuid.uuid4())[:8]
        report = TestSessionReport(
            session_id=session_id,
            game_title=self.game_title,
            target_build=self.target_build,
            duration_seconds=0.0,
            total_frames=0,
            total_bugs_found=0,
            critical_count=0,
        )

        # 1. Launch Godot
        print(f"[GameQA] Launching Godot: {self.godot_bin}")
        self.bridge.launch(self.godot_bin, self.project_path, headless=self.headless)

        # 2. Connect over socket
        print("[GameQA] Awaiting connection from Godot bridge...")
        if not self.bridge.connect(timeout_sec=10.0):
            print("❌ Failed to connect to Godot Bridge socket.")
            self.bridge.close()
            return report

        print(" Connected to Godot Engine Bridge! Starting autonomous playtest...")

        action_names = ["IDLE", "RIGHT", "RIGHT+JUMP", "LEFT"]
        agent = ExploratoryTester(action_names)

        current_x = 0.0
        current_y = 0.0
        start_time = time.time()
        active_action = "IDLE"

        try:
            for step in range(1, duration_steps + 1):
                # Poll telemetry
                telemetry: Optional[GodotTelemetry] = self.bridge.poll_telemetry()
                fps = 60.0
                if telemetry:
                    current_x = telemetry.pos_x
                    current_y = telemetry.pos_y
                    fps = telemetry.fps if telemetry.fps > 0 else 60.0

                # Select action based on player persona
                act_idx, act_label = agent.select_action(current_x, current_y, step)

                # Send input to Godot engine
                if act_label != active_action:
                    # Release previous
                    if "RIGHT" in active_action:
                        self.bridge.send_action("move_right", False)
                    if "LEFT" in active_action:
                        self.bridge.send_action("move_left", False)
                    if "JUMP" in active_action:
                        self.bridge.send_action("jump", False)

                    # Press new
                    if "RIGHT" in act_label:
                        self.bridge.send_action("move_right", True)
                    if "LEFT" in act_label:
                        self.bridge.send_action("move_left", True)
                    if "JUMP" in act_label:
                        self.bridge.send_action("jump", True)

                    active_action = act_label

                # Synthetic / buffer frame representation for detector
                dummy_frame = np.zeros((240, 256, 3), dtype=np.uint8)

                # Check for bugs (softlock, OOB void fall, FPS drops)
                bug = self.detector.update(
                    frame=dummy_frame,
                    action_name=active_action,
                    x=current_x,
                    y=current_y,
                    step=step,
                    fps=fps,
                    game_metadata={
                        "is_on_floor": telemetry.is_on_floor if telemetry else True,
                        "is_on_wall": telemetry.is_on_wall if telemetry else False,
                        "memory": telemetry.static_memory if telemetry else 0,
                    },
                )

                if bug:
                    print(f"🚨 [ENGINE BUG DETECTED] {bug.severity} - {bug.title} at ({current_x:.1f}, {current_y:.1f})")
                    self.detector.export_repro_media(bug, os.path.join(self.output_dir, "evidence"))
                    report.bugs.append(bug)
                    if bug.severity == "CRITICAL":
                        report.critical_count += 1

                time.sleep(tick_rate)

        finally:
            self.bridge.close()

        report.duration_seconds = time.time() - start_time
        report.total_frames = duration_steps
        report.total_bugs_found = len(report.bugs)

        # Generate HTML Dashboard
        dashboard_path = self.reporter.generate_html_dashboard(report)
        print(f"\n QA Audit Complete! Interactive HTML Report: {dashboard_path}")
        return report
