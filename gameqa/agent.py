"""
Autonomous Exploratory QA Agent.
Combines curiosity-driven spatial boundary testing, chaos fuzzing,
and collision edge probing to actively search for geometry bugs and edge cases.
"""

import random
from typing import List, Tuple, Dict, Any

class ExploratoryTester:
    def __init__(self, action_names: List[str]):
        self.action_names = action_names
        self.mode = "EXPLORATION" # "EXPLORATION", "BOUNDARY_PROBING", "FUZZING"
        self.mode_timer = 0
        self.last_action_idx = 0
        self.prev_x = 40.0
        self.stuck_frames = 0
        self.recovery_countdown = 0

    def select_action(self, x: float, y: float, step: int) -> Tuple[int, str]:
        # Track if agent has reached a wall / obstacle
        if abs(x - self.prev_x) < 0.5:
            self.stuck_frames += 1
        else:
            self.stuck_frames = 0
        self.prev_x = x

        # If stuck against an obstacle for > 50 frames, trigger autonomous obstacle leap recovery
        # so the agent can keep exploring further down the map instead of staying locked on one wall!
        if self.stuck_frames >= 52 and self.recovery_countdown == 0:
            self.recovery_countdown = 25

        if self.recovery_countdown > 0:
            self.recovery_countdown -= 1
            act_idx = 4 if len(self.action_names) > 4 else 2
            return act_idx, "QA RECOVERY VAULT (UNSTUCK)"

        self.mode_timer += 1
        if self.mode_timer > 60:
            self.mode_timer = 0
            self.mode = random.choice(["EXPLORATION", "BOUNDARY_PROBING", "FUZZING"])

        if self.mode == "FUZZING":
            # Rapid random control changes to stress state machines
            act_idx = random.randint(0, len(self.action_names) - 1)
            return act_idx, f"CHAOS FUZZING [{self.action_names[act_idx]}]"

        elif self.mode == "BOUNDARY_PROBING":
            # Repetitive jumps against nearest wall/edge to test collision clipping
            act_idx = 4 if len(self.action_names) > 4 else 1
            return act_idx, f"COLLISION BOUNDARY PROBING"

        else:
            # Persistent progressive exploration (favoring sprint & jump)
            weights = [0.05, 0.35, 0.25, 0.25, 0.1][:len(self.action_names)]
            act_idx = random.choices(range(len(self.action_names)), weights=weights)[0]
            return act_idx, f"PROGRESSIVE EXPLORATION"
