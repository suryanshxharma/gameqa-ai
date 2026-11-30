"""
GameQA Data Models.
Defines structured schemas for bug occurrences, telemetric snapshots, and test reports.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
import time

@dataclass
class BugEvent:
    bug_id: str
    category: str               # "SOFTLOCK", "OUT_OF_BOUNDS", "INFINITE_LOOP", "PERFORMANCE_DROP", "CRASH"
    severity: str               # "CRITICAL", "HIGH", "MEDIUM", "LOW"
    title: str
    description: str
    step: int
    coordinates: Dict[str, float]
    repro_sequence: List[str]   # Joypad input sequence leading to bug
    video_clip_path: str
    screenshot_path: str
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class TestSessionReport:
    session_id: str
    game_title: str
    target_build: str
    duration_seconds: float
    total_frames: int
    total_bugs_found: int
    critical_count: int
    bugs: List[BugEvent] = field(default_factory=list)
    performance_metrics: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
