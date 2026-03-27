from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BRIDGE_DIR = ROOT / "bridge"
if str(BRIDGE_DIR) not in sys.path:
    sys.path.insert(0, str(BRIDGE_DIR))

from metta_runner import build_episode_script, run_script  # noqa: E402
from run_episode import load_trace_records, run_episode  # noqa: E402


class SmokeEpisodeTest(unittest.TestCase):
    def test_two_step_episode_exports_expected_trace(self) -> None:
        summary = run_episode()
        self.assertTrue(summary["runtime_ok"], msg=summary["stderr"] or summary["stdout"])

        records = load_trace_records()
        action_records = [record for record in records if isinstance(record["step"], int)]
        runtime_records = [record for record in records if record["step"] == "runtime"]

        self.assertEqual(len(action_records), 2)
        self.assertGreaterEqual(len(runtime_records), 1)

        bob_step, guard_step = action_records
        runtime_step = runtime_records[-1]

        self.assertEqual(bob_step["action"], "(steal Bob Alice Bread)")
        self.assertIn("(norm-violation Bob theft (steal-event Bob Alice Bread))", bob_step["expected_effects"])
        self.assertIn("(arrest-ready Guard1 Bob)", bob_step["expected_effects"])

        self.assertEqual(guard_step["action"], "(arrest Guard1 Bob)")
        self.assertIn("(at Bob Jail)", guard_step["expected_effects"])
        self.assertIn("(step-effect (arrest Guard1 Bob) suspect-jailed)", guard_step["expected_effects"])

        self.assertTrue(runtime_step["ok"])
        self.assertEqual(runtime_step["returncode"], 0)
        self.assertIn("episode-step-advanced", runtime_step["stdout"])

    def test_arrest_requires_native_metta_readiness_and_violation(self) -> None:
        result = run_script(build_episode_script(["(arrest Guard1 Bob)"]))
        self.assertTrue(result.ok, msg=result.stderr or result.stdout)
        self.assertNotIn("suspect-jailed", result.stdout)
        self.assertNotIn("(at Bob Jail)", result.stdout)


if __name__ == "__main__":
    unittest.main()
