#!/usr/bin/env python3
"""Self-test for tools/remove_off_track.py.

Builds a small tree, removes a card with the tool, commits it with the trailers the
tool printed, and asks the deletion gate for its verdict, so the two cannot drift.

Run: python3 tools/test_remove_off_track.py
"""

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "remove_off_track.py")
CHECKER = os.path.join(HERE, "check_no_event_deletions.py")
MONDAY = "2027-01-11"
WEEK = f"chicago/{MONDAY}"


def card(eid, track, date="2027-01-12"):
    return {"id": f"id-{eid}", "eid": eid, "track": track, "date": date, "name": eid}


TREE = {
    f"data/{WEEK}.json": {
        "week_start": MONDAY,
        "tracks": {
            "music": [card("a-show", "music")],
            "sports": [card("bulls-vs-nets", "sports"), card("a-5k", "sports")],
            "other": [],
        },
    },
    "data/chicago/index.json": {
        "weeks": [{"week_start": MONDAY, "counts": {"music": 1, "sports": 2, "other": 0}}]
    },
    "data/stats.json": {
        "total": {"n": 3},
        "cities": [
            {
                "city": "chicago",
                "n": 3,
                "summary": {"n": 3},
                "weeks": [
                    {
                        "week_start": MONDAY,
                        "n": 3,
                        "summary": {"n": 3},
                        "days": [
                            {"date": "2027-01-12", "n": 3},
                            {"date": "2027-01-13", "n": 0},
                        ],
                    }
                ],
            }
        ],
    },
}


class RemoveOffTrackTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = tmp.name
        for path, payload in copy.deepcopy(TREE).items():
            self.write(path, json.dumps(payload, indent=2))
        for eid in ("bulls-vs-nets", "a-5k", "a-show"):
            self.write(f"{WEEK}/{eid}/index.html", "page")
        self.git("init", "-q", "-b", "main")
        self.commit("publish")

    def write(self, path, text):
        full = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)

    def read(self, path):
        with open(os.path.join(self.root, path), encoding="utf-8") as fh:
            return json.load(fh)

    def git(self, *args):
        return subprocess.run(
            ["git", "-C", self.root, *args], check=True, capture_output=True, text=True
        ).stdout

    def commit(self, message):
        self.git("add", "-A")
        self.git("-c", "user.name=test", "-c", "user.email=test@example.invalid",
                 "commit", "-q", "-m", message)

    def run_tool(self, *cards):
        return subprocess.run(
            [sys.executable, TOOL, "--root", self.root, *cards],
            capture_output=True, text=True,
        )

    def test_removes_the_card_and_passes_the_gate(self):
        result = self.run_tool(f"{WEEK}/bulls-vs-nets")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Off-track: id-bulls-vs-nets (spectator-game)\n")
        tracks = self.read(f"data/{WEEK}.json")["tracks"]
        self.assertEqual([c["eid"] for c in tracks["sports"]], ["a-5k"])
        self.assertEqual([c["eid"] for c in tracks["music"]], ["a-show"])
        index = self.read("data/chicago/index.json")
        self.assertEqual(index["weeks"][0]["counts"], {"music": 1, "sports": 1, "other": 0})
        stats = self.read("data/stats.json")
        city = stats["cities"][0]
        week = city["weeks"][0]
        self.assertEqual(
            [stats["total"]["n"], city["n"], city["summary"]["n"], week["n"],
             week["summary"]["n"]] + [d["n"] for d in week["days"]],
            [2, 2, 2, 2, 2, 2, 0],
        )
        self.assertFalse(os.path.exists(os.path.join(self.root, WEEK, "bulls-vs-nets")))
        self.assertTrue(os.path.exists(os.path.join(self.root, WEEK, "a-5k", "index.html")))

        self.commit("drop a game\n\n" + result.stdout)
        gate = subprocess.run(
            [sys.executable, CHECKER, "--base", "HEAD~1", "--no-merge-base"],
            cwd=self.root, capture_output=True, text=True,
        )
        self.assertEqual(gate.returncode, 0, gate.stdout + gate.stderr)
        self.assertIn("1 declared off-track removal(s) honoured", gate.stdout)

    def test_a_second_run_changes_nothing(self):
        self.run_tool(f"{WEEK}/bulls-vs-nets")
        self.commit("drop a game")
        result = self.run_tool(f"{WEEK}/bulls-vs-nets")
        self.assertEqual((result.returncode, result.stdout), (0, ""))
        self.assertIn("already gone", result.stderr)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_refusals_write_nothing(self):
        for bad in (f"{WEEK}/a-show", "chicago/2027-01-18/a-5k", "../x/a-5k"):
            with self.subTest(bad):
                result = self.run_tool(f"{WEEK}/bulls-vs-nets", bad)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("nothing written", result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertEqual(self.git("status", "--porcelain"), "")


if __name__ == "__main__":
    unittest.main()
