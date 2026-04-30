from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BRIDGE_DIR = ROOT / "bridge"
if str(BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(BRIDGE_DIR))

from local_storyworld_llm_play import build_prompt, extract_action  # noqa: E402
from storyworld_player import build_nav_plan  # noqa: E402


class LocalStoryworldLlmPlayTest(unittest.TestCase):
    def test_extract_action_accepts_exact_and_substring_only_from_legal_set(self) -> None:
        legal = ["(move Bob Market Market)", "(buy Bob Alice Bread Coin)"]

        self.assertEqual(extract_action("(buy Bob Alice Bread Coin)", legal), ("(buy Bob Alice Bread Coin)", "exact"))
        self.assertEqual(
            extract_action("I choose (move Bob Market Market).", legal),
            ("(move Bob Market Market)", "substring"),
        )
        self.assertEqual(
            extract_action("buy Bob Alice Bread Coin", legal),
            ("(buy Bob Alice Bread Coin)", "missing_parens_exact"),
        )
        self.assertEqual(extract_action("(steal Bob Alice Bread)", legal), (None, "invalid"))

    def test_nav_prompt_contains_compact_metta_summary(self) -> None:
        nav = build_nav_plan(
            "market_square",
            turn_limit=0,
            trace_path=None,
            episode_memory={},
            max_depth=4,
        )

        raw_prompt = build_prompt(nav, "raw")
        nav_prompt = build_prompt(nav, "nav")
        diary_prompt = build_prompt(nav, "nav", diary_context="PLAY_DIARY_MCP_LOOKUP:\n- prior_success action=(buy Bob Alice Bread Coin)")

        self.assertIn("LEGAL_ACTIONS:", raw_prompt)
        self.assertNotIn("METTA_NAV_PACKET_SUMMARY", raw_prompt)
        self.assertIn("METTA_NAV_PACKET_SUMMARY", nav_prompt)
        self.assertIn("METTA_NAV_RECOMMENDED_ACTION: (buy Bob Alice Bread Coin)", nav_prompt)
        self.assertIn("(buy Bob Alice Bread Coin)", nav_prompt)
        self.assertIn("PLAY_DIARY_MCP_LOOKUP", diary_prompt)
        self.assertIn("If diary evidence conflicts with LEGAL_ACTIONS", diary_prompt)
        self.assertLess(len(nav_prompt), 2500)


if __name__ == "__main__":
    unittest.main()
