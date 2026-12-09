---
name: my-code-plan
description: "Plan every code change top-down as a tree of context depths, from depth 0 (the user story or requirement in the user's wording) down to depth N (the actual code changes), refining exactly one depth at a time, and pass the tree through the bundled checker before the first code edit. Use once per task whose purpose is to modify code, whatever its size or source: a one-line fix, a review finding, an issue, a script written during an investigation. Not for writing documents, notes, plans, or rules, and not per file write. 코드 수정이 목적인 작업이면 단위가 크든 작든, 리뷰 지적 수정이든 이슈 해결이든 조사든 그 작업을 시작할 때 한 번 사용한다."
metadata:
  author: hrlee
  version: "1.6.0"
  domain: planning
  triggers: 코드 계획, 알려진 해법, 웹 조사, 코드 수정, 맥락 깊이, 탑다운 계획, 계획 트리, 리뷰 지적 수정, 이슈 해결, code plan, context depth, top-down plan, stepwise refinement
---

# my-code-plan

Plan a code change the way the user (이현령) plans it: start at context depth 0 and descend one depth at a time until every branch ends in a concrete code change. The user's words (2026-11-18): "이현령은 맥락 깊이 0부터 시작해서 탑다운으로 기획을 시작한다. 중요한 점은 0: 최상위 요구사항, N: 실제 코드 변경, 그리고 그 사이에 트리(그래프)처럼 내려가면서 한 깊이씩 계획을 구체화하는 것이다." and "맥락 깊이 0(최상위 유저스토리/요구사항) > 1 > 2 > ... > N. (충분히 구체화됨) 이 순서다." On when it applies (same day): "코드를 짜기 전에 반드시!!!! 이 스킬을 읽고 실행해야돼. 모든 코드 수정 전에는.", "단위가 크든 작든.", "리뷰 지적에 대한 수정이든", "이슈 해결이든", "조사이든.", "뭐든". The user's words on its scope (2026-11-18), after a hook had blocked every file write, documents included: "코드 수정이 목적일 때에 쓰라고" and "실제로 파일에 뭔가 쓸 때마다 하는게 아니라고".

Address the user in Korean with the neutral technical written-style rule (`~/.agents/skills/sucks/SKILL.md`).

## Concepts

| Name | Definition |
| --- | --- |
| context depth | The number of refinement steps between a node and the requirement it serves; depth 0 is the requirement itself. |
| node | One statement of the plan at one depth, with the observation that shows it holds. |
| refinement | The edge from a node at depth d to the nodes at depth d+1 that together make it hold. |
| leaf | A node that names one code change: a file, the symbol or region in it, the edit, and the test or observation that pins it. |
| plan tree | The nodes and refinements of one change, a directed acyclic graph rooted at depth 0, since one child may serve several parents. |
| computation | A node whose content is how a result is derived from data: a query, an aggregation, a selection, a ranking, a search, a numeric routine. |
| algorithm table | The record of each computation's choice: the problem it solves named by its known type, at least two known candidates with their complexity, the one chosen, and why. |

The method connects two known techniques. Stepwise refinement decomposes a task into subtasks in a sequence of refinement steps, each a design decision that makes the previous level more concrete (Wirth, "Program Development by Stepwise Refinement", CACM 14(4), 1971, https://doi.org/10.1145/362575.362577). Goal-oriented requirements engineering refines a goal into subgoals with AND-refinements, where a refinement is complete when its children together suffice for the parent (Darimont and van Lamsweerde 1996, as summarized in https://en.wikipedia.org/wiki/KAOS_(software_development) and the KAOS literature). From the first comes "one depth per step"; from the second come the completeness and necessity checks on each refinement.

## When

Run this skill once per task whose purpose is to modify code, before its first code edit: a one-line change, a review finding, a CI failure, an issue, a script for an investigation. It is a planning step of the task, not a step before each file write, and writing documents, notes, plans, or rules is not code modification. A change whose plan already exists extends that plan with the new requirement at depth 0 instead of editing outside it. Small changes produce small trees, not no tree: a one-line review fix is still depth 0 (the finding in the reviewer's words), depth 1 (the condition that must hold afterwards), and depth 2 (the edit and its test).

Inside a staged workflow such as my-workflow, the stage order belongs to the workflow; this skill is how the code of a stage is planned before it is edited.

## Depths

The number of depths is not fixed; descend until every branch reaches a leaf. A typical tree uses these depths, and each depth refines exactly one step of concreteness.

| Depth | What a node at this depth states | Grounded in |
| --- | --- | --- |
| 0 | The user story or requirement, quoted in the original wording (user, issue, reviewer). | The original message, issue, or review comment. |
| 1 | A completion condition: an observable state that must hold for the requirement to be met. | The requirement and the user's decisions; not the code in hand. |
| 2 | The behavior or component that produces the condition, named by the known name of the method or pattern it is and placed in the architecture's known pattern, with the concrete thing it is in the work (a file, a fixture, a job, a container, a command) and its current state. | The known solutions surveyed in `## Known solutions`, the code as it is, read with LSP or Serena, and the records that introduced it. |
| 3 | The contract the component needs: interface, data model, query, prompt, or schema, with the callers it touches. | The callers and write paths, listed by search. |
| N | The leaf: `path::symbol`, the edit, and the test or observation that pins it. | The contract above it. |

A node is concrete enough to be a leaf when an implementer can make the edit without a further decision and the check is something that can be run or observed. When a node at depth d would need a decision to turn into code, it is not a leaf; refine it.

## Procedure

1. Write depth 0. Quote the requirement in its original wording, with its situation. Do not paraphrase it into a solution. When the plan sets a target level for something measurable (time, accuracy, cost), set it at an absurdly high level, write it as achievable, and write next to it "나는 할 수 있다, 그것은 이론상 가능한 수치이다.", as the user's Philosophy requires.
2. Survey the known solutions before writing depth 1, because a tree grounded only in the code in hand and memory repeats what the field already solved better. Name the problem this change is an instance of the way the field names it, and search in the instructions' investigation order: the official documentation on the web of the product, library, or API the change touches, then a web search for the known solutions to that problem, then the repository's and organization's own records. Read each page you cite; a URL recalled from memory or a front page you did not read is not a source. Write the result in `## Known solutions` as the plan file section shows, with at least one web source, also for a one-line fix, where the source is the documentation of what the line calls. Inside a my-workflow run, the analyze step already surveyed: write only `run: <path of the analyze record>`. The user's words (2026-11-25), given as a general instruction with no particular plan named, after sessions planned from local code: "계획을 세울 때 웹 조사를 안한다. 개선해라."; of 73 Claude sessions of the week before that ran this checker or wrote a `PLAN-*.md`, 52 had made no web search or fetch before it.
3. Settle depth d before writing depth d+1. For each node at depth d, check its refinement from depth d-1:\
  3.1 Completeness: the siblings together make the parent hold. Name the observation that would show a gap. A node that chooses a design, usually at depth 2 or 3, is judged before it is settled: reason from the user's goal and the rules that apply, write the assumptions the choice rests on apart from what the user said, and walk an ordinary case and the counterexamples the requirement's words admit through it. A counterexample where the node holds and its parent fails means the node states a proxy of the intent; change the node, not the case, and make its `check` the observation that fails on that counterexample. The user's words (2026-12-07), after a Codex session, implementing a write that must follow reading every row the user named, kept fixing each counterexample a review reproduced (the last: the mocked Notion write ran when the search found only a guide page and no table) and then proposed adding a self-check just before the review request: "니가 뭘 의도하고 구현했고 의도가 잘못됐나 구현이 잘못됐나, 규칙은 지켰나, 똑바로 생각 안하냐고" and "개발할때 애초에 고려해서 하라고".\
  3.2 Necessity: each node is needed by its parent. A node nothing depends on is removed, and so is what exists only to support it; prefer removal to addition.\
  3.3 One step: the node is exactly one step more concrete than its parent. A depth-1 condition that already names a function skipped a depth; split it.\
  3.4 Grounds: the node rests on what the "Grounded in" column names and on the survey of step 2, checked at its source. Existing practice for the same pattern in the codebase is checked against those grounds, not counted as one: the node follows it only where the check shows it correct for this case, and a practice the check finds wrong is named in the plan as a defect, with the follow-up issue draft that replaces it, written as the instructions' issue approval policy says and not posted at once. The check is written in `## Precedents`, as the plan file section shows: the commit, PR, or issue that introduced the practice, read, and its reason checked against the present contract and callers. A practice counts as existing code the node rests on when the node cites it, takes a mechanism, a failure handling, a default, or a fallback from it, or reuses its client, model, config key, or function for another purpose. A node whose mechanism has no known name in the survey, such as the plan's own joining of two known methods, is presumed a wrong design and stays in the tree only as the instructions' solution-construction rule allows (the user's words, 2026-11-25: "기존에 알려진 이름이 없다면 그건 잘못된 설계일 가능성이 높다고 명심해라").\
  3.5 Algorithm: a node that specifies a computation, usually a contract at depth 3, has its row in the algorithm table before it is settled. Name the problem by its known type, list the formal definitions the requirement's words admit, and for each the known algorithms with their complexity in the input sizes, the platform's native features among them (a DB aggregate or index, a library routine); the one that first meets the definition is one candidate, not the answer. Choose the cheapest that meets the requirement and the user's decisions, and when candidate definitions give results that differ in a way the requirement cares about and its words do not decide, ask. A small current input does not keep a higher-complexity candidate. The case (2026-11-20): "embedding 기준으로, 묶인 정보 중 중앙에 있는 것을 대표로 삼자" was built as an all-pairs medoid, O(m²), where the member nearest the centroid takes O(m) and is the member with the least sum of squared distances; the user asked "Centroid 몰라?" and "왜 이런 알고리즘을 말 안하면 안쓰는거야?".\
  Then mark every node at depth d `settled`. Only then write depth d+1 as `draft`.
4. Descend until every branch ends in a leaf. A leaf names one change; a rename across files is one leaf per file.
5. Run the checker and fix what it reports until it prints the approval line:\
  `python3 -I ~/.agents/skills/my-code-plan/bin/check-plan.py <plan file> --repo <repository or worktree root>`\
  Keep the plan file outside the repository, in the work artifact directory, so it is not committed by accident.
6. Edit only what the leaves name. A needed edit that no leaf names means the tree has a gap: add it under the node it serves, from the highest depth that changes, and run the checker again.
7. When a problem appears during or after the edit (a failing test, a review finding, a wrong result, or code or data that contradicts an assumption written under step 3.1), trace it up to the highest node whose content caused it, fix that node, and rewrite every node under it. A fix at the leaf where the problem surfaced is not a fix.

## Plan file

The plan is a Markdown file with one table under the heading `## Plan tree`. Above the table, write the goal in the user's wording and the user's decisions, each with the situation it answered, and then the survey under the heading `## Known solutions`:

```
## Known solutions

문제 유형: account lockout after repeated failed authentication
S1: lock after a failure threshold within a window | https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html | `src/auth/service.py::AuthService.login` has no counter yet
S2: <solution> | <source you read: URL or path:line> | <whether the target offers it and where you checked, or 미확인>
```

One `문제 유형:` line and one `S<n>:` line per solution, each with the three `|` fields; at least one source is a web URL, not `localhost`. Inside a my-workflow run the section is the one line `run: <path of the analyze record>`, whose `## 알려진 해법` section holds the survey.

When a node rests on existing code, the plan holds `## Precedents`, and every node that names a precedent or a convention cites the `P<n>` line that checked it:

```
## Precedents

P1: failed logins counted in memory `src/auth/service.py:88` | 4be21c9 (#9: "count in memory until the store has a column") | `rg -n failure_count src/` shows two workers share no memory | 근거 아님: #9's reason ended when the store got its column; the counter rests on S1
```

The four fields are the existing code (`path:line`, `#number`, or URL), the introducing commit, PR, issue, or decision document you read (or `없음` with the search command in backticks), the present contract and callers you checked, and the verdict: `성립: <why the record's reason holds here>`, `근거 아님: <why it does not carry over, or that no record exists, and the grounds instead>`, or `결함: <follow-up issue draft path>`. A plan that rests on no existing code writes `none: <reason>` or leaves the section out. The case (2026-11-30, atlas-overview#55): a response round planned "Model yes/no classifier (policy.py precedent, issue #278)" without reading the PR that introduced it and copied its fail-open handling, and the user asked "내가 '기존 코드를 뭐라고 생각하라고' 했지?".

| id | depth | parents | node | check | code | status |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | 0 | - | "로그인 실패가 5번이면 잠근다" (issue #12) | the issue's acceptance criteria hold | - | settled |
| C1 | 1 | R1 | The fifth failed login within 10 minutes locks the account | test of the fifth failure | - | settled |
| B1 | 2 | C1 | `AuthService.login` counts failures per account | unit test of the counter | - | settled |
| L1 | 3 | B1 | Increment and check the failure count in `login` | `test_auth.py::test_fifth_failure_locks` | `src/auth/service.py::AuthService.login` | settled |
| L2 | 3 | B1 | Add the count column | migration test | `new:migrations/0012_failure_count.sql` | settled |

Below the tree, the heading `## Algorithms` holds the algorithm table, one row per computation node. The example row below belongs to another plan, whose leaf L1 picks a merged group's representative.

| node | problem | candidates | chosen | grounds |
| --- | --- | --- | --- | --- |
| L1 | 1-medoid of a group's m embeddings of dimension d | sum of distances medoid: O(m²·d); nearest to centroid: O(m·d) | nearest to centroid | It is the member with the least sum of squared distances (Σⱼ‖xᵢ−xⱼ‖² = m‖xᵢ−c‖² + const), which meets "중앙에 있는 것" in one pass. |

Below it, the heading `## Model-call prompts` lists each prompt a model call receives (a judge, gate, classifier, extractor, or generation instruction, in a file or a string constant) that the change writes or edits, one line `M<n>: <leaf id> | <prompt path or path::SYMBOL>` per prompt, and the leaf's `check` runs `~/.agents/skills/prompt-review/bin/check-prompt-review.py` on that prompt's review record before any measurement of it; a plan that touches no such prompt writes the one line `none: <reason>`. The case (2026-12-09, agent-notion #50): a leaf that rewrote a gate prompt had "replay, then four sets x2 judge7" as its check, and the prompt went through six wording-only measurement rounds without being read against the method its research had found; the user said "프롬프팅도 ... 안 해놓고 자꾸 뭘 질문하냐?".

`candidates` separates entries with `;`, each `<name>: <complexity>` with a big-O bound, and `chosen` is one of the names. A plan with no computation writes, under the heading, the one line `none: <reason>`, such as `none: the change renames a column`.

The columns of the plan tree are fixed: `id` is unique, `depth` an integer, `parents` the comma-separated ids at depth - 1 (`-` at depth 0), `check` the observation that shows the node holds, `code` `-` for an inner node and `path` or `path::symbol` for a leaf, relative to `--repo` or absolute when the change spans repositories (`new:` before a file the change creates), and `status` `draft` or `settled`.

## Checker

`bin/check-plan.py` enforces the structure: unique ids, a depth-0 root, parents exactly one depth up, no draft depth above a deeper one, a check on every node, children for every inner node, no children under a leaf, leaves at depth 2 or deeper, leaf paths that exist (or, with `new:`, do not yet exist) under `--repo`, a `## Known solutions` section that is either `run:` naming a record with a `## 알려진 해법` section or a `문제 유형:` line and `S<n>:` lines of three fields with at least one web URL, a `## Precedents` ledger once a row or the survey names a precedent or a convention, with four fields per `P<n>` line, `성립` only beside an introducing record, a `결함` draft that exists, and a `P<n>` cited by every row that names a precedent, and an `## Algorithms` section that is either `none: <reason>` or rows naming a tree node, a problem, at least two candidates each with a big-O bound, a chosen candidate, and grounds, and a `## Model-call prompts` section that is either `none: <reason>` or `M<n>:` lines naming a leaf whose check runs the prompt-review checker. On success it prints `approved: <absolute path>` per leaf and the line `my-code-plan: plan OK`. The checker cannot judge completeness, necessity, grounds, or whether every computation has its row and the candidates are the known ones; step 2 does. In Claude Code the hook `~/.claude/hooks/plan-source-gate.py` also blocks running the checker while a web URL the survey cites appears in no tool result or user message of the session, since a URL written from memory passes the text check. `bin/test_check_plan.py` pins the algorithm-table, survey, precedent, and model-call prompt checks; run it after changing the checker.

## Report

When reporting a plan, show the survey and the tree from depth 0 down with the algorithm table, mark which depths are settled, and name the leaves still unedited. When a node changed after a problem, say which node it was, why it was the highest cause, and which nodes under it were rewritten.
