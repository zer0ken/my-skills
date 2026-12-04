#!/usr/bin/env python3
"""Pin how check-figure.py treats the figure form.

Run: python3 -I ~/.agents/skills/explain/bin/test_check_figure.py
"""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
CHECKER = SKILL_DIR / "bin" / "check-figure.py"
EXAMPLES = SKILL_DIR / "references" / "examples"


def load(name: str) -> dict:
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


def run(doc: dict, *extra: str) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "figure.json"
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-I", str(CHECKER), str(path), *extra], capture_output=True, text=True, check=False
        )


def row_ids(output: str) -> set[str]:
    statuses = {"PASS", "FAIL", "WARN", "SKIP", "MANUAL"}
    return {line.split()[1] for line in output.splitlines() if line.split()[:1] and line.split()[0] in statuses}


class FormTest(unittest.TestCase):
    def test_examples_pass(self) -> None:
        for name in ("flow", "panels"):
            with self.subTest(name=name):
                result = run(load(name))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_missing_form_is_rejected_not_defaulted_to_flow(self) -> None:
        for field in ("form", "form_reason"):
            with self.subTest(field=field):
                doc = load("flow")
                del doc[field]
                result = run(doc)
                self.assertEqual(result.returncode, 2)
                self.assertIn(f"{field} is empty", result.stderr)

    def test_panels_skip_flow_only_rows(self) -> None:
        ids = row_ids(run(load("panels")).stdout)
        self.assertTrue({"data.panels", "data.panel-bounds"} <= ids)
        self.assertFalse({"data.node-fields", "data.branch-labels", "data.loop-kinds", "content.contracts"} & ids)

    def test_flow_skips_panel_rows(self) -> None:
        ids = row_ids(run(load("flow")).stdout)
        self.assertIn("data.branch-labels", ids)
        self.assertFalse({"data.panels", "data.panel-bounds", "data.other-node-fields"} & ids)

    def test_panel_without_change_fails(self) -> None:
        doc = load("panels")
        doc["panels"][1]["changes"] = []
        result = run(doc)
        self.assertEqual(result.returncode, 1)
        self.assertIn("entity: changes[] is empty", result.stdout)

    def test_panel_change_to_unknown_target_fails(self) -> None:
        doc = load("panels")
        doc["panels"][0]["changes"][0]["target"] = "ghost"
        result = run(doc)
        self.assertEqual(result.returncode, 1)
        self.assertIn("change target 'ghost'", result.stdout)

    def test_change_after_remove_fails(self) -> None:
        doc = load("panels")
        doc["panels"][1]["changes"].append({"target": "i3", "change": "remove", "note": ""})
        doc["panels"][2]["changes"].append({"target": "i3", "change": "emphasize", "note": ""})
        result = run(doc)
        self.assertEqual(result.returncode, 1)
        self.assertIn("relate: change to 'i3', which an earlier panel removed", result.stdout)

    def test_add_after_earlier_change_fails(self) -> None:
        doc = load("panels")
        doc["panels"][0]["changes"].append({"target": "e1", "change": "emphasize", "note": ""})
        result = run(doc)
        self.assertEqual(result.returncode, 1)
        self.assertIn("entity: adds 'e1'", result.stdout)

    def test_single_panel_fails(self) -> None:
        doc = load("panels")
        doc["panels"] = doc["panels"][:1]
        self.assertEqual(run(doc).returncode, 1)

    def test_element_outside_panel_fails(self) -> None:
        doc = load("panels")
        doc["elements"][0]["x"] = 390
        result = run(doc)
        self.assertEqual(result.returncode, 1)
        self.assertIn("element i1:", result.stdout)

    def test_other_form_uses_free_node_kinds(self) -> None:
        doc = load("flow")
        doc["form"] = "structure"
        doc["form_reason"] = "The question asks which components exist and which owns which."
        for node in doc["nodes"]:
            node["kind"] = "component"
        for edge in doc["edges"]:
            edge["kind"] = "owns"
        doc["loops"] = []
        result = run(doc)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("checked as other", result.stdout)

    def overlay(self) -> dict:
        doc = load("flow")
        doc["form"] = "overlay"
        doc["form_reason"] = "The stages read and score the same data, so one picture carries them."
        doc["loops"] = []
        doc["edges"][1]["id"] = "e-items-gate"
        doc["steps"] = [{"id": "s1", "label": "① 판정", "targets": ["gate", "e-items-gate"]}]
        return doc

    def test_overlay_steps_pass(self) -> None:
        result = run(self.overlay())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS   data.steps", result.stdout)

    def test_overlay_step_unknown_target_fails(self) -> None:
        doc = self.overlay()
        doc["steps"][0]["targets"].append("ghost")
        result = run(doc)
        self.assertEqual(result.returncode, 1)
        self.assertIn("s1: target 'ghost'", result.stdout)

    def test_svg_binding_needs_data_panel(self) -> None:
        doc = load("panels")
        nodes = "".join(f'<g data-node="{item["id"]}"/>' for item in doc["elements"] + doc["links"])
        panels = "".join(f'<g data-panel="{panel["id"]}"/>' for panel in doc["panels"][:-1])
        with tempfile.TemporaryDirectory() as tmp:
            svg = Path(tmp) / "figure.svg"
            svg.write_text(f"<svg>{nodes}{panels}</svg>", encoding="utf-8")
            result = run(copy.deepcopy(doc), "--svg", str(svg))
        self.assertEqual(result.returncode, 1)
        self.assertIn("panel hypq: not bound", result.stdout)


if __name__ == "__main__":
    unittest.main()
