"""The round runner prv's reviewers use: one structured-output call per task and sample, validation, retries on
server refusal, sample pooling, finding re-location through `anchor-findings.py`, and the round summary.

Split out as a shared round runner in c2d2643; `sweep.py` beside this file is its only caller.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import http.client
import importlib.util
import json
import os
import random
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path


SKILLS = Path(__file__).resolve().parents[2]


# The review yardsticks rv and prv share, kept once in the review-technique skill (REVIEW-TECHNIQUES.md 8.0 common-1).
CATALOG = SKILLS / "review-technique" / "perspectives"


# What a change makes different, for someone who uses the code (`references/changes.md`); every change set element has
# one kind, and every catalog perspective names the kinds it is at stake in.
CHANGE_KINDS = (
    "returned_value", "stored_data", "state_and_ownership", "failure_result", "resource_use",
    "interface_and_name", "documented_promise", "test_contract", "external_contract",
)


# `structure` is a stake, not a change kind: the changes whose `structure.alters` is true, whatever their kind.
STAKE_KINDS = (*CHANGE_KINDS, "structure")


# What a change-set element touches beyond its kind, tagged by the change-set call so that code alone can decide which
# catalog perspectives a change picks (REVIEW-TECHNIQUES.md 6.2, step 3); `references/changes.md` defines each tag.
CHANGE_TAGS = (
    "fix", "feature", "layout", "new_unit", "new_logic", "concurrency", "resource", "trust_boundary", "model_call",
    "test_setup", "design_decision", "input", "io_or_parse", "serialized", "computation", "query", "sink",
    "user_interface", "claim",
)


DEPTHS = ("high", "low")


SEVERITIES = ("BLOCKER", "MAJOR", "MINOR", "NIT")


WINDOW_LINES = 60


# A server that refuses a call (overloaded, or a router whose circuit breaker is open) is waited for, not counted as
# a failed attempt: on 2026-11-20 the vllm-router on 100.99.0.1:8000 opened its circuit for 61 s after send errors to
# its workers, and 197 of 234 tasks failed because both attempts of each call came back refused within one second.
REFUSED_STATUSES = frozenset({429, 502, 503, 504})


REFUSAL_WINDOW_S = 900.0


BACKOFF_BASE_S = 2.0


BACKOFF_CAP_S = 60.0


# What a call reports and the round sums.
USAGE_KEYS = ("prompt_tokens", "completion_tokens")


FINDINGS_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["findings", "checked"],
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["id", "severity", "file", "line", "anchor", "condition", "evidence", "fix"],
                "properties": {
                    "id": {"type": "string"},
                    "severity": {"type": "string", "enum": list(SEVERITIES)},
                    "file": {"type": "string"},
                    "line": {"type": "integer"},
                    "anchor": {"type": "string"},
                    "condition": {"type": "string"},
                    "evidence": {"type": "string"},
                    "fix": {"type": "string"},
                },
            },
        },
        "checked": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["item", "location", "result"],
                "properties": {
                    "item": {"type": "string"},
                    "location": {"type": "string"},
                    "result": {"type": "string"},
                },
            },
        },
    },
}


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses resolves annotations through sys.modules
    spec.loader.exec_module(module)
    return module


anchor_findings = load_module("anchor_findings", Path(__file__).resolve().with_name("anchor-findings.py"))


@dataclass(frozen=True)
class Task:
    unit: dict
    perspective: str

    @property
    def name(self) -> str:
        return f"{self.unit['id']}__{self.perspective}"


@dataclass(frozen=True)
class CatalogPerspective:
    """One perspective of the shared catalog (`~/.agents/skills/review-technique/perspectives/<id>.md`): a review yardstick fixed before any change
    is seen, from which each review picks the ones its change has (the rule and the user's words behind it are in
    `~/.agents/skills/review-technique/SKILL.md`, section Perspective). It holds one core `value`, the `depth` it is judged at (`high`:
    structure, wide and shallow; `low`: behaviour inside functions, narrow and deep), the `picks` that select it (change
    kinds, `structure`, and change tags), the `when` sentence those picks stand for, the `broken_if` frame whose 〈〉
    slots a review fills with this change's names, whether a review of it must run something (`execute`), and its
    `sources`. The list is REVIEW-TECHNIQUES.md section 4."""

    id: str
    title: str
    value: str
    when: str
    broken_if: str
    depth: str
    picks: tuple[str, ...]
    execute: bool = False
    sources: str = ""


def catalog_problems(catalog: dict[str, CatalogPerspective]) -> list[str]:
    """What a catalog lacks for a review to cover every change by construction; empty when it is complete. A review
    only picks from the catalog, and a change always has a kind but not always a tag, so a kind that no `low`
    perspective picks by kind, structure that no `high` one picks, or external contracts that no `execute` one picks
    would leave changes nobody judges."""
    problems = []
    low = {pick for p in catalog.values() if p.depth == "low" for pick in p.picks}
    if missing := [kind for kind in CHANGE_KINDS if kind not in low]:
        problems.append(f"change kinds {missing} are picked by no `low` perspective, so changes of those kinds would be "
                        "judged line by line by nobody; give a low perspective those kinds")
    if not any(p.depth == "high" and "structure" in p.picks for p in catalog.values()):
        problems.append("no `high` perspective picks `structure`, so a structural change would be judged only at low "
                        "level, where a structural defect shows as its symptoms")
    if not any(p.execute and "external_contract" in p.picks for p in catalog.values()):
        problems.append("no `execute` perspective picks `external_contract`, so what an external program does with what "
                        "the code builds would be decided by reading the code that assumes it")
    return problems


CATALOG_FIELD_RE = re.compile(r"^(Value|Picked when|Broken if|Sources): (.+)$", re.MULTILINE)


def read_catalog(directory: Path = CATALOG) -> dict[str, CatalogPerspective]:
    """The perspective catalog, one file per perspective with `id`, `depth`, `picks`, and optional `execute` in its
    front matter and `Value:`, `Picked when:`, `Broken if:`, `Sources:` lines in its body, checked field by field and
    for coverage; a catalog that fails raises ValueError naming what to fix, since a review picks only from it."""
    catalog: dict[str, CatalogPerspective] = {}
    problems: list[str] = []
    for path in sorted(directory.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        head, _, body = text.removeprefix("---\n").partition("\n---\n")
        meta = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
        fields = dict(CATALOG_FIELD_RE.findall(body))
        title = next((line[2:].strip() for line in body.splitlines() if line.startswith("# ")), "")
        picks = tuple(pick.strip() for pick in meta.get("picks", "").split(",") if pick.strip())
        wrong = [f"no `{key}:` line" for key in ("Value", "Picked when", "Broken if", "Sources") if not fields.get(key)]
        if meta.get("id") != path.stem or path.stem in catalog:
            wrong.append("`id` is not the file name")
        if meta.get("depth") not in DEPTHS:
            wrong.append(f"depth is not one of {DEPTHS}")
        if not picks or set(picks) - set(STAKE_KINDS) - set(CHANGE_TAGS):
            wrong.append(f"picks {list(picks)} are not a non-empty list of change kinds, `structure`, or tags {CHANGE_TAGS}")
        if wrong:
            problems.append(f"{path.name}: " + "; ".join(wrong))
            continue
        catalog[path.stem] = CatalogPerspective(path.stem, title.removeprefix(path.stem).strip(), fields["Value"], fields["Picked when"],
                                                fields["Broken if"], meta["depth"], picks, meta.get("execute") == "true",
                                                fields["Sources"])
    if not catalog and not problems:
        problems.append("no perspective file")
    problems += catalog_problems(catalog) if not problems else []
    if problems:
        raise ValueError(f"{directory}: " + " | ".join(problems))
    return catalog


def strip_frontmatter(text: str) -> str:
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for index, line in enumerate(lines[1:], start=1):
            if line.strip() == "---":
                return "\n".join(lines[index + 1 :]).lstrip("\n")
    return text


def numbered_lines(lines: list[str], spans: list[tuple[int, int]]) -> str:
    """The 1-based line spans of `lines` as `number| text`, spans joined by an elision line (prv uses it too)."""
    return "\n  ...\n".join(
        "\n".join(f"{number:>5}| {lines[number - 1]}" for number in range(first, last + 1)) for first, last in spans
    )


def line_windows(ranges: list[tuple[int, int]], length: int, radius: int = WINDOW_LINES) -> list[tuple[int, int]]:
    """Line ranges widened by `radius` on each side, clipped to 1..length, touching ones merged (prv uses it too).

    A range whose widened start is past the end yields nothing; the caller decides how to show that.
    """
    windows: list[tuple[int, int]] = []
    for start, end in sorted(set(ranges)):
        first, last = max(1, start - radius), min(length, end + radius)
        if first > last:
            continue
        if windows and first <= windows[-1][1] + 1:
            windows[-1] = (windows[-1][0], max(windows[-1][1], last))
        else:
            windows.append((first, last))
    return windows


def validate_answer(answer: object) -> list[str]:
    """Schema violations of a parsed answer; empty when it is valid."""
    if not isinstance(answer, dict) or set(answer) != {"findings", "checked"}:
        return ["answer is not an object with exactly `findings` and `checked`"]
    problems = []
    for field_name in ("findings", "checked"):
        entries = answer[field_name]
        required = set(FINDINGS_SCHEMA["properties"][field_name]["items"]["required"])
        if not isinstance(entries, list):
            problems.append(f"`{field_name}` is not a list")
            continue
        for index, entry in enumerate(entries):
            if not isinstance(entry, dict) or set(entry) != required:
                problems.append(f"`{field_name}[{index}]` keys are not {sorted(required)}")
            elif field_name == "findings":
                if entry["severity"] not in SEVERITIES:
                    problems.append(f"`findings[{index}].severity` is not one of {SEVERITIES}")
                if not isinstance(entry["line"], int):
                    problems.append(f"`findings[{index}].line` is not an integer")
    if answer["checked"] == []:
        problems.append("`checked` is empty: every checklist item of the perspective needs a row")
    return problems


class ServerRefused(Exception):
    """The server did not take the call now (HTTP 429, 502, 503, 504, or a refused or dropped connection).

    `retry_after` is the server's Retry-After in seconds, None when it gave none.
    """

    def __init__(self, message: str, retry_after: float | None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


def retry_after_seconds(value: str | None) -> float | None:
    """Retry-After in its delay-seconds form (RFC 9110 section 10.2.3); the HTTP-date form is treated as absent."""
    return float(value) if value is not None and value.strip().isdigit() else None


def call_model(
    messages: list[dict], options: argparse.Namespace, schema: dict = FINDINGS_SCHEMA, schema_name: str = "prv-findings"
) -> tuple[str, dict, str]:
    """POST one chat completion held to `schema`; return the message content, the usage block, and the finish reason."""
    body = {
        "model": options.model,
        "messages": messages,
        "max_tokens": options.max_tokens,
        "response_format": {"type": "json_schema", "json_schema": {"name": schema_name, "schema": schema}},
    }
    if options.reasoning_effort:
        body["reasoning_effort"] = options.reasoning_effort
    headers = {"Content-Type": "application/json"}
    key = os.environ.get(options.api_key_env, "") if options.api_key_env else ""
    if key:
        headers["Authorization"] = f"Bearer {key}"
    request = urllib.request.Request(
        options.base_url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode("utf-8"), headers=headers
    )
    try:
        with urllib.request.urlopen(request, timeout=options.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        # The server states the cause (context length, schema) in the body, not in the status line.
        body = error.read().decode("utf-8", errors="replace")[:500]
        if error.code in REFUSED_STATUSES:
            raise ServerRefused(f"HTTP {error.code}: {body}", retry_after_seconds(error.headers.get("Retry-After"))) from error
        raise ValueError(f"HTTP {error.code}: {body}") from error
    except urllib.error.URLError as error:
        if isinstance(error.reason, ConnectionError):
            raise ServerRefused(f"connection failed: {error.reason}", None) from error
        raise
    except ConnectionError as error:  # the server closed the connection before it answered
        raise ServerRefused(f"connection lost: {error}", None) from error
    try:
        choice = payload["choices"][0]
        return choice["message"].get("content") or "", payload.get("usage") or {}, choice.get("finish_reason") or ""
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise ValueError(f"the response is not a chat completion ({type(error).__name__}: {error}): {str(payload)[:300]}") from error


@dataclass
class Reply:
    """The outcome of `request_json`: the valid answer, or None, with what it cost."""

    answer: dict | None
    attempts: int
    errors: list[str]
    usage: dict
    seconds: float


def request_json(
    messages: list[dict], options: argparse.Namespace, validate: Callable[[object], list[str]],
    schema: dict = FINDINGS_SCHEMA, schema_name: str = "prv-findings",
    on_invalid: Callable[[list[dict], str, list[str]], list[dict]] | None = None,
    call: Callable[..., tuple[str, dict, str]] = call_model,
) -> Reply:
    """Send one structured-output request; one retry when the call fails or the answer is invalid.

    A call the server refuses is sent again after a wait, capped exponential backoff with full jitter or the
    server's Retry-After, until it answers or `REFUSAL_WINDOW_S` passes; the wait uses no attempt.
    `validate` returns the problems of a parsed answer; `on_invalid` builds the retry's messages from the invalid
    content and its problems (by default the same messages are sent again). `call` sends the messages and returns
    the content, usage, and finish reason; prv passes `call_model`, one HTTP call.
    """
    attempts, errors, usage_total = 0, [], {"prompt_tokens": 0, "completion_tokens": 0}
    started = time.monotonic()
    refused_since, refusals = None, 0
    while attempts < 2:
        try:
            content, usage, finish_reason = call(messages, options, schema, schema_name)
        except ServerRefused as refusal:
            now = time.monotonic()
            refused_since = now if refused_since is None else refused_since
            left = REFUSAL_WINDOW_S - (now - refused_since)
            if left <= 0:
                errors.append(
                    f"the server refused every call for {REFUSAL_WINDOW_S:.0f} s, last: {refusal}; check that it "
                    "answers (/v1/models, its logs) before rerunning the task"
                )
                break
            backoff = random.uniform(0, min(BACKOFF_CAP_S, BACKOFF_BASE_S * 2**refusals))
            delay = min(left, refusal.retry_after if refusal.retry_after is not None else backoff)
            refusals += 1
            errors.append(f"refused: {refusal}; sent again after {delay:.1f} s")
            time.sleep(delay)
            continue
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError, ValueError) as error:
            attempts += 1
            errors.append(f"attempt {attempts}: call failed: {error}")
            continue
        attempts += 1
        refused_since, refusals = None, 0
        for key in USAGE_KEYS:
            if key in usage or key in usage_total:
                usage_total[key] = usage_total.get(key, 0) + int(usage.get(key) or 0)
        if finish_reason == "length":
            errors.append(
                f"attempt {attempts}: the answer stopped at --max-tokens {options.max_tokens} (finish_reason length); "
                "reasoning tokens count toward it, so rerun the task with a larger --max-tokens"
            )
            break
        try:
            answer = json.loads(content)
        except ValueError as error:
            errors.append(f"attempt {attempts}: content is not JSON: {error}")
            continue
        problems = validate(answer)
        if problems:
            errors.append(f"attempt {attempts}: " + "; ".join(problems))
            if on_invalid is not None:
                messages = on_invalid(messages, content, problems)
            continue
        return Reply(answer, attempts, errors, usage_total, round(time.monotonic() - started, 1))
    return Reply(None, attempts, errors, usage_total, round(time.monotonic() - started, 1))


def run_task(task: Task, messages: list[dict], anchor: Callable[[list[dict]], list[dict]], options: argparse.Namespace,
             call: Callable[..., tuple[str, dict, str]] = call_model,
             validate: Callable[[object], list[str]] = validate_answer, schema: dict = FINDINGS_SCHEMA) -> dict:
    """Review one task once (one sample) with `request_json`; `anchor` re-locates the answer's finding lines."""
    reply = request_json(messages, options, validate, schema, call=call)
    result = {
        "task": task.name, "unit": task.unit["id"], "perspective": task.perspective, "ok": reply.answer is not None,
        "attempts": reply.attempts, "errors": reply.errors, "seconds": reply.seconds, "usage": reply.usage,
    }
    if reply.answer is not None:
        result["findings"] = anchor(reply.answer["findings"])
        result["checked"] = reply.answer["checked"]
        if "questions" in reply.answer:
            result["questions"] = reply.answer["questions"]
    return result


class Progress:
    """A tqdm bar for the person watching and `progress.json` for the record."""

    def __init__(self, total: int, out: Path, label: str) -> None:
        self.label = label
        self.total, self.done, self.failed = total, 0, 0
        self.path = out / "progress.json"
        self.started = time.monotonic()
        self.lock = threading.Lock()
        try:
            from tqdm import tqdm

            self.bar = tqdm(total=total, desc=label, unit="task")
        except ImportError:
            self.bar = None
        self.write()

    def advance(self, result: dict) -> None:
        with self.lock:
            self.done += 1
            self.failed += 0 if result["ok"] else 1
            if self.bar is not None:
                self.bar.set_postfix(failed=self.failed)
                self.bar.update(1)
            else:
                print(f"{self.label}: {self.done}/{self.total} ({result['task']}, failed {self.failed})", file=sys.stderr)
            self.write()

    def write(self) -> None:
        elapsed = time.monotonic() - self.started
        remaining = elapsed / self.done * (self.total - self.done) if self.done else None
        record = {"done": self.done, "total": self.total, "failed": self.failed, "elapsed_s": round(elapsed, 1)}
        record["eta_s"] = round(remaining, 1) if remaining is not None else None
        self.path.write_text(json.dumps(record) + "\n", encoding="utf-8")

    def close(self) -> None:
        if self.bar is not None:
            self.bar.close()


def read_result(out: Path, task: Task, source_sha256: str) -> dict | None:
    """The task's output for this input; an output left by a run on another input does not count."""
    path = out / f"{task.name}.json"
    if not path.is_file():
        return None
    result = json.loads(path.read_text(encoding="utf-8"))
    return result if result.get("source_sha256") == source_sha256 else None


def merge_samples(task: Task, samples: list[dict]) -> dict:
    """One task output from its independent samples, in sample order.

    The task is valid only when every sample is; each finding and checked row
    keeps the number of the sample that wrote it, because two samples' ids collide.
    """
    merged = {
        "task": task.name, "unit": task.unit["id"], "perspective": task.perspective,
        "ok": all(sample["ok"] for sample in samples), "samples": len(samples),
        "attempts": sum(sample["attempts"] for sample in samples),
        "errors": [f"sample {n}: {error}" for n, sample in enumerate(samples, 1) for error in sample["errors"]],
        "seconds": max(sample["seconds"] for sample in samples),
        "usage": {key: sum(sample["usage"].get(key, 0) for sample in samples)
                  for key in USAGE_KEYS if any(key in sample["usage"] for sample in samples)},
    }
    if merged["ok"]:
        merged["findings"] = [{**finding, "sample": n} for n, sample in enumerate(samples, 1) for finding in sample["findings"]]
        merged["checked"] = [{**row, "sample": n} for n, sample in enumerate(samples, 1) for row in sample["checked"]]
        if any("questions" in sample for sample in samples):
            merged["questions"] = [{**row, "sample": n} for n, sample in enumerate(samples, 1) for row in sample.get("questions", [])]
    return merged


def failed_result(task: Task, error: BaseException) -> dict:
    """A sample that raised: kept as a failed output so the round still reports every task."""
    return {
        "task": task.name, "unit": task.unit["id"], "perspective": task.perspective, "ok": False, "attempts": 0,
        "errors": [f"the task raised {type(error).__name__}: {error}"], "seconds": 0.0,
        "usage": {"prompt_tokens": 0, "completion_tokens": 0},
    }


def run_round(
    all_tasks: list[Task], tasks: list[Task], build: Callable[[Task], list[dict]],
    anchor: Callable[[list[dict]], list[dict]], options: argparse.Namespace, out: Path, source_sha256: str, started: float,
    label: str, only_arg: Callable[[Task], str],
) -> int:
    """Run `tasks` (`--samples` each, all at once), write one output per task, and report every task of `all_tasks`.

    The caller (`sweep.py`) decides the tasks, how a task's messages are built, how its findings are anchored, which
    input `source_sha256` names, the round's `label` for progress and messages, and `only_arg`, the `--only` value
    that reruns a task in the caller's command. Each sample is one HTTP call (`call_model`).
    Exit 0 when every task of `all_tasks` has a valid output for this input, 1 otherwise.
    """
    messages = {task.name: build(task) for task in tasks}
    progress = Progress(len(tasks), out, label)
    done: dict[str, dict[int, dict]] = {task.name: {} for task in tasks}
    with concurrent.futures.ThreadPoolExecutor(max_workers=options.max_concurrency) as pool:
        futures = {
            pool.submit(run_task, task, messages[task.name], anchor, options, call_model, validate_answer, FINDINGS_SCHEMA): (task, number)
            for task in tasks
            for number in range(1, options.samples + 1)
        }
        for future in concurrent.futures.as_completed(futures):
            task, number = futures[future]
            try:
                done[task.name][number] = future.result()
            except Exception as error:  # noqa: BLE001 - recorded as the sample's failure; the round must still report every task
                done[task.name][number] = failed_result(task, error)
            if len(done[task.name]) < options.samples:
                continue
            result = merge_samples(task, [done[task.name][n] for n in range(1, options.samples + 1)])
            result["source_sha256"] = source_sha256
            (out / f"{result['task']}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            progress.advance(result)
    progress.close()
    results = [read_result(out, task, source_sha256) for task in all_tasks]
    failed_tasks = [task for task, result in zip(all_tasks, results) if not (result and result["ok"])]
    failed = sorted(task.name for task in failed_tasks)
    results = [result for result in results if result]
    severities = {s: 0 for s in SEVERITIES}
    for result in results:
        for finding in result.get("findings", []):
            severities[finding["severity"]] += 1
    summary = {
        "tasks": len(all_tasks),
        "ok": len(all_tasks) - len(failed),
        "failed": failed,
        "wall_s": round(time.monotonic() - started, 1),
        "slowest_s": max((r["seconds"] for r in results), default=0),
        "this_run_tasks": len(tasks),
        "samples": options.samples,
        "prompt_tokens": sum(r["usage"]["prompt_tokens"] for r in results),
        "completion_tokens": sum(r["usage"]["completion_tokens"] for r in results),
        "findings_by_severity": severities,
        "model": options.model,
        "base_url": options.base_url,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary), file=sys.stderr)
    if failed:
        print(
            f"{label}: {len(failed)} tasks have no valid output ({', '.join(failed)}). What they cover is unreviewed "
            "from their perspective: read each task file's `errors`, fix the cause (endpoint, token limit, schema), "
            f"and rerun them with --only {' '.join(sorted(only_arg(task) for task in failed_tasks))}; "
            "do not drop them from the review or mark them reviewed.",
            file=sys.stderr,
        )
        return 1
    return 0
