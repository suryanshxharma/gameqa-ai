"""
GameQA Command Line Interface for Developers and CI/CD Pipelines.
"""

import argparse
import sys
import os

from gameqa.runner import GameQAHarness

def run_test_cmd(args):
    print("=" * 70)
    print("🛡️ GAMEQA AI: AUTONOMOUS GAME QA & PLAYTESTING PLATFORM")
    print(f"Target: {args.target} | Duration: {args.steps} steps | Report Dir: {args.output}")
    print("=" * 70)

    # Example built-in environment for test verification
    try:
        import gym_super_mario_bros
        from nes_py.wrappers import JoypadSpace
        from gym_super_mario_bros.actions import RIGHT_ONLY

        env = gym_super_mario_bros.make(args.target, render_mode='rgb_array')
        action_names = ["NOOP", "RIGHT", "RIGHT+JUMP", "RIGHT+SPRINT", "RIGHT+SPRINT+JUMP"]
        env = JoypadSpace(env, RIGHT_ONLY)
    except Exception as e:
        print(f"Error initializing test environment: {e}")
        sys.exit(1)

    harness = GameQAHarness(
        game_title=args.target,
        target_build=args.build_id,
        output_dir=args.output
    )

    report = harness.run_qa_session(
        env=env,
        action_names=action_names,
        max_steps=args.steps,
        render=args.render
    )
    env.close()

    # CI/CD Exit Code: If critical blockers exist, fail the pipeline!
    if report.critical_count > 0:
        print(f"\n❌ CI/CD STATUS: FAILED ({report.critical_count} critical blockers detected).")
        sys.exit(1)
    elif report.total_bugs_found > 0:
        print(f"\n⚠️ CI/CD STATUS: WARNING ({report.total_bugs_found} non-critical issues detected).")
        sys.exit(0)
    else:
        print(f"\n✅ CI/CD STATUS: PASSED (0 regressions detected).")
        sys.exit(0)

def main():
    parser = argparse.ArgumentParser(
        prog="gameqa",
        description="B2B Autonomous Game QA & Automated Playtesting Platform"
    )
    subparsers = parser.add_subparsers(dest="command")

    test_parser = subparsers.add_parser("test", help="Run automated QA playtesting session")
    test_parser.add_argument("--target", default="SuperMarioBros-1-1-v0", help="Target game environment or build")
    test_parser.add_argument("--build-id", default="v1.0.4-rc1", help="Game build version/commit hash")
    test_parser.add_argument("--steps", type=int, default=500, help="Frames to test")
    test_parser.add_argument("-o", "--output", default="reports", help="Output directory for reports & clips")
    test_parser.add_argument("--render", action="store_true", help="Render gameplay on desktop screen")

    args = parser.parse_args()
    if args.command == "test":
        run_test_cmd(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
