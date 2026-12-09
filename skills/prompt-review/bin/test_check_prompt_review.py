"""Pin the prompt-review record check: a complete review of a decomposed judge prompt passes, and each gap fails
with the rule it breaks."""

import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("check_prompt_review",
                                              Path(__file__).with_name("check-prompt-review.py"))
assert SPEC and SPEC.loader
review = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review)

PROMPT = """\
Check one answer with yes/no questions. Do not change the answer.

For each question write reason first, then passed.
- answered: Does a sentence answer each thing the question asks?
- supported: Is every stated fact in the cited excerpt?
"""

TICK = "https://arxiv.org/html/2410.03608v1"
GOAL_CASE = "An answer whose every fact is in its excerpt must pass; this condition says yes on it."


def record_for(text, **changes):
    record = {
        "prompt": "gate.md",
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "kind": "judge",
        "goal": "Reject answers with unsupported facts and pass answers whose facts are all cited.",
        "methods": [{"id": "M1", "name": "TICK", "url": TICK, "quote": "a series of YES/NO questions"}],
        "lines": [{"line": 1, "role": "task"}, {"line": 3, "role": "output"},
                  {"line": 4, "role": "condition"}, {"line": 5, "role": "condition"}],
        "conditions": [
            {"id": "c1", "line": 4, "text": "Does a sentence answer each thing the question asks?",
             "field": "answered", "atomic": True, "agrees_with_goal": True, "goal_case": GOAL_CASE, "method": "M1"},
            {"id": "c2", "line": 5, "text": "Is every stated fact in the cited excerpt?", "field": "supported",
             "atomic": True, "agrees_with_goal": True, "goal_case": GOAL_CASE, "method": "M1"},
        ],
        "reason_before_verdict": True,
    }
    record.update(changes)
    return record


class CheckPromptReviewTest(unittest.TestCase):
    def run_check(self, record, text=PROMPT, files=None, evidence=None):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "gate.md").write_text(text, encoding="utf-8")
            for name, body in (files or {}).items():
                Path(root, name).write_text(body, encoding="utf-8")
            path = Path(root, "record.json")
            path.write_text(json.dumps(record), encoding="utf-8")
            argv = ["check-prompt-review.py", str(path), "--root", root]
            if evidence is not None:
                Path(root, "evidence.json").write_text(evidence, encoding="utf-8")
                argv += ["--evidence", str(Path(root, "evidence.json"))]
            out, err = io.StringIO(), io.StringIO()
            saved, sys.argv = sys.argv, argv
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    code = review.main()
            finally:
                sys.argv = saved
            return code, out.getvalue(), err.getvalue()

    def assert_fails(self, record, fragment, **kwargs):
        code, _, err = self.run_check(record, **kwargs)
        self.assertEqual(code, 1, err)
        self.assertIn(fragment, err)

    def test_complete_review_passes(self):
        code, out, err = self.run_check(record_for(PROMPT))
        self.assertEqual(code, 0, err)
        self.assertTrue(out.startswith("prompt-review: OK gate.md "))

    def test_prompt_changed_after_review_fails(self):
        self.assert_fails(record_for(PROMPT), "changed after the review", text=PROMPT + "- extra: Is it short?\n")

    def test_bundled_conditions_sharing_a_field_fail(self):
        record = record_for(PROMPT)
        record["conditions"][1]["field"] = "answered"
        self.assert_fails(record, "one condition per output field")

    def test_condition_marked_not_atomic_fails(self):
        record = record_for(PROMPT)
        record["conditions"][0]["atomic"] = False
        self.assert_fails(record, "not atomic")

    def test_condition_against_the_goal_fails(self):
        record = record_for(PROMPT)
        record["conditions"][1]["agrees_with_goal"] = False
        self.assert_fails(record, "disagrees with the goal")

    def test_missing_goal_case_fails(self):
        record = record_for(PROMPT)
        record["conditions"][0]["goal_case"] = ""
        self.assert_fails(record, "no goal case")

    def test_unreviewed_line_fails(self):
        record = record_for(PROMPT)
        record["lines"] = record["lines"][:-1]
        self.assert_fails(record, "line 5 has no role")

    def test_condition_line_without_quoted_condition_fails(self):
        record = record_for(PROMPT)
        record["conditions"] = record["conditions"][:1]
        self.assert_fails(record, "line 5 has role `condition` but no condition quotes it")

    def test_paraphrased_condition_fails(self):
        record = record_for(PROMPT)
        record["conditions"][1]["text"] = "Are the facts supported?"
        self.assert_fails(record, "not a verbatim quote")

    def test_reading_note_on_a_question_line_passes(self):
        text = PROMPT.replace("question asks?", "question asks? A refusal counts as an answer.")
        record = record_for(text)
        record["conditions"].append({"id": "n1", "line": 4, "text": "A refusal counts as an answer.", "field": None,
                                     "note": True, "atomic": True, "agrees_with_goal": True, "goal_case": GOAL_CASE,
                                     "method": "M1"})
        code, _, err = self.run_check(record, text=text)
        self.assertEqual(code, 0, err)

    def test_condition_line_with_only_a_note_fails(self):
        record = record_for(PROMPT)
        record["conditions"][1].update(field=None, note=True)
        self.assert_fails(record, "line 5 has role `condition` but no condition on it decides an output field")

    def test_judge_without_reason_first_fails(self):
        self.assert_fails(record_for(PROMPT, reason_before_verdict=False), "reason before each verdict")

    def test_method_without_source_fails(self):
        self.assert_fails(record_for(PROMPT, methods=[{"id": "M1", "name": "TICK"}]), "source URL")

    def test_method_outside_the_research_fails(self):
        self.assert_fails(record_for(PROMPT), "not in the evidence file", evidence='{"url": "https://other"}')

    def test_method_inside_the_research_passes(self):
        code, _, err = self.run_check(record_for(PROMPT), evidence=json.dumps([{"url": TICK}]))
        self.assertEqual(code, 0, err)

    def test_python_symbol_prompt_is_read(self):
        source = f"_GATE = {PROMPT!r}\nOTHER = 1\n"
        code, _, err = self.run_check(record_for(PROMPT, prompt="llm.py::_GATE"), files={"llm.py": source})
        self.assertEqual(code, 0, err)

    def test_other_kind_needs_no_fields(self):
        record = record_for(PROMPT, kind="other", reason_before_verdict=False)
        for condition in record["conditions"]:
            condition["field"] = None
        code, _, err = self.run_check(copy.deepcopy(record))
        self.assertEqual(code, 0, err)


if __name__ == "__main__":
    unittest.main()
