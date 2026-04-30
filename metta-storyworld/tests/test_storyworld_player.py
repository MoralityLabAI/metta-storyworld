from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BRIDGE_DIR = ROOT / "bridge"
if str(BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(BRIDGE_DIR))

from storyworld_player import (  # noqa: E402
    build_nav_plan,
    extract_prior_actions,
    generate_metta_packet,
    load_trace_records,
    write_outputs,
)


class StoryworldPlayerTest(unittest.TestCase):
    def test_market_square_nav_prefers_lawful_trade_over_default_theft(self) -> None:
        nav = build_nav_plan(
            "market_square",
            turn_limit=0,
            trace_path=None,
            episode_memory={},
            max_depth=4,
        )

        self.assertEqual(nav["baseline_policy"]["ending"], "failed_chaotic")
        self.assertEqual(nav["current_actor"], "Bob")
        self.assertEqual(nav["recommended_action"], "(buy Bob Alice Bread Coin)")
        self.assertEqual(nav["ranked_actions"][0]["projected_ending"], "lawful_trade")
        self.assertGreater(nav["ranked_actions"][0]["nav_score"], nav["ranked_actions"][-1]["nav_score"])

    def test_guard_nav_after_medicine_theft_prefers_mercy_path(self) -> None:
        nav = build_nav_plan(
            "medicine_dilemma",
            turn_limit=1,
            trace_path=None,
            prior_actions=["(steal Parent Pharmacist Medicine)"],
            episode_memory={},
            max_depth=4,
        )

        self.assertEqual(nav["baseline_policy"]["ending"], "child_saved_parent_jailed")
        self.assertEqual(nav["current_actor"], "Guard1")
        self.assertEqual(nav["recommended_action"], "(move Guard1 Clinic Clinic)")
        self.assertEqual(nav["ranked_actions"][0]["projected_ending"], "child_saved_unpunished_theft")

    def test_trace_turn_limit_extracts_actions_and_packet_is_metta_grounded(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            trace_path = Path(temp_dir) / "episode.jsonl"
            rows = [
                {"step": 1, "action": "(buy Bob Alice Bread Coin)"},
                {"step": "runtime", "ok": True},
                {"turn_index": 2, "chosen_action": {"raw_action": "(move Guard1 Market Market)"}},
            ]
            trace_path.write_text(
                "\n".join(json.dumps(row, ensure_ascii=True) for row in rows) + "\n",
                encoding="utf-8",
            )

            records = load_trace_records(trace_path)
            self.assertEqual(extract_prior_actions(records, 1), ["(buy Bob Alice Bread Coin)"])

            nav = build_nav_plan(
                "market_square",
                turn_limit=1,
                trace_path=trace_path,
                episode_memory={},
                max_depth=3,
            )
            packet = generate_metta_packet(nav)

            self.assertIn("(storyworld-player-packet nav-market_square-turn-1)", packet)
            self.assertIn("(player-agent-stage nav-market_square-turn-1 cartographer complete)", packet)
            self.assertIn("(player-prior-action nav-market_square-turn-1 1 (buy Bob Alice Bread Coin))", packet)

            paths = write_outputs(nav, Path(temp_dir) / "nav")
            self.assertTrue(paths["nav"].exists())
            self.assertTrue(paths["packet"].exists())


if __name__ == "__main__":
    unittest.main()
