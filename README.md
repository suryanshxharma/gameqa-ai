# 🛡️ GameQA AI — Autonomous Game QA & Automated Playtesting Platform

[![CI/CD Status](https://img.shields.io/badge/CI%2FCD-Quality%20Gate%20Enabled-brightgreen)](https://github.com/suryanshxharma/gameqa-ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey)](https://github.com/suryanshxharma/gameqa-ai)
[![Engines](https://img.shields.io/badge/Engines-Godot%20%7C%20Unity%20%7C%20Custom-orange)](https://github.com/suryanshxharma/gameqa-ai)

**GameQA AI** is a production-grade automated playtesting and QA platform designed for game studios. It runs autonomous bot agents across builds to probe collision boundaries, catch geometry softlocks, detect negative-space out-of-bounds (OOB) fallthroughs, flag frame-pacing drops, and export actionable repro assets (5-second MP4 video evidence, screenshots, and interactive HTML dashboards).

---

## ⚡ Core Capabilities

- **Engine-Level Telemetry & Control Bridge**: Direct TCP socket bridge (`gameqa_bridge.gd` for Godot) capturing internal state coordinates, velocity vectors, floor/wall collision normals, and memory usage with zero screen-scraping lag.
- **Autonomous Playtesting Personas**:
  - *Progressive Exploration*: Steady forward exploration with obstacle progression.
  - *Collision Boundary Probing*: Probes wall seams, corners, and jump collision ceilings.
  - *Chaos Fuzzing*: Rapid randomized input combinations to trigger race conditions.
  - *Autonomous Recovery Vault*: Un-stucks the agent after documenting anomalies to explore deeper game areas.
- **Precision Bug Detection**:
  - **Player Geometry Softlocks**: Detects movement stall against geometry despite continuous forward input. Spatial proximity clustering eliminates duplicate bug spam.
  - **Negative-Space Out-Of-Bounds (OOB)**: Detects collision failure and falling into the void.
  - **Frame Pacing & Performance Stutters**: Monitors micro-stutters and sudden FPS drops.
- **Auto-Exported Repro Evidence**:
  - Instant 5-second MP4 video repro clips centered on the bug.
  - HD failure screenshot showing exact player coordinates.
  - Ready-to-file Jira / GitHub Markdown ticket templates.
  - Self-contained, dark-mode interactive HTML audit dashboard.
- **CI/CD Quality Gate**: Returns exit code `1` on critical blockers to automatically halt broken game builds before release.

---

## 🚀 Quickstart

### 1. Installation
Clone the repository and install dependencies:
```bash
git clone https://github.com/suryanshxharma/gameqa-ai.git
cd gameqa-ai
pip install -e .
```

### 2. Run Engine Playtest (Godot)
Launch an autonomous playtesting session against a Godot game build:
```bash
# Run headless QA session (300 frames)
gameqa test --engine godot --steps 300

# Run with visible game window
gameqa test --engine godot --steps 300 --render
```

### 3. Run Benchmark Playtest (Classic Platformer)
```bash
gameqa test --engine mario --steps 500
```

---

## 📊 CI/CD Pipeline Integration

Add GameQA to your GitHub Actions or GitLab CI workflow:

```yaml
name: Game Engine QA Audit

on:
  push:
    branches: [ main, staging ]
  pull_request:
    branches: [ main ]

jobs:
  playtest:
    runs-on: macos-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install GameQA
        run: pip install -e .
      - name: Execute Autonomous QA Suite
        run: |
          gameqa test --engine godot --steps 1000 --output reports
      - name: Upload QA Audit Dashboard & Evidence
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: gameqa-audit-report
          path: reports/
```

If critical blockers are detected (softlocks, out-of-bounds fallthroughs), `gameqa` exits with `code 1`, preventing defective builds from reaching production.

---

## 🏗️ Architecture

```
gameqa-ai/
├── gameqa/
│   ├── adapters/
│   │   └── godot_bridge.py      # TCP bridge adapter & telemetry client
│   ├── godot_addon/
│   │   └── gameqa_bridge.gd     # Lightweight engine addon for Godot 4.x
│   ├── agent.py                 # Multi-persona exploratory testing bots
│   ├── detectors.py             # Spatial clustering & anomaly detection
│   ├── models.py                # Dataclasses (BugEvent, TestSessionReport)
│   ├── reporting.py             # Interactive HTML dashboards & Jira tickets
│   ├── runner.py                # Generic simulation harness
│   ├── godot_runner.py          # Subprocess Godot harness
│   └── cli.py                   # Unified CLI runner
├── test_project/                # Benchmark 2D engine test world with seed bugs
├── tests/                       # Unit and integration test suite
└── reports/                     # Generated dashboards, screenshots, and clips
```

---

## 📄 License
MIT License. Built for modern game development teams.
