#!/usr/bin/env python3
"""Check a prompt-review record against the prompt it reviews.

Usage: python3 -I check-prompt-review.py <record.json> [--root <dir>] [--evidence <evidence file>]

The record names the prompt (`path`, or `path::SYMBOL` for a module-level string of a Python file, relative to
`--root`, default the current directory) and the sha256 of its text, so a prompt edited after its review fails
until it is reviewed again. It gives a role to every non-blank line of the prompt, lists every condition the
prompt states as a verbatim quote of its line, and answers the review questions for each (see ../SKILL.md). On
success it prints `prompt-review: OK <prompt> <sha256 head>`.
"""

import argparse
import ast
import hashlib
import json
import os
import sys

ROLES = {"task", "input", "rule", "condition", "output", "example", "other"}
CONDITION_ROLES = {"rule", "condition"}
KINDS = {"judge", "other"}
OK = "prompt-review: OK"
MIN_TEXT = 20

WHY = (
    "A model-call prompt is reviewed condition by condition against the method its research names before it is"
    " measured, committed, or its results go to the user; measuring wording changes of a prompt nobody reviewed"
    " is what the user refused on 2026-12-09 (\"프롬프팅도 ... 안 해놓고 자꾸 뭘 질문하냐?\")."
)
DONT = (
    "Do not satisfy this check by answering `atomic: true` for a quote that holds several conditions, quoting a"
    " whole line as one condition, renaming fields so bundled conditions look separate, or writing a goal case"
    " that does not run the condition on an input; split the prompt's conditions and fix the prompt."
)


def load_prompt(spec, root):
    """Return the prompt text that `path` or `path::SYMBOL` names."""
    path, _, symbol = spec.partition("::")
    with open(os.path.join(root, path), encoding="utf-8") as handle:
        source = handle.read()
    if not symbol:
        return source
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets = [node.target]
        else:
            continue
        if any(isinstance(target, ast.Name) and target.id == symbol for target in targets):
            value = ast.literal_eval(node.value)
            if not isinstance(value, str):
                raise ValueError(f"{spec} is not a string constant")
            return value
    raise ValueError(f"{spec}: no module-level assignment of {symbol}")


def check_methods(record, evidence):
    """Return the method ids and the errors of the record's methods."""
    errors, methods = [], set()
    for method in record.get("methods", []):
        mid, url = method.get("id"), str(method.get("url", ""))
        if not url.startswith(("http://", "https://")) or not method.get("quote"):
            errors.append(f"method {mid}: give the source URL you read and the sentence quoted from it")
        elif evidence is not None and url not in evidence:
            errors.append(f"method {mid}: {url} is not in the evidence file; cite a method the research found,"
                          " or add the source to the research first")
        methods.add(mid)
    if not methods:
        errors.append("no method; name the known method the prompt follows (for a judge, checklist decomposition"
                      " such as TICK or CheckEval) with its source")
    return methods, errors


def check_lines(record, lines):
    """Return the role of each reviewed line and the errors of the line list."""
    errors, roles = [], {}
    numbered = {i + 1 for i, line in enumerate(lines) if line.strip()}
    for entry in record.get("lines", []):
        number, role = entry.get("line"), entry.get("role")
        if number not in numbered:
            errors.append(f"line {number} is not a non-blank line of the prompt")
        elif number in roles:
            errors.append(f"line {number} has two roles")
        if role not in ROLES:
            errors.append(f"line {number}: role `{role}` is not one of {sorted(ROLES)}")
        roles[number] = role
    for number in sorted(numbered - set(roles)):
        errors.append(f"line {number} has no role; review every line: {lines[number - 1][:60]!r}")
    return roles, errors


def check_condition(condition, lines, roles, methods):
    """Return the errors of one condition apart from its output field."""
    number, quote = condition.get("line"), str(condition.get("text", ""))
    where = f"condition {condition.get('id')} (line {number})"
    errors = []
    if not isinstance(number, int) or not 0 < number <= len(lines) or not quote or quote not in lines[number - 1]:
        errors.append(f"{where}: text is not a verbatim quote of that line")
    elif roles.get(number) not in CONDITION_ROLES:
        errors.append(f"{where}: its line has role `{roles.get(number)}`; a line that states a condition has role"
                      " `condition` (decides an output field) or `rule` (how every condition reads the input)")
    if condition.get("atomic") is not True:
        errors.append(f"{where}: not atomic; split it into one yes/no condition per requirement (TICK, CheckEval)"
                      " and give each its own output field")
    if condition.get("agrees_with_goal") is not True:
        errors.append(f"{where}: disagrees with the goal on its goal case; rewrite or remove the condition")
    if len(str(condition.get("goal_case", "")).strip()) < MIN_TEXT:
        errors.append(f"{where}: no goal case; write an input the goal wants passed (for a fail condition) or"
                      " failed (for a pass condition) and what this condition decides on it")
    if condition.get("method") not in methods:
        errors.append(f"{where}: method `{condition.get('method')}` is not a method id of the record")
    return errors


def check(record, text, evidence):
    """Return the errors of a record against the prompt text."""
    errors = []
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if record.get("sha256") != digest:
        errors.append(f"sha256 {str(record.get('sha256'))[:12]} is not the prompt's {digest[:12]}; the prompt"
                      " changed after the review, so review the changed text again")
    kind = record.get("kind")
    if kind not in KINDS:
        errors.append(f"kind `{kind}` is not one of {sorted(KINDS)}; `judge` when the output holds one verdict per"
                      " checked criterion, `other` for a selector, ranker, extractor, or generator")
    if len(str(record.get("goal", "")).strip()) < MIN_TEXT:
        errors.append("goal is missing; state in the user's terms what the call must decide or produce and which"
                      " inputs it must pass and fail")
    methods, method_errors = check_methods(record, evidence)
    lines = text.splitlines()
    roles, line_errors = check_lines(record, lines)
    errors += method_errors + line_errors
    covered, deciding, fields = set(), set(), {}
    for condition in record.get("conditions", []):
        errors += check_condition(condition, lines, roles, methods)
        number, field = condition.get("line"), condition.get("field")
        covered.add(number)
        if kind != "judge" or roles.get(number) != "condition":
            continue
        where = f"condition {condition.get('id')} (line {number})"
        if condition.get("note") is True and not field:
            continue
        deciding.add(number)
        if not field:
            errors.append(f"{where}: no output field; a judge's condition fills one verdict field, or is marked"
                          " `note: true` when it only says how its line's question reads the input")
        elif field in fields:
            errors.append(f"{where}: field `{field}` is also decided by condition {fields[field]}; one condition"
                          " per output field, so a field's verdict names the condition that failed")
        else:
            fields[field] = condition.get("id")
    for number in sorted(n for n, role in roles.items() if role in CONDITION_ROLES and n not in covered):
        errors.append(f"line {number} has role `{roles[number]}` but no condition quotes it")
    if kind == "judge":
        for number in sorted(n for n, role in roles.items() if role == "condition" and n not in deciding):
            errors.append(f"line {number} has role `condition` but no condition on it decides an output field")
    if kind == "judge" and record.get("reason_before_verdict") is not True:
        errors.append("the judge's output does not put the reason before each verdict; order the output so the"
                      " model reasons before it produces the verdict (Anthropic, develop-tests)")
    return errors


def main():
    parser = argparse.ArgumentParser(description="Check a prompt-review record.")
    parser.add_argument("record")
    parser.add_argument("--root", default=".", help="directory the record's prompt path is relative to")
    parser.add_argument("--evidence", help="research evidence file whose URLs the methods must come from")
    args = parser.parse_args()
    with open(args.record, encoding="utf-8") as handle:
        record = json.load(handle)
    evidence = None
    if args.evidence:
        with open(args.evidence, encoding="utf-8") as handle:
            evidence = handle.read()
    try:
        text = load_prompt(str(record.get("prompt", "")), args.root)
    except (OSError, ValueError, SyntaxError) as error:
        print(f"prompt-review: cannot read the prompt: {error}", file=sys.stderr)
        return 1
    errors = check(record, text, evidence)
    if errors:
        print(f"prompt-review: {record.get('prompt')} is not reviewed.", file=sys.stderr)
        print(WHY, file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        print(DONT, file=sys.stderr)
        return 1
    print(f"{OK} {record['prompt']} {record['sha256'][:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
