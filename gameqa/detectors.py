"""
Automated Bug Detection Engine.
Monitors visual telemetry, spatial displacement, collision clipping,
and game state divergence in real-time to flag bugs.
"""

from typing import List, Dict, Any, Optional, Tuple
import cv2
import numpy as np
from gameqa.models import BugEvent

class BugDetector:
    def __init__(
        self,
        softlock_threshold_frames: int = 50,
        oob_y_threshold: float = -100.0,
        fps_drop_threshold: float = 20.0
    ):
        self.softlock_threshold_frames = softlock_threshold_frames
        self.oob_y_threshold = oob_y_threshold
        self.fps_drop_threshold = fps_drop_threshold

        self.last_positions: List[Tuple[float, float]] = []
        self.stuck_counter = 0
        self.recent_actions: List[str] = []
        self.recent_frames: List[np.ndarray] = []
        self.max_history = 120 # 2 seconds of 60 FPS history for repro clipping
        self.logged_softlock_coords: List[Tuple[float, float]] = []
        self.last_bug_step = -100

    def update(
        self,
        frame: np.ndarray,
        action_name: str,
        x: float,
        y: float,
        step: int,
        fps: float = 60.0,
        game_metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[BugEvent]:
        """
        Processes a single frame and returns a BugEvent if an anomaly or regression is detected.
        """
        metadata = game_metadata or {}
        self.recent_actions.append(action_name)
        self.recent_frames.append(frame.copy())
        if len(self.recent_actions) > self.max_history:
            self.recent_actions.pop(0)
            self.recent_frames.pop(0)

        # Cooldown check: prevent duplicate spam within 30 frames of another bug
        if step - self.last_bug_step < 30:
            return None

        # 1. Softlock Detection: Active control inputs registered, but 0 spatial movement across N frames
        is_moving_action = action_name not in ("NOOP", "IDLE")
        if self.last_positions and (x, y) == self.last_positions[-1] and is_moving_action:
            self.stuck_counter += 1
        else:
            self.stuck_counter = 0

        self.last_positions.append((x, y))
        if len(self.last_positions) > 60:
            self.last_positions.pop(0)

        # Trigger Softlock Bug (only once per unique spatial coordinate within 8px radius)
        if self.stuck_counter >= self.softlock_threshold_frames:
            self.stuck_counter = 0
            is_duplicate = any(abs(x - lx) < 8.0 and abs(y - ly) < 8.0 for lx, ly in self.logged_softlock_coords)
            if not is_duplicate:
                self.logged_softlock_coords.append((x, y))
                self.last_bug_step = step
                return BugEvent(
                    bug_id=f"BUG-SOFTLOCK-{step}",
                    category="SOFTLOCK",
                    severity="HIGH",
                    title=f"Player Geometry Softlock at X={x:.1f}, Y={y:.1f}",
                    description=f"Player is trapped in collision geometry. Continuous directional input '{action_name}' registered for {self.softlock_threshold_frames} frames with 0 displacement.",
                    step=step,
                    coordinates={"x": x, "y": y},
                    repro_sequence=list(self.recent_actions[-20:]),
                    video_clip_path="",
                    screenshot_path=""
                )

        # 2. Out-of-Bounds (OOB) / Void Fall Detection
        if y < self.oob_y_threshold or metadata.get("out_of_bounds", False):
            self.last_bug_step = step
            return BugEvent(
                bug_id=f"BUG-OOB-{step}",
                category="OUT_OF_BOUNDS",
                severity="CRITICAL",
                title=f"Out of Bounds / Collision Fallthrough at X={x:.1f}, Y={y:.1f}",
                description=f"Entity breached ground collision bounds and fell into negative space (Y={y:.1f}).",
                step=step,
                coordinates={"x": x, "y": y},
                repro_sequence=list(self.recent_actions[-20:]),
                video_clip_path="",
                screenshot_path=""
            )

        # 3. Severe Performance / FPS Stutter (ignore initial startup frame 1..10)
        if fps < self.fps_drop_threshold and step > 15:
            self.last_bug_step = step
            return BugEvent(
                bug_id=f"BUG-PERF-{step}",
                category="PERFORMANCE_DROP",
                severity="MEDIUM",
                title=f"Frame Pacing Anomaly ({fps:.1f} FPS) at step {step}",
                description=f"Rendering pipeline dropped below critical threshold ({fps:.1f} FPS vs target 60 FPS).",
                step=step,
                coordinates={"x": x, "y": y},
                repro_sequence=list(self.recent_actions[-10:]),
                video_clip_path="",
                screenshot_path=""
            )

        return None

    def export_repro_media(self, bug: BugEvent, output_dir: str):
        """
        Saves a 5-second video clip and screenshot of the exact failure point.
        """
        import os
        os.makedirs(output_dir, exist_ok=True)
        shot_path = os.path.join(output_dir, f"{bug.bug_id}.jpg")
        video_path = os.path.join(output_dir, f"{bug.bug_id}.mp4")

        if self.recent_frames:
            # Save screenshot of failure
            last_frame = self.recent_frames[-1]
            cv2.imwrite(shot_path, cv2.cvtColor(last_frame, cv2.COLOR_RGB2BGR))
            bug.screenshot_path = shot_path

            # Export MP4 reproduction clip
            h, w = last_frame.shape[:2]
            writer = cv2.VideoWriter(video_path, cv2.VideoWriter_fourcc(*'mp4v'), 30, (w, h))
            for f in self.recent_frames:
                writer.write(cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
            writer.release()
            bug.video_clip_path = video_path
