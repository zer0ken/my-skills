---
name: explain
description: Explain a system, a change, or a procedure with one hand-positioned SVG figure whose form is chosen from the question (the example data with the stages on it for what a process does to data, a flowchart only for control flow, a structure or sequence diagram) and whose composition follows the structure of the thing explained, then talk on top of it. Use when the user asks to explain something and a figure would carry more than prose (설명해, 그림으로 설명, 그려줘, 도식화, 구조 설명, how does X work), or after a design or debugging session that needs its structure communicated. Do not use for data charts (ztd-charts) or for PR change visuals (~/.agents/skills/pr-visual/SKILL.md).
metadata:
  version: "0.3.0"
---

# explain

An explanation is a figure first and prose second. Choose the figure's form from the question, draw it with hand-positioned SVG, present it, and then explain on top of it, sentence by sentence, pointing at what the figure shows. The user's words (2026-11-29): "svg로 그림"; build the explanation on one drawn figure.

## Contract

| Element | Rule |
| --- | --- |
| Form | Chosen from the question in procedure step 2. No form is the default; a flowchart is one form among several. |
| Figure | One frame. Hand-positioned SVG with explicit coordinates and paths. No automatic layout engine (Mermaid, Graphviz, d2). A panels figure is one frame of small multiples. |
| Composition | Placement follows the structure of the thing explained, such as the path its data takes. A reference figure supplies visual vocabulary only, never the composition. |
| Source of truth | A JSON data file in the schema of the chosen form; the drawing code and the SVG carry no structure of their own. |
| Content | The actual objects of the system under explanation: files, functions, stages, state fields, records, and real values taken from the repository, logs, or command output. |
| Prose | After the figure, three to six short paragraphs or a table. Every sentence either points at a figure element or states a fact the figure cannot hold. |
| Interactive | Selecting an element opens its contract or change note. A flow dims unrelated edges and offers branch filters when it branches; panels highlight the same element in every panel. A figure that numbers stages on one shared picture has step controls (all, each stage, previous and next) that keep one stage's elements and dim the rest; the user's words for the search figure (2026-12-04): "단계별로 하이라이트하는 기능 추가해 문서에". |

## Choosing the form

Asked to draw the current search method so the user could understand it, a session followed this skill's flowchart-only schema and drew a row of stage boxes, though the user had pointed at a figure that draws the data graph itself. The user's words (2026-12-04): "야 순서도 그만 그리고 도식화를 하라고", "순서도가 필요할 때가 있고 아닐 때가 있는데", and "적절한 형식을 고르도록 해야지 왜 맨날 순서도를 그려?".

The form follows what the question asks about, not what the system contains. A system with stages does not make a flowchart: "how does search work", asked by someone who wants to understand it, asks what each stage does to the data, and its answer is a picture of example data with the stages on it.

| The question asks | Form | What the figure shows |
| --- | --- | --- |
| What a process, algorithm, or pipeline does to data, when the stages read, walk, or score the same data without changing which data exist (검색 과정, 순위 계산) | `overlay` (other) | One small example data set from the real system drawn once, placed along the path the data takes (for example, inputs → the shared data → the result), with each stage numbered on the elements it touches and `steps[]` driving the step controls. |
| What a process does to data, when stages change which data exist, so one picture cannot hold every state (적재 과정, 병합, 관계 생성) | `panels` | The same example data drawn in each panel, one panel per stage, each highlighting what that stage adds, removes, merges, scores, or emphasizes. |
| Who or what acts next: order with branches, retries, failure paths, rounds (어디로 가는가, 언제 다시 도는가) | `flow` | Stages as shaped nodes, edges, and loops. |
| What parts exist and how they relate: ownership, dependency, layers, data model | `structure` (other) | Components or tables placed by layer, with labeled relations. |
| Who calls whom in what order across processes or services | `sequence` (other) | Participant lanes and ordered messages. |
| How options compare on the same attributes | no figure | A table in the prose. |
| A quantity over time or categories | no figure here | A data chart with ztd-charts (`~/.agents/skills/visuals/SKILL.md`). |

When a question has two parts, such as what a pipeline does and where it can fail, draw the form of the part the user asked about, and give the other part in prose or a second figure only when asked. When no row fits, name the form the field uses for that question and write it as an other form. State the chosen form, the row it matched, and why a flowchart does or does not answer the question in the delivery message (`form.fits-question`).

A reference figure the user points at supplies style, not composition. Take its visual vocabulary: the shapes it gives each data type, the line styles it gives each relation kind, how it dims and highlights, its palette and label sizes. Do not take its panel count, grid, or placement; lay the figure out from the structure of the thing explained and the row above, and say in the delivery message what came from the reference and what the placement follows (`form.composition`). The case (2026-12-04): a session redrew the search figure as six panels in the reference's 3×2 grid, and the user said "그림 스타일을 참고해. 3행 2열 배치 이런 틀을 참고하는게 아니라." and "그림과 배치를 왜 구분을 못하지?"; the accepted figure kept the reference's vocabulary and placed indexes on the left, one shared graph with the numbered steps in the middle, and the ranking and answer on the right.

## Procedure

1. Fix the question the figure answers in one sentence, and the audience's starting knowledge.
2. Choose the form with the table above, and write it with its reason as `form` and `form_reason` in the data file.
3. Collect the actual elements: read the code that computes positions, the stage list, the log of a real run. For overlay and panels, pick one small real example (a record set, a test fixture, a few documents from a run) that every stage visibly touches. Copy values and paths from the output, never from memory.
4. Write the data file in the schema of the form (`references/figure-schema.md`), starting from `references/examples/<form>.json`. Data first, drawing second.
5. Run the criteria checker. It is data-driven: `references/criteria.json` holds the checks, each row names either an automatic check (`check` is `auto:<id>`) or a manual one (`manual:<id>`), and a row's `forms` limits it to those forms. Run:

   ```bash
   python3 ~/.agents/skills/explain/bin/check-figure.py figure.json --criteria my-criteria.json --png figure.png --svg figure.svg
   ```

   Fix every `fail`. State the evidence for every `manual` row in the delivery message, or say which one you did not check. A rendered figure that was never inspected is not delivered.
6. Draw the SVG at absolute coordinates from the data file, following the drawing rules of the form below.
7. Render to PNG at the delivery width, read the PNG, and check overlaps, clipping, and label size at that width. If the figure is going into a GitHub body, inspect it at about 900px too.
8. Present the figure first, then the prose. Number the figure elements in the prose ("③ gate", "② 관계 확장") instead of describing the layout.

## Extending the criteria

The checks are not prose to be reread; they are rows in a file. To verify something new:

1. Add a row to `references/criteria.json`: `id`, `check`, `severity` (`block` or `warn`), `description`, `evidence` (how the session proves it), and `forms` when the row holds only for some forms (`flow`, `panels`, `other`); a row without `forms` applies to every form.
2. For an automatic check, implement it in `bin/check-figure.py`: write a function and register it in `CHECKS` under the same id the row names after `auto:`. The checker exits 2 when a row names an automatic check that does not exist, so a criterion cannot pass by being unimplemented.
3. For a judgment check, name it `manual:<id>` and require the evidence string in the report.
4. A repository that needs its own rules passes them without touching the skill:

   ```bash
   python3 ~/.agents/skills/explain/bin/check-figure.py figure.json --criteria my-criteria.json
   ```

   Rows with the same `id` replace the bundled row; new ids are added in file order.
5. After changing the checker or the bundled rows, run `python3 -I ~/.agents/skills/explain/bin/test_check_figure.py`.

This is the point of the criterion layer: the user adds what must be verified ("검증하려는 '기준'을 추가해서 확장할 수 있어야돼", 2026-11-29) without rewriting the procedure.

## Figure rules

Every form:

- Light theme: background `#f6f7f9`, panel `#ffffff`, text `#1d2430`, accent `#2f5bd3`; IBM Plex Sans KR for prose, IBM Plex Mono for identifiers.
- No figure title, subtitle, or explanatory paragraph inside the figure; captions and numbering live in the prose. Short labels are allowed: stage labels on panels and one short change note next to a changed element.
- Korean labels with `word-break: keep-all`; keep identifiers in their original spelling.
- Do not convey meaning by color alone: repeat it in the label or the shape.

`flow`:

- Flows run left to right and top to bottom. Shape carries meaning: stadium for start/end, diamond for a judgment, rect for an action, parallelogram for an artifact, color for the result class (confirmed, rejected, rework).
- Edges behind nodes, 1px lines, curves without crossings, one dashed return path, loops by kind (judgment above, rework below and dashed, coordination in a side band).
- Contract on every node: which session or function runs it, which artifact it writes, which judgment it makes, how many times it runs.

`panels`:

- Every panel draws all elements and links at the same panel coordinates; an element not yet present in a stage is drawn faint or left out, never moved.
- Unchanged elements are faint; the targets of the panel's changes are drawn in the accent, with the change kind visible in the shape or label (a new element outlined, a removed one struck through, a merge drawn as two outlines joined, a score as a value badge).
- Panels read left to right, then top to bottom; arrows between panels show only their order. Group panels into labeled rows when the stages fall into phases.
- Each element's shape follows the data's own types (a document icon for a document, a rounded box for an information node, a tag for an entity), with one legend in the prose or a corner of the first panel.

`overlay`:

- Draw each element of the example data once. What feeds the data (a query, indexes) and what comes out (a ranking, an answer) sit before and after it along the data's path.
- Number each stage (①, ②, …) on the elements and edges it touches, in the order of `steps[]`; the step controls of the Contract keep one stage and dim the rest.
- Element shapes follow the data's own types, as in panels.

## Files

| Path | Role |
| --- | --- |
| `references/figure-schema.md` | Field-level schema of the figure data file, per form. |
| `references/criteria.json` | The bundled criteria rows. |
| `references/examples/flow.json` | A valid flow skeleton to copy. |
| `references/examples/panels.json` | A valid panels skeleton to copy. An overlay starts from the other-form schema with `steps[]`. |
| `bin/check-figure.py` | Loads the data file, runs the criteria that apply to its form, renders and measures the PNG. |
| `bin/test_check_figure.py` | Pins the form handling of the checker. |

The wider visual rules (theme tokens, interaction, render verification) live in `~/.agents/skills/visuals/SKILL.md`; this skill narrows them to the explain-with-one-SVG case.
