#!/usr/bin/env python3
"""Check an explain figure data file against the criteria rows.

The criteria are data (references/criteria.json), not code. A row names either
an automatic check implemented in CHECKS or a manual check the session must
evidence in its report, and optionally the forms it applies to. Passing
--criteria merges another rows file, so a repository can add what it wants
verified without editing this skill.

The figure's `form` decides which rows apply: `flow` and `panels` have their own
schemas, and any other form name falls in the `other` class, which gets only the
checks every form shares. A row that names no forms applies to every form.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

try:
    from PIL import Image
except ImportError:
    Image = None

SKILL_DIR = Path(__file__).resolve().parent.parent
BUNDLED_CRITERIA = SKILL_DIR / "references" / "criteria.json"

NODE_KINDS = {"process", "decision", "io", "verify", "drop", "term"}
EDGE_KINDS = {"flow", "return", "rework", "join"}
LOOP_KINDS = {"judgment", "rework", "coordination"}
CHANGE_KINDS = {"add", "remove", "merge", "emphasize", "dim", "score"}
SCHEMA_FORMS = {"flow", "panels"}
FORM_CLASSES = SCHEMA_FORMS | {"other"}
FRAME_KINDS = {"title", "note", "annotation"}
ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
NUMBER = (int, float)


class InputError(Exception):
    """The figure file or a criteria file cannot be used."""


@dataclass
class Context:
    doc: dict[str, Any]
    png: Path | None
    svg: Path | None
    min_width: int


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise InputError(f"{path}: does not exist") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"{path}: invalid JSON at line {exc.lineno}: {exc.msg}") from exc


def nodes_by_id(doc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {node.get("id"): node for node in doc.get("nodes", []) if isinstance(node, dict)}


def is_number(value: Any) -> bool:
    return isinstance(value, NUMBER) and not isinstance(value, bool)


def form_class(doc: dict[str, Any]) -> str:
    form = doc.get("form")
    return form if form in SCHEMA_FORMS else "other"


def drawn_items(doc: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Every object the figure binds by id: nodes, panel elements, links, and panels."""
    items: list[tuple[str, dict[str, Any]]] = []
    for field in ("nodes", "elements", "links", "panels"):
        for item in doc.get(field, []):
            if isinstance(item, dict):
                items.append((field, item))
    return items


def has_box(item: dict[str, Any]) -> bool:
    return all(is_number(item.get(k)) for k in ("x", "y", "w", "h")) and item["w"] > 0 and item["h"] > 0


def check_unique_ids(ctx: Context) -> list[str]:
    problems: list[str] = []
    seen: set[Any] = set()
    for field, item in drawn_items(ctx.doc):
        item_id = item.get("id")
        if item_id in seen:
            problems.append(f"duplicate id {item_id!r} in {field}")
        seen.add(item_id)
    edges: set[tuple[str, str, str]] = set()
    for edge in ctx.doc.get("edges", []):
        key = (edge.get("from"), edge.get("to"), edge.get("kind"))
        if key in edges:
            problems.append(f"duplicate edge {key[0]} -> {key[1]} ({key[2]})")
        edges.add(key)
    return problems


def check_node_fields(ctx: Context) -> list[str]:
    problems: list[str] = []
    for index, node in enumerate(ctx.doc.get("nodes", [])):
        if not isinstance(node, dict):
            problems.append(f"nodes[{index}] is not an object")
            continue
        node_id = node.get("id", f"nodes[{index}]")
        if not isinstance(node.get("id"), str) or not ID_RE.match(node.get("id", "")):
            problems.append(f"{node_id}: id must match [A-Za-z0-9_-]+")
        if node.get("kind") not in NODE_KINDS:
            problems.append(f"{node_id}: kind {node.get('kind')!r} not in {sorted(NODE_KINDS)}")
        for field in ("label", "contract"):
            if not isinstance(node.get(field), str) or not node.get(field, "").strip():
                problems.append(f"{node_id}: {field} is empty")
        for field in ("x", "y", "w", "h"):
            if not is_number(node.get(field)):
                problems.append(f"{node_id}: {field} must be a number")
        for field in ("w", "h"):
            value = node.get(field)
            if is_number(value) and value <= 0:
                problems.append(f"{node_id}: {field} must be positive")
    return problems


def check_other_node_fields(ctx: Context) -> list[str]:
    nodes = ctx.doc.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        return [f"form {ctx.doc.get('form')!r} draws from nodes[]; it is empty"]
    problems: list[str] = []
    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            problems.append(f"nodes[{index}] is not an object")
            continue
        node_id = node.get("id", f"nodes[{index}]")
        if not isinstance(node.get("id"), str) or not ID_RE.match(node.get("id", "")):
            problems.append(f"{node_id}: id must match [A-Za-z0-9_-]+")
        if not isinstance(node.get("label"), str) or not node.get("label", "").strip():
            problems.append(f"{node_id}: label is empty")
        if not has_box(node):
            problems.append(f"{node_id}: x, y, w, h must be numbers with positive w and h")
    return problems


def check_steps(ctx: Context) -> list[str]:
    steps = ctx.doc.get("steps", [])
    if not isinstance(steps, list):
        return ["steps must be a list"]
    known = set(nodes_by_id(ctx.doc)) | {e.get("id") for e in ctx.doc.get("edges", []) if isinstance(e, dict) and e.get("id")}
    problems: list[str] = []
    seen: set[Any] = set()
    for index, step in enumerate(steps):
        if not isinstance(step, dict):
            problems.append(f"steps[{index}] is not an object")
            continue
        step_id = step.get("id", f"steps[{index}]")
        if not isinstance(step.get("id"), str) or not ID_RE.match(step.get("id", "")) or step_id in seen:
            problems.append(f"{step_id}: id must be unique and match [A-Za-z0-9_-]+")
        seen.add(step_id)
        if not isinstance(step.get("label"), str) or not step.get("label", "").strip():
            problems.append(f"{step_id}: label (the stage) is empty")
        targets = step.get("targets")
        if not isinstance(targets, list) or not targets:
            problems.append(f"{step_id}: targets is empty; a step highlights the elements it touches")
            continue
        for target in targets:
            if target not in known:
                problems.append(f"{step_id}: target {target!r} is no node or edge id")
    return problems


def check_edge_endpoints(ctx: Context) -> list[str]:
    problems: list[str] = []
    known = nodes_by_id(ctx.doc)
    for edge in ctx.doc.get("edges", []):
        for side in ("from", "to"):
            if edge.get(side) not in known:
                problems.append(f"edge {edge.get('from')} -> {edge.get('to')}: unknown {side} {edge.get(side)!r}")
    for loop in ctx.doc.get("loops", []):
        for node_id in loop.get("path", []):
            if node_id not in known:
                problems.append(f"loop {loop.get('label', loop.get('kind'))}: unknown node {node_id!r}")
    return problems


def check_edge_kinds(ctx: Context) -> list[str]:
    problems: list[str] = []
    returns = 0
    for edge in ctx.doc.get("edges", []):
        kind = edge.get("kind")
        if kind not in EDGE_KINDS:
            problems.append(f"edge {edge.get('from')} -> {edge.get('to')}: kind {kind!r} not in {sorted(EDGE_KINDS)}")
        elif kind == "return":
            returns += 1
    if returns > 1:
        problems.append(f"{returns} return edges; keep one unavoidable return path")
    return problems


def check_bounds(ctx: Context) -> list[str]:
    problems: list[str] = []
    canvas = ctx.doc.get("canvas", {})
    width, height = canvas.get("width"), canvas.get("height")
    if not is_number(width) or not is_number(height) or width <= 0 or height <= 0:
        return ["canvas.width and canvas.height must be positive numbers"]
    for node in ctx.doc.get("nodes", []):
        values = [node.get(k) for k in ("x", "y", "w", "h")]
        if not all(is_number(v) for v in values):
            continue
        x, y, w, h = values
        if x < 0 or y < 0 or x + w > width or y + h > height:
            problems.append(f"{node.get('id')}: box ({x},{y},{w},{h}) leaves canvas {width}x{height}")
    return problems


def check_branch_labels(ctx: Context) -> list[str]:
    problems: list[str] = []
    for node in ctx.doc.get("nodes", []):
        if node.get("kind") != "decision":
            continue
        for edge in ctx.doc.get("edges", []):
            if edge.get("from") == node.get("id") and not str(edge.get("label", "")).strip():
                problems.append(f"{node.get('id')}: outgoing edge to {edge.get('to')} has no label")
    return problems


def check_flat_frame(ctx: Context) -> list[str]:
    problems: list[str] = []
    if "title" in ctx.doc:
        problems.append("figure data carries a title; put it in the prose")
    for field, item in drawn_items(ctx.doc):
        if item.get("kind") in FRAME_KINDS:
            problems.append(f"{item.get('id')}: {item.get('kind')} {field} belong outside the figure")
    return problems


def check_loop_kinds(ctx: Context) -> list[str]:
    problems: list[str] = []
    for loop in ctx.doc.get("loops", []):
        kind = loop.get("kind")
        if kind not in LOOP_KINDS:
            problems.append(f"loop {loop.get('label', '')}: kind {kind!r} not in {sorted(LOOP_KINDS)}")
        if len(loop.get("path", [])) < 2:
            problems.append(f"loop {loop.get('label', kind)}: path needs at least two nodes")
    return problems


def check_panels(ctx: Context) -> list[str]:
    problems: list[str] = []
    elements = ctx.doc.get("elements")
    panels = ctx.doc.get("panels")
    if not isinstance(elements, list) or not elements:
        problems.append("elements[] is empty; draw one example data set shared by every panel")
        elements = []
    if not isinstance(panels, list) or len(panels) < 2:
        problems.append("panels[] needs at least two panels; one stage is not a sequence of states")
        panels = panels if isinstance(panels, list) else []
    known = set()
    for index, element in enumerate(elements):
        element_id = element.get("id", f"elements[{index}]") if isinstance(element, dict) else f"elements[{index}]"
        if not isinstance(element, dict) or not isinstance(element.get("id"), str) or not ID_RE.match(element["id"]):
            problems.append(f"{element_id}: id must match [A-Za-z0-9_-]+")
            continue
        known.add(element["id"])
        for field in ("kind", "label"):
            if not isinstance(element.get(field), str) or not element.get(field, "").strip():
                problems.append(f"{element_id}: {field} is empty")
        if not has_box(element):
            problems.append(f"{element_id}: x, y, w, h must be numbers with positive w and h")
    for index, link in enumerate(ctx.doc.get("links", [])):
        link_id = link.get("id", f"links[{index}]") if isinstance(link, dict) else f"links[{index}]"
        if not isinstance(link, dict) or not isinstance(link.get("id"), str) or not ID_RE.match(link["id"]):
            problems.append(f"{link_id}: id must match [A-Za-z0-9_-]+")
            continue
        for side in ("from", "to"):
            if link.get(side) not in known:
                problems.append(f"link {link_id}: unknown {side} element {link.get(side)!r}")
        known.add(link["id"])
    touched: set[Any] = set()
    removed: set[Any] = set()
    for index, panel in enumerate(panels):
        if not isinstance(panel, dict):
            problems.append(f"panels[{index}] is not an object")
            continue
        panel_id = panel.get("id", f"panels[{index}]")
        if not isinstance(panel.get("id"), str) or not ID_RE.match(panel.get("id", "")):
            problems.append(f"{panel_id}: id must match [A-Za-z0-9_-]+")
        if not isinstance(panel.get("label"), str) or not panel.get("label", "").strip():
            problems.append(f"{panel_id}: label (the stage) is empty")
        if not has_box(panel):
            problems.append(f"{panel_id}: x, y, w, h must be numbers with positive w and h")
        changes = panel.get("changes")
        if not isinstance(changes, list) or not changes:
            problems.append(f"{panel_id}: changes[] is empty; a panel that changes nothing is not a stage of this figure")
            continue
        for change in changes:
            if not isinstance(change, dict):
                problems.append(f"{panel_id}: a change is not an object")
                continue
            target = change.get("target")
            if target in removed:
                problems.append(f"{panel_id}: change to {target!r}, which an earlier panel removed")
            if change.get("change") == "add" and target in touched:
                problems.append(f"{panel_id}: adds {target!r}, which an earlier panel already showed changing")
            if target not in known:
                problems.append(f"{panel_id}: change target {change.get('target')!r} is no element or link id")
            if change.get("change") not in CHANGE_KINDS:
                problems.append(f"{panel_id}: change {change.get('change')!r} not in {sorted(CHANGE_KINDS)}")
        for change in changes:
            if isinstance(change, dict):
                touched.add(change.get("target"))
                if change.get("change") == "remove":
                    removed.add(change.get("target"))
    return problems


def check_panel_bounds(ctx: Context) -> list[str]:
    problems: list[str] = []
    canvas = ctx.doc.get("canvas", {})
    width, height = canvas.get("width"), canvas.get("height")
    if not is_number(width) or not is_number(height) or width <= 0 or height <= 0:
        return ["canvas.width and canvas.height must be positive numbers"]
    panels = [p for p in ctx.doc.get("panels", []) if isinstance(p, dict) and has_box(p)]
    for panel in panels:
        x, y, w, h = (panel[k] for k in ("x", "y", "w", "h"))
        if x < 0 or y < 0 or x + w > width or y + h > height:
            problems.append(f"panel {panel.get('id')}: box ({x},{y},{w},{h}) leaves canvas {width}x{height}")
    for element in ctx.doc.get("elements", []):
        if not isinstance(element, dict) or not has_box(element):
            continue
        x, y, w, h = (element[k] for k in ("x", "y", "w", "h"))
        for panel in panels:
            if x < 0 or y < 0 or x + w > panel["w"] or y + h > panel["h"]:
                problems.append(
                    f"element {element.get('id')}: box ({x},{y},{w},{h}) in panel coordinates leaves panel "
                    f"{panel.get('id')} ({panel['w']}x{panel['h']})"
                )
    return problems


def png_width(path: Path) -> int:
    if Image is not None:
        with Image.open(path) as image:
            return image.width
    result = subprocess.run(["identify", "-format", "%w", str(path)], capture_output=True, text=True)
    if result.returncode != 0:
        raise InputError(f"{path}: cannot read PNG width: {result.stderr.strip()}")
    return int(result.stdout.strip())


def check_png_width(ctx: Context) -> list[str]:
    if ctx.png is None:
        raise InputError("render.png-width needs --png")
    if not ctx.png.exists():
        return [f"{ctx.png}: does not exist"]
    width = png_width(ctx.png)
    if width < ctx.min_width:
        return [f"{ctx.png}: {width}px wide, below the {ctx.min_width}px minimum"]
    return []


def check_data_binding(ctx: Context) -> list[str]:
    if ctx.svg is None:
        raise InputError("render.data-binding needs --svg")
    try:
        text = ctx.svg.read_text(encoding="utf-8")
    except FileNotFoundError:
        return [f"{ctx.svg}: does not exist"]
    problems: list[str] = []
    for field, item in drawn_items(ctx.doc):
        item_id = item.get("id")
        if field == "panels":
            if f'data-panel="{item_id}"' not in text:
                problems.append(f"panel {item_id}: not bound in the SVG (data-panel)")
        elif f'data-node="{item_id}"' not in text and f'id="node-{item_id}"' not in text:
            problems.append(f"{item_id}: not bound in the SVG (data-node or id=node-<id>)")
    return problems


CHECKS: dict[str, Callable[[Context], list[str]]] = {
    "data.unique-ids": check_unique_ids,
    "data.node-fields": check_node_fields,
    "data.other-node-fields": check_other_node_fields,
    "data.steps": check_steps,
    "data.edge-endpoints": check_edge_endpoints,
    "data.edge-kinds": check_edge_kinds,
    "data.bounds": check_bounds,
    "data.branch-labels": check_branch_labels,
    "data.flat-frame": check_flat_frame,
    "data.loop-kinds": check_loop_kinds,
    "data.panels": check_panels,
    "data.panel-bounds": check_panel_bounds,
    "render.png-width": check_png_width,
    "render.data-binding": check_data_binding,
}

ROW_KEYS = ("id", "check", "severity", "description", "evidence")
SEVERITIES = {"block", "warn"}


def load_criteria(extra: Path | None) -> list[dict[str, Any]]:
    rows = load_json(BUNDLED_CRITERIA)
    if not isinstance(rows, list):
        raise InputError(f"{BUNDLED_CRITERIA}: expected a list of criteria rows")
    merged = {row.get("id"): row for row in rows if isinstance(row, dict)}
    order = [row.get("id") for row in rows if isinstance(row, dict)]
    if extra is not None:
        extra_rows = load_json(extra)
        if not isinstance(extra_rows, list):
            raise InputError(f"{extra}: expected a list of criteria rows")
        for row in extra_rows:
            if not isinstance(row, dict):
                raise InputError(f"{extra}: each criterion must be an object")
            row_id = row.get("id")
            if row_id not in merged:
                order.append(row_id)
            merged[row_id] = row
    duplicates = {row_id for row_id in order if order.count(row_id) > 1}
    if duplicates:
        raise InputError(f"duplicate criterion ids: {sorted(duplicates)}")
    result: list[dict[str, Any]] = []
    for row_id in order:
        row = merged[row_id]
        for key in ROW_KEYS:
            if not isinstance(row.get(key), str) or not row.get(key, "").strip():
                raise InputError(f"criterion {row_id!r}: missing {key}")
        if row["severity"] not in SEVERITIES:
            raise InputError(f"criterion {row_id!r}: severity {row['severity']!r} not in {sorted(SEVERITIES)}")
        forms = row.get("forms")
        if forms is not None and (
            not isinstance(forms, list) or not forms or any(form not in FORM_CLASSES for form in forms)
        ):
            raise InputError(f"criterion {row_id!r}: forms must be a non-empty list of {sorted(FORM_CLASSES)}")
        check = row["check"]
        if check.startswith("auto:"):
            name = check[len("auto:") :]
            if name not in CHECKS:
                raise InputError(f"criterion {row_id!r}: automatic check {name!r} is not implemented in CHECKS")
        elif not check.startswith("manual:"):
            raise InputError(f"criterion {row_id!r}: check {check!r} must start with auto: or manual:")
        result.append(row)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("figure", type=Path, help="figure data file (JSON)")
    parser.add_argument("--criteria", type=Path, help="extra criteria rows; same id replaces the bundled row")
    parser.add_argument("--png", type=Path, help="rendered PNG to measure")
    parser.add_argument("--svg", type=Path, help="drawn SVG to check for node binding")
    parser.add_argument("--min-width", type=int, default=900, help="minimum PNG width in pixels (default 900)")
    args = parser.parse_args()

    try:
        doc = load_json(args.figure)
        if not isinstance(doc, dict):
            raise InputError(f"{args.figure}: expected an object")
        if not str(doc.get("question", "")).strip():
            raise InputError(f"{args.figure}: question is empty")
        for field in ("form", "form_reason"):
            if not isinstance(doc.get(field), str) or not doc[field].strip():
                raise InputError(
                    f"{args.figure}: {field} is empty; choose the figure form from the question first "
                    "(SKILL.md procedure step 2) and say why it answers the question"
                )
        criteria = load_criteria(args.criteria)
        ctx = Context(doc=doc, png=args.png, svg=args.svg, min_width=args.min_width)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    blocked = 0
    cls = form_class(doc)
    print(f"FORM   {doc['form']} (checked as {cls})")
    for row in criteria:
        if "forms" in row and cls not in row["forms"]:
            continue
        check = row["check"]
        if check.startswith("manual:"):
            print(f"MANUAL {row['id']:<24} [{row['severity']}] {row['description']} (evidence: {row['evidence']})")
            continue
        name = check[len("auto:") :]
        try:
            problems = CHECKS[name](ctx)
        except InputError as exc:
            print(f"SKIP   {row['id']:<24} {exc}")
            continue
        if not problems:
            print(f"PASS   {row['id']}")
            continue
        label = "FAIL" if row["severity"] == "block" else "WARN"
        print(f"{label}   {row['id']:<24} {row['description']}")
        for problem in problems:
            print(f"       - {problem}")
        if row["severity"] == "block":
            blocked += 1
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
