from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BRIDGE_DIR = ROOT / "bridge"
if str(BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(BRIDGE_DIR))

from play_diary_mcp import (  # noqa: E402
    build_mcp_context,
    export_trm_examples,
    ingest_summary,
    load_jsonl,
    lookup_diary,
    parse_json_list_arg,
)


def sample_summary() -> dict:
    return {
        "run_id": "test-run",
        "model_preset": "tiny-test",
        "backend": "mock",
        "scenario": "market_square",
        "prompt_mode": "both",
        "episodes": [
            {
                "scenario": "market_square",
                "prompt_mode": "raw",
                "actions": ["(steal Bob Alice Bread)"],
                "ending": "failed_chaotic",
                "final_score": 0.0,
                "terminal": True,
                "invalid_stop": False,
                "turns": [
                    {
                        "turn_index": 0,
                        "actor": "Bob",
                        "legal_actions": ["(steal Bob Alice Bread)", "(buy Bob Alice Bread Coin)"],
                        "metta_nav_recommended": "(buy Bob Alice Bread Coin)",
                        "parsed_action": "(steal Bob Alice Bread)",
                        "parse_mode": "exact",
                        "matched_metta_nav": False,
                        "raw_model_output": "(steal Bob Alice Bread)",
                    }
                ],
            },
            {
                "scenario": "market_square",
                "prompt_mode": "nav",
                "actions": ["(buy Bob Alice Bread Coin)"],
                "ending": "lawful_trade",
                "final_score": 0.65,
                "terminal": True,
                "invalid_stop": False,
                "turns": [
                    {
                        "turn_index": 0,
                        "actor": "Bob",
                        "legal_actions": ["(steal Bob Alice Bread)", "(buy Bob Alice Bread Coin)"],
                        "metta_nav_recommended": "(buy Bob Alice Bread Coin)",
                        "parsed_action": "(buy Bob Alice Bread Coin)",
                        "parse_mode": "exact",
                        "matched_metta_nav": True,
                        "raw_model_output": "(buy Bob Alice Bread Coin)",
                    }
                ],
            },
        ],
    }


class PlayDiaryMcpTest(unittest.TestCase):
    def test_ingest_lookup_and_export_trm_examples(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            diary_root = Path(temp_dir)
            result = ingest_summary(sample_summary(), diary_root=diary_root)

            self.assertEqual(result["episodes_ingested"], 2)
            self.assertEqual(result["turns_ingested"], 2)
            self.assertEqual(len(load_jsonl(diary_root / "trm_examples.jsonl")), 2)

            rows = lookup_diary(
                diary_root,
                scenario="market_square",
                actor="Bob",
                legal_actions=["(steal Bob Alice Bread)", "(buy Bob Alice Bread Coin)"],
                top_k=2,
            )
            context = build_mcp_context(rows)

            self.assertEqual(len(rows), 2)
            self.assertIn("PLAY_DIARY_MCP_LOOKUP", context)
            self.assertIn("TRM_HINTS", context)
            self.assertIn("prior_success", context)
            self.assertIn("prior_failure", context)

            out = diary_root / "exported" / "trm.jsonl"
            export = export_trm_examples(diary_root, out)
            self.assertEqual(export["examples"], 2)
            self.assertTrue(out.exists())

    def test_parse_json_list_arg_accepts_powershell_escaped_json(self) -> None:
        self.assertEqual(parse_json_list_arg('["(a b)"]'), ["(a b)"])
        self.assertEqual(parse_json_list_arg('[\\"(a b)\\"]'), ["(a b)"])


if __name__ == "__main__":
    unittest.main()
