import json
import tempfile
import unittest
from pathlib import Path

from genesis_lab import insights, reports
from genesis_lab.settings import write


class InsightsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.state = Path(tmp.name)
        self.folder = self.state / "rounds/0001"
        self.start = "2026-01-01T00:00:00+00:00"
        self.end = "2026-01-01T08:01:00+08:00"
        write(
            self.folder / "plan.json",
            {
                "at": self.start,
                "backend": "local",
                "memory": "private",
                "handoff": "private",
            },
        )

    def step(self, key, decision="record", at=None, **extra):
        role, phase = insights.STEPS[key]
        row = dict(
            key=key,
            name=role,
            role=role,
            phase=phase,
            at=at or self.end,
            report={
                "summary": "finding",
                "evidence": [],
                "limits": [],
                "sources": [],
                "alerts": [],
                "helpers": [],
                "next": "",
                "decision": decision,
            },
            **extra,
        )
        write(self.folder / "receipts" / (key + ".json"), row)
        work = self.folder / "work" / key
        write(work / ".started", self.start)
        return work

    def full(self):
        for key in insights.STEPS:
            self.step(key, "approve" if key in ("04-gate", "07-review") else "record")
        write(self.folder / "result.json", {"state": "complete", "finished": self.end})

    def one(self):
        return insights.build(self.state)["rounds"][0]

    def test_all_rounds_and_empty_project(self):
        self.assertFalse(insights.build(self.state / "empty")["rounds"])
        for i in range(2, 16):
            write(
                self.folder.parent / str(i) / "plan.json",
                {"at": self.start, "backend": "local"},
            )
        rows = insights.build(self.state)["rounds"]
        self.assertEqual([r["number"] for r in rows], list(range(15, 0, -1)))
        self.assertTrue(all(r["partial"] and not r["issues"] for r in rows))

    def test_parallel_time_order_usage_and_projection(self):
        self.full()
        work = self.step("03-phdb", at="2026-01-01T00:00:05Z", personal_note="private")
        write(work / "input.json", {"prompt": "private"})
        write(
            work / "usage.json",
            {
                "input_tokens": 100,
                "cached_input_tokens": 75,
                "output_tokens": 5,
                "other": "private",
            },
        )
        write(self.state / "personal/phdb/journal.json", {"idea": "private"})
        r = self.one()
        self.assertNotIn("private", json.dumps(r))
        self.assertFalse(r["issues"])
        self.assertIsNone(r["verified"])
        self.assertEqual(r["seconds"], 60)
        self.assertFalse(r["partial"])
        first = r["steps"][0]
        self.assertEqual(first["key"], "03-phdb")
        self.assertEqual(first["seconds"], 5)
        self.assertEqual(first["usage"], {"input": 100, "cached": 75, "output": 5})
        self.assertIsNone(r["steps"][1]["usage"])

    def test_short_gate_and_partial(self):
        for key in insights.BEFORE_GATE:
            self.step(key, "stop" if key == "04-gate" else "record")
        self.assertEqual(self.one()["state"], "incomplete")
        write(self.folder / "result.json", {"state": "stop", "finished": self.end})
        self.assertFalse(self.one()["issues"])
        self.step("10-draft")
        self.assertIn("导师未批准", str(self.one()["issues"]))

    def test_bad_data_does_not_poison_neighbors(self):
        self.full()
        work = self.step("03-phd", at="bad date")
        write(
            work / "usage.json",
            {"input_tokens": 1, "cached_input_tokens": 2, "output_tokens": 0},
        )
        write(self.folder / "receipts/08b-phdb.json", "{")
        write(self.folder / "receipts/copy.json", {"key": "../private"})
        r = self.one()
        self.assertEqual(len(r["steps"]), 14)
        self.assertTrue(all(s["usage"] is None for s in r["steps"]))
        for reason in ["Token", "时间无效", "缺少有效回执", "08b-phdb", "copy"]:
            self.assertIn(reason, str(r["issues"]))

    def test_submission_recheck(self):
        self.full()
        files = {"sample.csv": 'a,b\n1,"two, three"\n', "sample.json": '{"n":1}'}
        public = self.folder / "work/06-phd/public"
        for name, text in files.items():
            write(public / name, text)
        self.step(
            "07-review",
            "approve",
            submission_hashes=reports.submission_hashes([files, {}]),
        )
        r = self.one()
        self.assertEqual(r["files"], 2)
        self.assertTrue(r["verified"])
        self.assertFalse(r["issues"])
        write(public / "sample.csv", "a,b\n1\n")
        write(public / "sample.json", '{"n":NaN}')
        r = self.one()
        self.assertFalse(r["verified"])
        self.assertEqual(len(r["issues"]), 3)
        self.assertNotIn("NaN", json.dumps(r))

    def test_skip_linked_receipts(self):
        external = self.state / "elsewhere"
        external.mkdir()
        try:
            (self.folder / "receipts").symlink_to(external, target_is_directory=True)
        except OSError:
            self.skipTest("Creating a symlink is not available")
        result = insights.build(self.state)
        self.assertFalse(result["rounds"])
        self.assertTrue(result["warnings"])
