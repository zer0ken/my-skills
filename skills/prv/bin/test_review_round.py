"""Pin the round runner's server handling: retries, refusals, Retry-After, a closed port, a cut answer, and windows."""

import argparse
import contextlib
import http.server
import importlib.util
import io
import json
import socket
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import ClassVar
from unittest import mock

SPEC = importlib.util.spec_from_file_location("prv_review_round", Path(__file__).with_name("review_round.py"))
assert SPEC and SPEC.loader
rounds = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = rounds
SPEC.loader.exec_module(rounds)

ANSWER = json.dumps({"findings": [], "checked": [{"item": "1", "location": "plan.md:1", "result": "ok"}]})


class Endpoint(http.server.BaseHTTPRequestHandler):
    """Answers chat completions with `respond(body)`: content, (content, finish_reason), or a raw
    {"status", "payload", "headers"} response."""

    respond = staticmethod(lambda body: ANSWER)
    requests: ClassVar[list] = []

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Endpoint.requests.append(body)
        reply = Endpoint.respond(body)
        status, headers = 200, {}
        if isinstance(reply, dict):
            status, payload, headers = reply["status"], json.dumps(reply["payload"]), reply.get("headers", {})
        else:
            content, finish_reason = reply if isinstance(reply, tuple) else (reply, "stop")
            choice = {"message": {"content": content}, "finish_reason": finish_reason}
            payload = json.dumps({"choices": [choice], "usage": {"prompt_tokens": 10, "completion_tokens": 5}})
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(payload.encode())

    def log_message(self, format, *args) -> None:
        pass


def task_of(body: dict) -> str:
    return body["messages"][-1]["content"]


class RoundTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Endpoint)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        Endpoint.requests = []
        Endpoint.respond = staticmethod(lambda body: ANSWER)

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def run_round(self, base_url: str | None = None, max_tokens: int = 1000) -> int:
        options = argparse.Namespace(
            base_url=base_url or f"http://127.0.0.1:{self.server.server_port}/v1", model="fake", api_key_env=None,
            samples=1, max_concurrency=4, max_tokens=max_tokens, timeout=30, reasoning_effort="",
        )
        tasks = [rounds.Task({"id": "plan"}, pid) for pid in ("H1", "H7")]

        def build(task):
            return [{"role": "system", "content": "s"}, {"role": "user", "content": task.name}]

        with contextlib.redirect_stderr(io.StringIO()):
            return rounds.run_round(tasks, tasks, build, lambda findings: findings, options, self.out, "sha",
                                    time.monotonic(), "test round", lambda task: task.perspective)

    def read(self, name: str) -> dict:
        return json.loads((self.out / name).read_text(encoding="utf-8"))

    def test_invalid_answer_is_retried_once(self) -> None:
        calls: dict[str, int] = {}

        def respond(body: dict) -> str:
            task = task_of(body)
            calls[task] = calls.get(task, 0) + 1
            return "not json" if task == "plan__H1" and calls[task] == 1 else ANSWER

        Endpoint.respond = staticmethod(respond)
        self.assertEqual(self.run_round(), 0)
        result = self.read("plan__H1.json")
        self.assertEqual(result["attempts"], 2)
        self.assertTrue(result["errors"][0].startswith("sample 1: attempt 1: content is not JSON"))

    def test_refused_call_is_sent_again_until_the_server_answers(self) -> None:
        calls: dict[str, int] = {}
        lock = threading.Lock()
        open_circuit = {"status": 503, "payload": {"error": "No available workers (all circuits open or unhealthy)"}}

        def respond(body: dict):
            task = task_of(body)
            with lock:
                calls[task] = calls.get(task, 0) + 1
                refused = task == "plan__H1" and calls[task] <= 3
            return open_circuit if refused else ANSWER

        Endpoint.respond = staticmethod(respond)
        with mock.patch.object(rounds, "BACKOFF_BASE_S", 0.01):
            self.assertEqual(self.run_round(), 0, "a server that refuses for a while must not leave the task unreviewed")
        result = self.read("plan__H1.json")
        self.assertTrue(result["ok"])
        self.assertEqual(result["attempts"], 1, "a refused call is a wait, not a used attempt")
        self.assertEqual(calls["plan__H1"], 4)
        self.assertEqual(sum(error.startswith("sample 1: refused: HTTP 503") for error in result["errors"]), 3)

    def test_refusal_longer_than_the_window_fails_the_task(self) -> None:
        refusal = {"status": 503, "payload": {"error": "No available workers"}}
        Endpoint.respond = staticmethod(lambda body: refusal if task_of(body) == "plan__H1" else ANSWER)
        with mock.patch.object(rounds, "BACKOFF_BASE_S", 0.01), mock.patch.object(rounds, "REFUSAL_WINDOW_S", 0.2):
            self.assertEqual(self.run_round(), 1)
        result = self.read("plan__H1.json")
        self.assertFalse(result["ok"])
        self.assertIn("the server refused every call for 0 s, last: HTTP 503", result["errors"][-1])
        self.assertEqual(self.read("summary.json")["failed"], ["plan__H1"])

    def test_retry_after_sets_the_wait(self) -> None:
        calls: list[int] = []

        def respond(body: dict):
            if task_of(body) != "plan__H1":
                return ANSWER
            calls.append(1)
            if len(calls) == 1:
                return {"status": 429, "payload": {"error": "queue full"}, "headers": {"Retry-After": "0"}}
            return ANSWER

        Endpoint.respond = staticmethod(respond)
        with mock.patch.object(rounds, "BACKOFF_BASE_S", 1000.0):  # a jittered wait would take minutes
            self.assertEqual(self.run_round(), 0)
        self.assertIn("sent again after 0.0 s", self.read("plan__H1.json")["errors"][0])

    def test_closed_port_is_a_refusal(self) -> None:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            closed = probe.getsockname()[1]
        with mock.patch.object(rounds, "BACKOFF_BASE_S", 0.01), mock.patch.object(rounds, "REFUSAL_WINDOW_S", 0.2):
            self.assertEqual(self.run_round(f"http://127.0.0.1:{closed}/v1"), 1)
        errors = self.read("plan__H1.json")["errors"]
        self.assertTrue(errors[0].startswith("sample 1: refused: connection failed"), errors[0])
        self.assertIn("the server refused every call", errors[-1])

    def test_answer_cut_at_max_tokens_is_not_retried(self) -> None:
        cut = ('{"findings": [', "length")
        Endpoint.respond = staticmethod(lambda body: cut if task_of(body) == "plan__H1" else ANSWER)
        self.assertEqual(self.run_round(max_tokens=100), 1)
        result = self.read("plan__H1.json")
        self.assertEqual(result["attempts"], 1)
        self.assertEqual(result["errors"], [
            "sample 1: attempt 1: the answer stopped at --max-tokens 100 (finish_reason length); "
            "reasoning tokens count toward it, so rerun the task with a larger --max-tokens"
        ])

    def test_line_windows_merge_when_they_touch(self) -> None:
        self.assertEqual(rounds.line_windows([(100, 100), (150, 150), (400, 400)], 420), [(40, 210), (340, 420)])


if __name__ == "__main__":
    unittest.main()
