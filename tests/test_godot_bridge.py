"""
Unit and integration tests for Godot QA Bridge and Godot telemetry adapter.
"""

import unittest
from unittest.mock import MagicMock
from gameqa.adapters.godot_bridge import GodotEngineBridge, GodotTelemetry
from gameqa.godot_runner import GodotQAHarness

class TestGodotBridge(unittest.TestCase):
    def test_telemetry_deserialization(self):
        bridge = GodotEngineBridge()
        bridge.sock = MagicMock()
        # Mock receiving a telemetry JSON line
        raw = '{"type":"telemetry","timestamp":1.25,"fps":59.9,"pos_x":205.4,"pos_y":456.0,"vel_x":150.0,"vel_y":0.0,"is_on_floor":true,"is_on_wall":false,"wall_normal":[0.0,0.0],"static_memory":2048000}\n'
        bridge.sock.recv.return_value = raw.encode('utf-8')

        telemetry = bridge.poll_telemetry()
        self.assertIsNotNone(telemetry)
        self.assertEqual(telemetry.pos_x, 205.4)
        self.assertEqual(telemetry.pos_y, 456.0)
        self.assertTrue(telemetry.is_on_floor)
        self.assertEqual(telemetry.fps, 59.9)

    def test_send_action(self):
        bridge = GodotEngineBridge()
        bridge.sock = MagicMock()
        bridge.send_action("move_right", True)
        bridge.sock.sendall.assert_called_once()
        sent = bridge.sock.sendall.call_args[0][0].decode('utf-8')
        self.assertIn('"action": "move_right"', sent)
        self.assertIn('"pressed": true', sent)

if __name__ == "__main__":
    unittest.main()
