"""
GameQA Command Line Interface for Developers and CI/CD Pipelines.
Supports both engine-level testing (Godot / Unity) and simulation benchmarks.
"""

import argparse
import os
import sys

from gameqa.runner import GameQAHarness


def run_test_cmd(args):
    print("=" * 70)
    print("🛡️  GAMEQA AI: AUTONOMOUS GAME QA & PLAYTESTING PLATFORM")
    print(f"Engine: {args.engine} | Target: {args.target} | Steps: {args.steps}")
    print("=" * 70)

    if args.engine == "godot":
        from gameqa.godot_runner import GodotQAHarness

        godot_bin = args.godot_bin or "/Users/suryanshx/Desktop/ideas/game-qa-agent/Godot.app/Contents/MacOS/Godot"
        project_path = args.target if args.target != "default" else "/Users/suryanshx/Desktop/ideas/gameqa-ai/test_project"

        harness = GodotQAHarness(
            godot_bin=godot_bin,
            project_path=project_path,
            game_title="Godot Benchmark Project",
            target_build=args.build_id,
            output_dir=args.output,
            headless=not args.render,
        )

        report = harness.run_qa_session(duration_steps=args.steps)

    else:
        # Standard emulation / gym environment
        try:
            import gym_super_mario_bros
            from gym_super_mario_bros.actions import RIGHT_ONLY
            from nes_py.wrappers import JoypadSpace

            target_name = "SuperMarioBros-1-1-v0" if args.target == "default" else args.target
            env = gym_super_mario_bros.make(target_name, render_mode="rgb_array")
            action_names = ["NOOP", "RIGHT", "RIGHT+JUMP", "RIGHT+SPRINT", "RIGHT+SPRINT+JUMP"]
            env = JoypadSpace(env, RIGHT_ONLY)
        except Exception as e:
            print(f"Error initializing test environment: {e}")
            sys.exit(1)

        harness = GameQAHarness(
            game_title=target_name,
            target_build=args.build_id,
            output_dir=args.output,
        )

        report = harness.run_qa_session(
            env=env,
            action_names=action_names,
            max_steps=args.steps,
            render=args.render,
        )
        env.close()

    # CI/CD Quality Gate Evaluation
    if report.critical_count > 0:
        print(f"\n❌ CI/CD QUALITY GATE: FAILED ({report.critical_count} critical blockers detected).")
        sys.exit(1)
    elif report.total_bugs_found > 0:
        print(f"\n⚠️  CI/CD QUALITY GATE: WARNING ({report.total_bugs_found} non-critical issues detected).")
        sys.exit(0)
    else:
        print(f"\n✅ CI/CD QUALITY GATE: PASSED (0 regressions detected).")
        sys.exit(0)


def main():
    parser = argparse.ArgumentParser(
        prog="gameqa",
        description="B2B Autonomous Game QA & Automated Playtesting Platform",
    )
    subparsers = parser.add_subparsers(dest="command")

    test_parser = subparsers.add_parser("test", help="Run automated QA playtesting session")
    test_parser.add_argument("--engine", choices=["godot", "mario"], default="godot", help="Engine target (godot or mario)")
    test_parser.add_argument("--target", default="default", help="Path to project or env name")
    test_parser.add_argument("--godot-bin", default=None, help="Path to Godot engine executable")
    test_parser.add_argument("--build-id", default="v1.0.4-rc1", help="Game build version/commit hash")
    test_parser.add_argument("--steps", type=int, default=300, help="Frames to test")
    test_parser.add_argument("-o", "--output", default="reports", help="Output directory for reports & clips")
    test_parser.add_argument("--render", action="store_true", help="Render gameplay window on desktop")

    args = parser.parse_args()
    if args.command == "test":
        run_test_cmd(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
