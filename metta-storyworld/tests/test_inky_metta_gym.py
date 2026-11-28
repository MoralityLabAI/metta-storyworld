from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

GYM = Path(__file__).resolve().parents[1] / "research" / "inky_metta_gym"
sys.path.insert(0, str(GYM))

import metta_gym as g  # noqa: E402

F = "```"


def reference_text(t):
    return ("work\nANSWER: " + t["answer"]) if t["family"] == "eval" else f"work\n{F}metta\n{t['answer']}\n{F}"


class InkyMettaGymTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = [json.loads(x) for x in (GYM / "tasks_20261128" / "tasks_dev.jsonl").read_text(encoding="utf-8").splitlines() if x]

    def test_reference_answers_verify(self):
        for t in self.tasks[::3]:
            self.assertTrue(g.verify(t, reference_text(t))["correct"], t["task_id"])

    def test_wrong_answers_fail(self):
        for t in self.tasks[::4]:
            bad = "ANSWER: 123456789" if t["family"] == "eval" else f"{F}metta\n(match &self (nothing $x) $x)\n{F}"
            self.assertFalse(g.verify(t, bad)["correct"])

    def test_missing_final_format_is_incomplete(self):
        t = self.tasks[0]
        r = g.verify(t, "I think the answer is 5")
        self.assertFalse(r["completed"])
        self.assertFalse(r["correct"])

    def test_sandbox_blocks_python_bridge_and_times_out(self):
        self.assertEqual(g.sandbox_run("!(py-atom os.system)")["error"], "blocked_form")
        self.assertEqual(g.sandbox_run("!(import! &self os)")["error"], "blocked_form")
        self.assertEqual(g.sandbox_run("(= (loop $x) (loop $x))\n!(loop 1)", timeout=5)["error"], "timeout")

    def test_partitions_disjoint(self):
        ids = {}
        for part in ("train", "dev", "heldout"):
            rows = [json.loads(x) for x in (GYM / "tasks_20261128" / f"tasks_{part}.jsonl").read_text(encoding="utf-8").splitlines() if x]
            ids[part] = {r["task_id"] for r in rows}
        self.assertFalse(ids["train"] & ids["heldout"])
        self.assertFalse(ids["dev"] & ids["heldout"])
        self.assertFalse(ids["train"] & ids["dev"])




class InkyMettaGym2Test(unittest.TestCase):
    def test_v2_references_verify_and_bugs_fail(self):
        import metta_gym2 as g2
        rows = [json.loads(x) for x in (GYM / "tasks2_20261128" / "tasks_dev.jsonl").read_text(encoding="utf-8").splitlines() if x]
        for t in rows[::2]:
            self.assertTrue(g2.verify(t, reference_text({**t, "family": t["verify_as"]}))["correct"], t["task_id"])
        for t in [r for r in rows if r["family"] == "repair"][:3]:
            self.assertFalse(g2.verify(t, f"{F}metta\n{t['certificate']['buggy']}\n{F}")["correct"])


if __name__ == "__main__":
    unittest.main()
