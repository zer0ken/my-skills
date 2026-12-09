---
name: prompt-review
description: "Review a model-call prompt (an LLM judge, gate, classifier, grader, extractor, or generation instruction) condition by condition against the known method its research names, record the review tied to the prompt's sha256, and pass the record through the bundled checker. Use before such a prompt is measured, committed, or its measured results are brought to the user for a decision; before another measurement round that changes only its wording; when accepting a worker's prompt; and in every brief that delegates writing or changing one. 모델 호출 프롬프트(판정, 게이트, 분류, 추출, 생성 지시)를 측정하거나 커밋하거나 그 결과로 사용자에게 묻기 전에 사용한다."
metadata:
  author: hrlee
  version: "1.1.0"
  domain: llm
  triggers: 프롬프트 검토, 프롬프팅, 판정 지시, 게이트 프롬프트, judge prompt, gate prompt, rubric, checklist, prompt review
---

# prompt-review

A model-call prompt is reviewed as text, line by line, against the method the field uses for that kind of call, before anyone measures it. Measurement shows how often the prompt is wrong; it does not show which written condition makes it wrong, and changing wording between measurement rounds without that reading only samples the noise.

The case (2026-12-09, agent-notion #50, issue #46): a worker wrote an answer gate as five pass/fail items, each bundling several conditions into one bit, with one fail condition that inverted the goal ("질문에 이미 있는 값만 뒷받침하는 원문을 인용했으면 실패"), so the gate dropped status documents the answer needed. Its own research had found the method (TICK: "decompose the instruction into a series of YES/NO questions"; CheckEval: "breaks down evaluation into discrete Boolean questions") and the prompt did not apply it; the worker never loaded `llm-expert`. The coordinator then ran about six measurement rounds that changed only wording, never read the prompt against the method, and asked the user to decide. The user's words, with the profanity left out: "프롬프팅도 ... 안 해놓고 자꾸 뭘 질문하냐?", "프롬프팅 해라", and "앞으로 한 번만 더 프롬프팅 안 하고 ... 만들어두면".

Address the user in Korean with the neutral technical written-style rule (`~/.agents/skills/sucks/SKILL.md`). Apply `~/.agents/skills/llm-expert/SKILL.md` for the field's knowledge of prompts, output contracts, and judges; this skill is the procedure that makes the review happen and leaves a checkable record.

## When

1. Before a prompt that a model call receives is measured, committed, or pushed, and again after every edit of it, since the record holds the sha256 of the text it reviewed.
2. Before a question to the user about a prompt's measured results. A decision request about a prompt that has no passing record is premature; review and fix the prompt first.
3. Before a measurement round that changes only the prompt's wording. When a measurement disagrees with the goal, find the condition whose output field gave the wrong verdict, and review that condition against the goal case that failed; do not reword and remeasure.
4. When a lead accepts a worker's prompt: read the prompt with its record, rerun the checker, and check the answers the record gives (is each quoted condition really one requirement, does its goal case really run it).
5. A brief that delegates writing or changing a prompt names this file, requires the record, and asks for the record path and the checker's last line in the report.

## Procedure

1. Write the goal in the user's terms: what the call must decide or produce, and which inputs it must pass and which it must fail. Take them from the labels, cases, or decisions the work already has.
2. Name the method. Use the method the work's own prior research found (`~/.agents/skills/prior-research/SKILL.md`); for a judge, gate, or classifier that is checklist decomposition into yes/no questions unless the research names another. If the research found a method the prompt does not follow, rewrite the prompt by that method before reviewing it.
3. Give every non-blank line a role: `task`, `input`, `rule` (how every condition reads the input), `condition` (decides an output field), `output`, `example`, or `other`.
4. Quote every condition the `rule` and `condition` lines state, verbatim, one entry per requirement. A sentence that joins two requirements ("A 이고 B", "A 나 B 면 실패"), adds an exception, or names several things to check is several conditions. For each condition answer:\
  4.1 `atomic`: does the quote ask exactly one yes/no question? If not, the prompt is split, not the answer.\
  4.2 `field`: for a judge, the one output field this condition decides. Two conditions in one field mean a 0 cannot name the condition that failed. A sentence on a question's line that only says how that question reads the input ("계산이 없으면 YES 다") is a reading note: mark it `note: true` with no field, and answer 4.1, 4.3, and 4.4 for it as for any condition.\
  4.3 `goal_case`: an input the goal wants passed, for a fail condition, or failed, for a pass condition, and what this condition decides on it. Pick the case nearest the condition's edge, such as a needed document that also restates a value the question gave.\
  4.4 `agrees_with_goal`: whether the condition decides that case the way the goal does. A condition that fails the goal's own pass case is inverted; rewrite or remove it.
5. For a judge, set `reason_before_verdict` only when the output puts each reason before its verdict, in the schema's field order or with thinking on.
6. Save the record next to the work's research evidence, as `prompt-review-<prompt name>-<sha256 head>.json`, and run the checker until it prints the OK line. Fix the prompt, not the record, and review the new text again:\
  `python3 -I ~/.agents/skills/prompt-review/bin/check-prompt-review.py <record> --root <repository root> [--evidence <research evidence file>]`
7. Only then measure, commit, or ask. Report the record path and the checker's last line with the measurement.

## Record

```json
{
  "prompt": "agent/answer_gate.md",
  "sha256": "<sha256 of the prompt text>",
  "kind": "judge",
  "goal": "Pass answers whose facts are all in their cited excerpts; fail answers with an uncited fact.",
  "methods": [{"id": "M1", "name": "TICK", "url": "https://arxiv.org/html/2410.03608v1",
               "quote": "decompose the instruction into a series of YES/NO questions"}],
  "lines": [{"line": 1, "role": "task"}, {"line": 4, "role": "condition"}],
  "conditions": [{"id": "c1", "line": 4, "text": "<verbatim quote>", "field": "facts_supported",
                  "atomic": true, "goal_case": "<input and what the condition decides>",
                  "agrees_with_goal": true, "method": "M1"}],
  "reason_before_verdict": true
}
```

`prompt` is a path relative to `--root`, or `path::SYMBOL` for a module-level string constant of a Python file. A reading note is a condition entry with `"note": true` and no `field`; every `condition` line of a judge still needs one entry that decides a field. `kind` is `judge` only when the output holds one verdict per checked criterion (a pass/fail, yes/no, or score field per question); a call whose conditions together shape one output, such as a selector that returns document numbers, a ranker, an extractor, or a generator, is `other`, since one condition per field cannot apply to it. Only a judge needs `field` and `reason_before_verdict`.

## Checker

`bin/check-prompt-review.py` enforces what text can show: the sha256 matches the current prompt, every non-blank line has one role, every `rule` and `condition` line is quoted by at least one condition, every quote is verbatim, every condition is answered `atomic` and `agrees_with_goal` with a goal case and a method of the record, each judge condition has its own output field, the judge reasons before its verdicts, and each method has a URL and a quote, which with `--evidence` must be a URL of the research. It cannot tell whether an answer is honest: whether a quote really holds one requirement or a goal case really runs the condition is the reviewer's judgment, and the lead's reading in When 4 checks it. `bin/test_check_prompt_review.py` pins the checks; run it after changing the checker.

## Sources

| Method | Source | Quoted sentence |
| --- | --- | --- |
| Checklist of yes/no questions, one requirement each | TICK, https://arxiv.org/html/2410.03608v1 | "decompose the instruction into a series of YES/NO questions. Each question asks whether a candidate response meets a specific requirement of the instruction." |
| Discrete Boolean questions | CheckEval, https://arxiv.org/html/2403.18771v2 | "our framework breaks down evaluation into discrete Boolean questions. This decomposition simplifies each individual evaluation question and clarifies the rationale behind evaluation decisions." |
| Clear rubric, reasoning before the score | Anthropic, https://platform.claude.com/docs/en/test-and-evaluate/develop-tests | "Have detailed, clear rubrics" and "Use a grader model with thinking on, so that it reasons before it produces an evaluation score." |

Each quote was found on its page by `curl` on 2026-12-09 (HTTP 200).
