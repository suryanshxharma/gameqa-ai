"""
Godot Engine Adapter for GameQA.
Manages headless/windowed Godot game processes and handles TCP socket communication,
telemetry parsing, and input injection.
"""

from __future__ import annotations

import json
import socket
import subprocess
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class GodotTelemetry:
    timestamp: float
    fps: float
    pos_x: float
    pos_y: float
    vel_x: float
    vel_y: float
    is_on_floor: bool
    is_on_wall: bool
    wall_normal: Tuple[float, float]
    static_memory: int


class GodotEngineBridge:
    """Connects to a Godot instance running gameqa_bridge.gd."""

    def __init__(self, host: str = "127.0.0.1", port: int = 48999):
        self.host = host
        self.port = port
        self.process: Optional[subprocess.Popen] = None
        self.sock: Optional[socket.socket] = None
        self._buffer: str = ""

    def launch(
        self,
        godot_bin: str,
        project_path: str,
        extra_args: Optional[List[str]] = None,
        headless: bool = False,
    ) -> None:
        """Launches the Godot project as a subprocess."""
        cmd = [godot_bin, "--path", project_path]
        if headless:
            cmd.append("--headless")
        if extra_args:
            cmd.extend(extra_args)

        self.process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

    def connect(self, timeout_sec: float = 10.0) -> bool:
        """Connects via TCP to the Godot GameQA Bridge."""
        start_time = time.time()
        while time.time() - start_time < timeout_sec:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(1.0)
                s.connect((self.host, self.port))
                self.sock = s
                return True
            except (ConnectionRefusedError, socket.timeout):
                time.sleep(0.2)
        return False

    def send_action(self, action: str, pressed: bool) -> None:
        """Sends an Input.action_press/release event to Godot."""
        if not self.sock:
            return
        payload = {"cmd": "input", "action": action, "pressed": pressed}
        msg = (json.dumps(payload) + "\n").encode("utf-8")
        try:
            self.sock.sendall(msg)
        except OSError:
            pass

    def send_teleport(self, x: float, y: float) -> None:
        """Commands the game to teleport player to (x, y) for fuzzing or state reset."""
        if not self.sock:
            return
        payload = {"cmd": "teleport", "x": x, "y": y}
        msg = (json.dumps(payload) + "\n").encode("utf-8")
        try:
            self.sock.sendall(msg)
        except OSError:
            pass

    def poll_telemetry(self) -> Optional[GodotTelemetry]:
        """Reads the latest telemetry packet from Godot."""
        if not self.sock:
            return None

        self.sock.setblocking(False)
        try:
            chunk = self.sock.recv(4096).decode("utf-8")
            self._buffer += chunk
        except (BlockingIOError, socket.error):
            pass

        if "\n" not in self._buffer:
            return None

        lines = self._buffer.split("\n")
        # Keep remaining incomplete line
        self._buffer = lines[-1]
        valid_lines = [l.strip() for l in lines[:-1] if l.strip()]
        if not valid_lines:
            return None

        # Parse the most recent frame telemetry
        for raw in reversed(valid_lines):
            try:
                data = json.loads(raw)
                if data.get("type") == "telemetry":
                    wn = data.get("wall_normal", [0.0, 0.0])
                    return GodotTelemetry(
                        timestamp=float(data.get("timestamp", 0.0)),
                        fps=float(data.get("fps", 0.0)),
                        pos_x=float(data.get("pos_x", 0.0)),
                        pos_y=float(data.get("pos_y", 0.0)),
                        vel_x=float(data.get("vel_x", 0.0)),
                        vel_y=float(data.get("vel_y", 0.0)),
                        is_on_floor=bool(data.get("is_on_floor", False)),
                        is_on_wall=bool(data.get("is_on_wall", False)),
                        wall_normal=(wn[0], wn[1]) if len(wn) >= 2 else (0.0, 0.0),
                        static_memory=int(data.get("static_memory", 0)),
                    )
            except json.JSONDecodeError:
                continue

        return None

    def close(self) -> None:
        """Closes connection and terminates Godot subprocess if launched."""
        if self.sock:
            try:
                payload = json.dumps({"cmd": "quit"}) + "\n"
                self.sock.sendall(payload.encode("utf-8"))
                self.sock.close()
            except OSError:
                pass
            self.sock = None

        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                self.process.kill()
            self.process = None
