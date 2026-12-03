---
name: issue
description: "Post an issue. Write the title as a noun phrase that names the problem the body's `문제` item states, which is the problem the user set in the conversation when they set one, not its cause or solution, and write the body as one bullet line per item, each labeled with its item name like `- **문제:**`, holding only those of the problem, the cause or presumption, the goal, and the plan that are needed, with the detailed explanation placed at the bottom of the body. Before writing, investigate whether it duplicates, conflicts with, or is a parent or sub-issue of other issues and the work on them, and record the relations found, as GitHub's native relationship where it has one and in the body's reference line otherwise. Always apply the sucks skill to Korean prose. Use when the user calls /issue or instructs to post an issue (이슈를 올리라고 지시할 때)."
metadata:
  author: hrlee
  version: "1.15.0"
  domain: workflow
  triggers: 이슈, issue, 이슈 올려, 이슈 생성, gh issue create
  role: guardian
  scope: output
  output-format: action
---

# Issue

The author rereads the relevant global rules and project rules and confirms the scope of application.

## Prerequisite

Call `sucks` first with the Skill tool. Apply its rules to all Korean prose in the body.

## Relation to other work

Before writing the body, investigate how the new issue relates to the work already promised in the repository, and write the result into the issue. An issue that duplicates, overlaps, or contradicts promised work splits one problem across two promises or makes two promises that cannot both be kept, and the collaborators who pick them up do the same work twice or undo each other's changes. The user's words (2026-11-18), given as a general instruction for writing issues: "저장소에 이슈를 쓸 때, 그 이슈가 다른 이슈에 대한 작업과 충돌하는지, 중복인지, 하위인지, 상위인지 똑바로 조사하고 적도록 해줘".

Promised work is every issue of the repository, open and closed, and the work on them: open PRs, and the branches those PRs come from. Search it as follows, and keep the queries and the numbers you read for the record below.

1. Collect search terms from the draft itself: the error name, the module, function, table, or config key it touches, the symptom words, and the terms of its goal. One term is not a search; use each.
2. Search issues with `gh issue list --state all --limit 100 --search "<term>"` and open PRs with `gh pr list --state open --search "<term>"`, for each term. For an open PR, also read the paths it changes with `gh pr diff <number> --name-only`, because a PR whose title shares no word with the draft can still change the same code.
3. Read the body and the comments of every candidate with `gh issue view <number> --comments`, not only its title, and read the parent and sub-issues it already has. A title match decides nothing, and a later comment often narrows or widens the scope the body states.

Judge each candidate as exactly one of the relations below, by comparing its problem, goal, and scope with the draft's. When a candidate fits none, it is unrelated and is left out.

| Relation | Definition | What to do |
| --- | --- | --- |
| 중복 (duplicate) | The candidate already promises to solve the same problem with a goal that covers the draft's goal. | Do not create the issue. Report the existing issue to the user, and when the investigation found evidence that issue lacks, draft a comment for it instead; a comment is posted only within the approval for the work, as any remote action. |
| 상위 (parent) | The draft's goal is part of the candidate's goal, so solving the draft solves a part of the candidate. | Create the draft as a sub-issue with `gh issue create --parent <number>`. |
| 하위 (sub-issue) | The candidate's goal is part of the draft's goal. | Create the draft, then attach the candidate with `gh issue edit <new number> --add-sub-issue <number>`. When the candidate already has another parent, report it to the user instead of moving it. |
| 충돌 (conflict) | The draft and the candidate, or the work on it, cannot both be carried out as written: they set the same contract, behavior, or code to incompatible states, or one's goal undoes the other's. | Write the conflict into the body and bring it to the user before creating, because which promise holds is the user's decision; when the conflict is only an order of work, where one must land before the other, mark it with `gh issue create --blocked-by <number>` or `--blocking <number>` instead. |

Write the result into the issue. A relation GitHub holds natively, 상위, 하위, and an order of work marked as blocked-by or blocking, is set only as the native relationship, as the table says, and is not repeated in the body: GitHub shows a sub-issue in the parent's sub-issue list and the parent on the sub-issue, and a dependency as the blocked icon, so the same relation written as text duplicates what GitHub shows and drifts from it when either one is changed. The user's words (2026-12-03), on a body whose reference line repeated a native sub-issue as `하위: #523`: "본문에 하위 이슈를 왜 적어? 중복 정보잖아." A relation with no native form goes into the reference line at the top of the body, one reference per issue or PR with its relation in Korean, such as `충돌: #34 (같은 설정 키를 다른 의미로 바꾼다)`, or as `Refs #12` for a related issue or PR. When no relation is found, the body says nothing about it. Report to the user, in one line per candidate read, the relation judged and the grounds in the candidate's own words; when nothing is related, report the search terms and the number of issues and PRs read, so the user can see how wide the search was. Right after creating, reread the native relationships with `gh issue view <new number> --json parent,subIssues,blockedBy,blocking` and set any that is missing.

The GitHub sources of these features, checked 2026-11-18: sub-issues, "You can add sub-issues to an issue to break down larger pieces of work into tasks" (https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/adding-sub-issues); dependencies, "Issue dependencies let you define issues that are blocked by, or blocking, other work" and "use the `--blocked-by` and `--blocking` flags on `gh issue create`" (https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-issue-dependencies); and the `--parent`, `--add-sub-issue`, `--add-blocked-by`, and `--add-blocking` flags of `gh issue create` and `gh issue edit` in their `--help` (gh 2.104.0). Check the installed `gh` with `--help` before using a flag.

## Metadata

Before creating, look up the repository rules and the actual choices on GitHub. Check `.github/ISSUE_TEMPLATE/`, `CONTRIBUTING`, the repository's `AGENTS.md`, and recent issues of the same kind, and confirm valid values with `gh label list`, `gh api`, `gh project list`, `gh project field-list`, and so on.

Make all of the items below into an internal checklist and judge each as `값` (a value), `해당 없음` (not applicable), or `사용자 확인 필요` (user confirmation needed).

- Labels
- Issue type
- Assignee
- Milestone
- Whether to include in a Project
- The editable fields of the Project

Use evidence in this order: an explicit request, the defaults of the issue form, repository rules, recent issues of the same kind. If the value to apply is not uniquely determined, ask the user before creating. Do not invent user or team ownership, release schedules, or priorities without evidence. Exclude computed fields and read-only fields from editing. For an issue being worked on, check the assignee the moment work starts, and add the user's account without removing the existing assignee.

Values that `gh issue create` supports, `--label`, `--assignee`, `--milestone`, and `--project`, are passed together at creation. Set the Issue type with the GraphQL `updateIssueIssueType` after looking up the available type IDs in the organization repository. Set Project fields by adding the issue to the Project and then running `gh project item-edit` with the item ID from the `gh project item-list` result and the field ID from the `gh project field-list` result. Choose the actual arguments from the `--help` of the installed `gh` version.

Right after creation, reread the general metadata with `gh issue view --json id,url,labels,assignees,milestone,projectItems`, the Issue type with GraphQL, and the Project fields with `gh project item-list`. Compare the pre-creation checklist with the actual values, correct any omission immediately, and look it up again. Do not silently drop a value that could not be set because of missing permission or `project` scope; report which item remains.

## Reader

The reader is a developer who works together in this repository. Write in the vocabulary they know and include only the minimum context needed to understand. Use domain knowledge and technical terms that already exist in this repository as they are, without explaining them. Respect the project's own rules (CONTRIBUTING, README, the repository's AGENTS.md, the existing issue and PR formats) above all. If a project rule and this skill's instructions conflict, follow the project rule.

The reader is not the user, not the user's agent, and not the session that is writing. A fellow developer who has not seen this conversation or the work record reads only the issue title and body and understands it. Do not use names that only the author, the user, or the agent session knows. Examples are the output file names of an experiment run, evaluation set labels (like `A 6,211쌍`), configuration labels (like `route-1500`), ledger seq, session ids, internal file names, and round names. Every proper noun, abbreviation, named number, metric, threshold, and method in the body must satisfy one of two conditions. One is that it already exists where a fellow developer can see it (the code and documents of this repository, a linked issue, a linked public source). The other is that the body explains it in plain words and states its source. The sentence above that says not to explain domain terms that already exist in this repository applies only to names that satisfy this condition.

Write in the order of title, body, and details, and finish with the pre-posting check.

## Title

The title is the name of the problem that the body's `문제` item states: the observed phenomenon, or the requirement for a request, and, when the user set the problem in the conversation, that problem, as the section on issues written on the user's behalf says. It is not the cause and not the solution; those are the `원인` or `추정` and the `계획` items. So write the `문제` line first and derive the title from it: turn that line into a noun phrase, keeping what it says. A title that joins the symptom and the cause into one phrase, or that names only the cause or the fix, names something other than the problem, and a collaborator who meets the symptom cannot find the issue by it.

When the title must change, after the user's or a reviewer's criticism or an anti-slop finding, start again from the `문제` line, not from the previous title: reread that line, check it still states the problem, and derive the title from it again. Rewording the previous title, or swapping only the word a checker flagged, keeps the wrong focus.

The case (2026-11-18, enterprise-memory #1518), whose `문제` line said that the quality traversal verdict differs between runs of the same code:

| Title | What went wrong |
| --- | --- |
| `같은 코드에서 갈리는 quality traversal 판정과 검색 최종 순위의 동점` | joined the symptom and the cause with `과` |
| `검색 순위의 동점을 적재 순서에 따라 달라지는 id 로 가르는 문제` | named only the cause, and wrongly: the ranking sorts by score and the id only orders ties |
| `검색 순위의 동점을 적재 순서에 따라 달라지는 id 로 정렬하는 문제` | swapped only the word anti-slop flagged |
| `같은 코드에서 달라지는 quality traversal 판정` | the `문제` line as a noun phrase; the user accepted it |

The user's words on the way: "제목 다시써라", "똑바로 안하냐?", "제목이 저게 맞냐고", "왜 자꾸 초점을 못 맞추지?", and then "이슈 스킬 및 훅에 이거 막으라고 해라. 너 이슈 스킬 썼어?"

Write the title as a noun phrase whose last word is a noun. Do not put in a sentence-final ending (`~다`, `~습니다`), a nominalizing ending (`~함`, `~음`, `~하기`), or punctuation. Keep an identifier that distinguishes it from other issues in the same repository (an error name, an exit code, the target module).

When turning a sentence into a noun phrase, keep the object and change the predicate into the noun of that action.

| Sentence | Noun phrase |
| --- | --- |
| `20000건 동시 insert 시 벡터 인덱스 서버가 죽는다` | `동시 Insert 시 Segfault (Crash 30) 발생` |
| `git 저장소가 아닌 경로에서 scan 을 실행하면 git 원문 에러가 노출된다` | `git 저장소 밖 scan 의 git 원문 에러 노출` |
| `검색 응답에 키워드 점수를 추가하기` | `검색 응답의 키워드 점수 추가` |

If the repository requires a title prefix, keep that format and write the rest as a noun phrase.

## Body

Fill in the template below. One item is one bullet line, and that line ends in one sentence. Write the item name in bold like `**문제:**` so it shows which item it is. Use no bold other than the item names, and do not put in a `#` heading line.

```
- **문제:** 
- **원인:** 
- **목표:** 
- **계획:** 
```

Keep only the needed items, in this order, and delete the other lines. Do not repeat in the sentence what the item name already says. Do not end the `추정` item with `추정한다`, nor the `목표` item with `목표로 한다`. Do not split one content across two items. Do not stretch one item into two lines.

If you reference another issue or PR (`Refs #12`, a conflict the relation investigation found, a related PR, and so on), put that reference line at the very top of the body, leave a blank line, and then write the items. A parent, a sub-issue, or a blocked-by or blocking issue is set as the native relationship and is not written there.

| Item | What to write | When to use |
| --- | --- | --- |
| 문제 (problem) | The observed phenomenon; when the user set the problem in the conversation, the phenomenon the user pointed at, in the user's terms | Always |
| 원인 (cause) | The confirmed cause | When the cause has been confirmed |
| 추정 (presumption) | A candidate cause | When the cause has not been confirmed. Do not use it when a cause is written |
| 목표 (goal) | The state to achieve by resolving the issue | When it is not self-evident from the problem sentence |
| 계획 (plan) | A direction of work that can be started right away | When the cause has been confirmed |

Do not use checkboxes (`- [ ]`). The body is the place to explain the issue, not to track progress. If it must be split into subtasks, write them at the bottom of the body.

When the cause has not been confirmed:

```
- **문제:** 20000건을 동시에 insert 하면 벡터 인덱스 서버가 종료 코드를 남기지 않고 종료된다
- **추정:** 세그먼트 병합 경로가 인덱스 락을 획득하지 않는다
- **목표:** 인덱스 서버가 20000건 동시 insert 를 종료 없이 처리한다
```

When the cause has been confirmed:

```
- **문제:** 20000건을 동시에 insert 하면 벡터 인덱스 서버가 종료 코드를 남기지 않고 종료된다
- **원인:** 세그먼트 병합 경로가 인덱스 락을 획득하지 않아 병합 중인 세그먼트를 다른 스레드가 해제한다
- **계획:** 병합 진입부에서 인덱스 락을 획득하고 동시 insert 재현 테스트를 회귀 테스트로 추가한다
```

## Details

End each item of the body in one line. Put everything that does not fit in one line at the bottom of the body: reproduction steps, logs, the course of the investigation, the grounds for a presumption, causes that were examined and ruled out, and the detailed steps of the plan. Leave a blank line so it is distinct from the bullet summary, and continue writing. Do not split the details into comments; put all of them in the single body. When the whole body runs over 50 lines, fold every heading of the details into a `<details>` block whose `<summary>` holds the heading as `<summary><h3>제목</h3></summary>`, never as plain text, leave the item bullets at the top unfolded, and separate consecutive `<details>` blocks with one blank line and no `---` line. A summary that sits under no heading at the top of the text stays unfolded. Never write a `---` line in an issue body: bare headings of a text that is not folded are separated by one blank line only, and a `---` right under a paragraph turns that paragraph into a heading on GitHub (seen through the GitHub Markdown API on 2026-11-16). The user's words (2026-11-16), given as a general instruction: "앞으로 깃허브에 적는 모든 글은 anti-slop으로 검수하고 올리며, 텍스트가 50 줄이 넘어가면 모든 제목을 details로 접어라." Its last sentence, which asked for one separator line between headings, was withdrawn (2026-11-25) for every Markdown text: "md를 작성할때 제목 사이를 구분선으로 구분하지 마. md 안에 details를 넣을때 특히."; (2026-11-24), after a lead kept writing `---` lines into issue and PR bodies: "이슈 pr 본문에 --- 쓰지 마라 자꾸"; and (2026-11-17), shown a PR body whose `<details>` sections had plain-text summaries with a `---` line between each: "깃허브 원격 문서 작성할때 detail 태그 사이에 --- 구분선 그냥 없애자" and "이런 식으로 헤더 속성 없는 디테일 태그는 이상하잖아. 지금 제목이 명백히 들어가야 하는 수준의 내용이 그냥 본문 일부를 접어둔것처럼 되잖아. 구분선빼는거랑 헤더 누락하지 않게 주의하는 것 명시해".

## Issues written on the user's behalf

When the user entrusts the writing of an issue, write in the body only the requirements the user stated or decided (the problem, goal, scope, conditions). Design such as tool choice, implementation location, kind of test, scoring metric, and execution procedure is the assignee's to decide, so do not write it, and write the `계획` item only when the user decided the method. If the user stated a general principle, do not narrow it down to a concrete case you happen to know. Do not delete what was investigated on the way to the issue about its problem (tools, evidence, the relevant points of the current code); put it in a `참고` section at the bottom of the body so the assignee can choose.

The problem the user stated is not only the sentence that asks for the issue. Before writing the `문제` line, read the conversation that led to the request and find where the user set the problem: the words of the request itself (such as "정상화"), the user's corrections of your earlier conclusions, questions that ask for a definition or a principle and the answer the conversation reached from them, and principles the user stated. The `문제` line, and the title derived from it, state that problem in the user's terms, and the `목표` states the state the user asked for. Your own investigation path, the symptom you met first and the code-level cause you traced, is evidence for that problem and goes in the details under it; it does not replace the user's problem in the `문제` line, and a `원인` line holds only a cause of that problem. When nothing the user said sets the problem, the `문제` is the observed phenomenon as the body section says. A finding about another problem, such as another defect, a mismatch between a document and the code, or an open contract question met on the way, does not go into the body, `참고` included, because it blurs what the issue asks for; report it to the user as a candidate for a separate issue.

The case (2026-12-01, enterprise-memory #1822). Asked `엔드투엔드 테스트가 origin main에서 실패하는지 보고 원인 분석해`, a session reported a cause twice and was corrected (`제대로 파악해라`), until the user asked `E2e 테스트라는 용어의 정의가 뭐냐고` and the session's answer concluded that the tests check internal task composition rather than what a user observes through the interface. The user then said `E2e테스트 정상화 이슈 만들어`. The session titled the issue `main post-merge 의 tests/e2e 시험 8건 실패`, wrote the CI symptom it had met first as the `문제` and #1776's internal change as the `원인`, and added a product-behaviour probe, an open resume contract, and a `docs/API.md` mismatch to the details and `참고`. The user: `초점이 흐릿하다. 이슈 다시 적어래.` and `내가 말한게 우습냐?`. The rewrite, titled `내부 구현을 검사하는 tests/e2e 시험`, stated the problem the conversation had set (the tests check internal task composition, a storage API, and core functions instead of requesting through the user's interface, so #1776's internal change failed 8 of them), kept the failures as its evidence, and dropped the side findings; the user then said `앞으로 이렇게 안하도록 고쳐.`

## Issues for anti-slop malfunctions

When anti-slop flags a normal usage or its replacement suggestion is ungrammatical, do not just reword the text to get it through; leave an issue in the `graphai-repository/anti-slop` repository. Writing this issue is a standing instruction from the user, so it is an exception to the global instruction that an issue is made only when the user says so. Reproduce with the minimal input, and write the intended rule and the malfunction separately. Use the label `bug` and the Issue type `Bug`, and if it is the same class as an earlier closed issue, link it with `Refs #number`.

## Decision record

When the user decides a design or scope, do not leave the decision only in the conversation; also leave it as a comment on the linked issue. If the decision changes the design or the completion condition in the body, fix the body as well.

## Pre-posting check

Read only the title and body and check the following; item 4 also reads the conversation that led to the request. If any one is off, write it again.

1. The last word of the title is a noun, the title names the problem the `문제` item states (not its cause or solution), and it is distinct from other issues.
2. Each item is one bullet line and one sentence, and the same statement is not split across two items.
3. The `문제` item describes the observed phenomenon, not a solution or a cause.
4. Before posting an issue written on the user's behalf, write down the user's sentences that set its problem (the request and the corrections, questions, and principles before it), and check the title and the `문제` line against them: they state that problem in its terms, not the path of your investigation. If no sentence of the user sets the problem, write that down instead. The body holds no finding about another problem, `참고` included. The report to the user after posting quotes those sentences, or says that none set the problem, and lists the findings left out as candidates for separate issues.
5. There is no AI signature, no Generated with phrase, and no agent session URL.
6. Every relation the relation investigation found is recorded once: 상위, 하위, blocked-by, and blocking as the native relationship and not in the body, and every other relation in the reference line with its relation word; a duplicate was not drafted as a new issue, and a conflict was brought to the user before creating.
7. List every proper noun, abbreviation, and named number, metric, threshold, and method in the body, and look each one up with `git grep` in this repository and in the bodies of the linked issues. For a name that is not found, explain it in plain words in the body and state its source, or replace it with the explained wording. If you cannot tell whether a name is one I attached in this work or one a fellow developer can see, treat it as a name I attached.
8. anti-slop finds nothing in the title and body: read the latest `rules/rules.yaml` and `rules/vocabulary/ko.yaml` of `graphai-repository/anti-slop` with `gh api` and compare, or run the checker as `~/.agents/skills/pr/references/anti-slop-preflight.md` describes. The checker exits 0 even when it reports findings, so judge by its output being empty, and run it as its own step before the post, never chained to it with `&&`. Where the repository runs the anti-slop workflow, also read its bot result after posting.

```bash
gh issue create --title "<명사구 제목>" --body-file body.md
```

Pass the body as a file. An inline string breaks across multiple lines. After posting, reread the title with `gh issue view --json title` to confirm, and if it is a sentence, fix it with `gh issue edit --title`.
