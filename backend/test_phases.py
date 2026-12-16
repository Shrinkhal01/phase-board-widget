"""
Tests for phases.py.  Run:  python3 -m unittest -v test_phases.py
Each test builds tiny fake projects in a temp folder (real git repos).
"""

import os
import subprocess
import tempfile
import textwrap
import unittest

import phases as pb

TEMPLATE_EMPTY = textwrap.dedent("""\
    # Phase 2: Train the baseline

    Prediction (written at start):
    What it does: <1-2 lines>

    ## Decisions
    | Used | Why | Rejected alternative | Number that justified it |
    |---|---|---|---|

    ## Worked example (real numbers from my own data)

    ## Prediction vs result
    <!-- fill at the end -->
    """)

TEMPLATE_DONE = TEMPLATE_EMPTY.replace("<!-- fill at the end -->", "Predicted 0.90, got 0.93.")

HANDOFF = textwrap.dedent("""\
    # HANDOFF

    ## Resume here: darkroom (Dec 15, branch `darkroom-build`)

    **Goal:** build it phase by phase.
    **NOT done in D2:** old note.
    **D3 done:** something.
    **NOT done (owner):** test on a real phone.

    ## Resume here: older work
    **Next:** ancient.
    """)

PROGRESS = textwrap.dedent("""\
    # Progress
    ## Phase 0: Setup
    - **Status**: Complete
    ## Phase 1: Video pipeline
    - **Status**: Complete
    ## Phase 2: Detection
    - **Status**: In progress
    """)


def make_repo(root, name, files):
    path = os.path.join(root, name)
    os.makedirs(path)
    for rel, text in files.items():
        full = os.path.join(path, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(text)
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=path, check=True)
    subprocess.run(["git", "add", "."], cwd=path, check=True, env=env)
    subprocess.run(["git", "commit", "-qm", "x", "--allow-empty"], cwd=path, check=True, env=env)
    return path


class BoardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = cls.tmp.name
        make_repo(root, "doing-repo", {"docs/PHASE_1.md": TEMPLATE_DONE, "docs/PHASE_2.md": TEMPLATE_EMPTY,
                                       "docs/PHASE_TEMPLATE.md": TEMPLATE_EMPTY})
        make_repo(root, "done-repo", {"docs/PHASE_2.md": TEMPLATE_DONE})
        make_repo(root, "decisions-repo", {"docs/PHASE_2.md": TEMPLATE_EMPTY,
                                           "docs/PHASE_2_decisions.md": "| a | b |"})
        make_repo(root, "handoff-repo", {"HANDOFF.md": HANDOFF})
        make_repo(root, "progress-repo", {"docs/PROGRESS.md": PROGRESS})
        make_repo(root, "readme-phase-repo", {"vision/README-phase3.md": "# notes"})
        make_repo(root, "plain-repo", {"README.md": "# nothing"})
        os.makedirs(os.path.join(root, "Projects"))
        make_repo(os.path.join(root, "Projects"), "ForgeLens", {"README.md": "# no phases yet"})
        cls.board = pb.build_board(root)
        cls.by_name = {p["name"]: p for p in cls.board["projects"]}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_highest_phase_and_first_empty_section(self):
        p = self.by_name["doing-repo"]
        self.assertEqual((p["phase"], p["status"], p["title"]), (2, "doing", "Train the baseline"))
        self.assertEqual(p["next"], "Phase 2: fill “Decisions”")

    def test_filled_result_means_done(self):
        p = self.by_name["done-repo"]
        self.assertEqual((p["status"], p["next"]), ("done", "Start Phase 3"))

    def test_separate_decisions_file_counts(self):
        p = self.by_name["decisions-repo"]
        self.assertEqual(p["next"], "Phase 2: fill “Worked example”")

    def test_handoff_newest_not_done_line(self):
        p = self.by_name["handoff-repo"]
        self.assertEqual(p["resume"], "darkroom (Dec 15, branch darkroom-build)")
        self.assertEqual(p["next"], "NOT done (owner): test on a real phone.")
        self.assertEqual(p["status"], "doing")

    def test_progress_file(self):
        p = self.by_name["progress-repo"]
        self.assertEqual((p["phase"], p["title"], p["status"]), (2, "Detection", "doing"))

    def test_readme_phase_name(self):
        self.assertEqual(self.by_name["readme-phase-repo"]["phase"], 3)

    def test_plain_repo_hidden_focus_repo_shown_first(self):
        self.assertNotIn("plain-repo", self.by_name)
        first = self.board["projects"][0]
        self.assertEqual(first["name"], "ForgeLens")
        self.assertEqual(first["focus"], "flagship")
        self.assertIn("add docs/PHASE_0.md", first["next"])
        self.assertEqual(first["rel"], os.path.join("Projects", "ForgeLens"))

    def test_template_file_is_not_a_phase(self):
        self.assertNotEqual(self.by_name["doing-repo"]["source"].lower().split(os.sep)[-1], "phase_template.md")


class SmallTests(unittest.TestCase):
    def test_is_empty(self):
        self.assertTrue(pb.is_empty("\n<!-- hint -->\n| a | b |\n|---|---|\n"))
        self.assertFalse(pb.is_empty("| a | b |\n|---|---|\n| x | y |"))
        self.assertFalse(pb.is_empty("I wrote this."))

    def test_clean(self):
        self.assertEqual(pb.clean("**Goal:** see [plan](x.md) `now`"), "Goal: see plan now")


if __name__ == "__main__":
    unittest.main()
