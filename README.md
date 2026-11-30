# 🛡️ GameQA AI

> **B2B Autonomous Game QA & Automated Playtesting Platform for CI/CD Pipelines.**

GameQA AI is a developer-first automated game testing and quality assurance platform. Built to integrate directly into game studio build systems (GitHub Actions, Jenkins, local dev pipelines), GameQA AI uses autonomous exploratory agents, chaos fuzzing, and telemetry-based bug detection to uncover physics softlocks, out-of-bounds clipping, infinite loops, and performance regressions before shipping to production.

---

## 🌟 Core Value Proposition for Game Studios

- **Autonomous Exploratory Testing**: Doesn't require hand-scripted paths. The agent probes collision boundaries, stress-tests state machines with input fuzzing, and explores uncharted geometries.
- **Automated Bug Detection**:
  - **Player Softlocks**: Flags when inputs are registered with zero spatial displacement.
  - **Out-of-Bounds (OOB) Fallthroughs**: Detects physics boundary breaches and negative space clipping.
  - **Performance / FPS Dips**: Captures sudden rendering stalls and input lag anomalies.
- **Developer-Ready Evidence Packages**:
  - Generates interactive **HTML Audit Dashboards**.
  - Automatically exports 5-second **MP4 Video Reproduction Clips** and screenshots of the exact failure state.
  - Produces formatted **Markdown / Jira Bug Tickets** with exact button sequences to reproduce the glitch.
- **CI/CD Quality Gate**: Returns exit code `1` on critical blockers to block broken builds from being deployed.

---

## 📂 Architecture

```text
gameqa-ai/
├── gameqa/
│   ├── models.py      # Structured schemas for BugEvents and TestSessionReports
│   ├── detectors.py   # Softlock, OOB, and performance anomaly detectors
│   ├── agent.py       # Exploratory tester with boundary probing & chaos fuzzing
│   ├── reporting.py   # Interactive HTML dashboards & Jira markdown tickets
│   ├── runner.py      # Test execution harness & evidence export engine
│   └── cli.py         # Developer CLI for terminal and CI/CD pipelines
├── tests/
│   └── test_detectors.py # Unit tests for bug detection logic
├── pyproject.toml     # Package manifest
└── README.md
```

---

## 🚀 Quick Start

### 1. Installation
Clone and install the package inside your virtual environment:

```bash
git clone https://github.com/suryanshxharma/gameqa-ai.git
cd gameqa-ai
pip install -e .
```

### 2. Run Automated QA Session
Run an automated playtesting session against a build:

```bash
python -m gameqa.cli test --target SuperMarioBros-1-1-v0 --build-id "v1.2.0-rc3" --steps 1000
```

### 3. View Interactive QA Report
Open the generated report in your browser:
```bash
open reports/qa_audit_*.html
```

---

## 📄 License
MIT License.
