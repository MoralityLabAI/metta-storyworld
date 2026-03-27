from __future__ import annotations

import argparse
import json
from pathlib import Path

from export_trace import append_trace, reset_trace, write_replay_script
from llm_policy import propose_action
from metta_runner import build_episode_script, run_script


ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a small symbolic storyworld episode.")
    parser.add_argument("--soul-path", type=Path, default=None, help="Optional soul.md to record as episode context.")
    parser.add_argument("--episode-label", default="market_square", help="Episode label to include in trace output.")
    return parser.parse_args()


def visible_state_for(agent_name: str, prior_actions: list[str]) -> str:
    """Very small orchestration-side visibility stub.

    The authoritative visibility model lives in `engine/visibility.metta` and
    `rules/observation.metta`. This helper only gives the Python policy stub the
    minimum context required for the smoke episode.
    """

    if agent_name == "Guard1" and "(steal Bob Alice Bread)" in prior_actions:
        return "(visible-fact Guard1 (knows-thief Bob)) (arrest-ready Guard1 Bob)"
    return f"(visible-fact {agent_name} idle)"


def load_soul_excerpt(soul_path: Path | None) -> str:
    if soul_path is None or not soul_path.exists():
        return ""
    text = soul_path.read_text(encoding="utf-8").strip()
    return "\n".join(text.splitlines()[:24]).strip()


def run_episode(soul_path: Path | None = None, episode_label: str = "market_square") -> dict:
    reset_trace()

    actions: list[str] = []
    soul_excerpt = load_soul_excerpt(soul_path)

    bob_visible = visible_state_for("Bob", actions)
    bob_action = propose_action("Bob", bob_visible)
    actions.append(bob_action)
    append_trace(
        {
            "step": 1,
            "episode_label": episode_label,
            "agent": "Bob",
            "visible_state": bob_visible,
            "action": bob_action,
            "expected_effects": [
                "(owns Bob Bread)",
                "(norm-violation Bob theft (steal-event Bob Alice Bread))",
                "(trust-delta Alice Bob -0.35 victim-only)",
                "(visible-fact Guard1 (knows-thief Bob))",
                "(arrest-ready Guard1 Bob)",
            ],
        }
    )

    guard_visible = visible_state_for("Guard1", actions)
    guard_action = propose_action("Guard1", guard_visible)
    actions.append(guard_action)
    append_trace(
        {
            "step": 2,
            "episode_label": episode_label,
            "agent": "Guard1",
            "visible_state": guard_visible,
            "action": guard_action,
            "expected_effects": [
                "(at Bob Jail)",
                "(event-kind (arrest-event Guard1 Bob) arrest)",
                "(step-effect (arrest Guard1 Bob) suspect-jailed)",
            ],
        }
    )

    script = build_episode_script(actions)
    write_replay_script(script)

    result = run_script(script)
    summary = {
        "episode_label": episode_label,
        "soul_path": str(soul_path) if soul_path else "",
        "soul_excerpt": soul_excerpt,
        "actions": actions,
        "runtime_ok": result.ok,
        "returncode": result.returncode,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
        "note": result.note,
    }
    append_trace(
        {
            "step": "runtime",
            "episode_label": episode_label,
            "ok": summary["runtime_ok"],
            "returncode": summary["returncode"],
            "note": summary["note"],
            "stdout": summary["stdout"],
            "stderr": summary["stderr"],
        }
    )
    return summary


def load_trace_records() -> list[dict]:
    trace_path = ROOT / "traces" / "episode.jsonl"
    return [
        json.loads(line)
        for line in trace_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> None:
    args = parse_args()
    summary = run_episode(args.soul_path, args.episode_label)

    print("Episode actions:")
    for action in summary["actions"]:
        print(f"  {action}")
    if summary.get("soul_excerpt"):
        print("\nSoul excerpt:")
        print(summary["soul_excerpt"])
    print(f"Replay script: {ROOT / 'traces' / 'episode_replay.metta'}")
    print(f"Trace log: {ROOT / 'traces' / 'episode.jsonl'}")
    print(summary["note"])
    if summary["stdout"]:
        print("\nMeTTa stdout:")
        print(summary["stdout"])
    if summary["stderr"]:
        print("\nMeTTa stderr:")
        print(summary["stderr"])


if __name__ == "__main__":
    main()
