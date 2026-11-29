---
name: explain
description: Explain a system, a change, or a procedure with one hand-positioned SVG figure, then talk on top of it. Use when the user asks to explain something and a figure would carry more than prose (설명해, 그림으로 설명, 구조 설명, how does X work), or after a design or debugging session that needs its structure communicated. Do not use for data charts (ztd-charts) or for PR change visuals (~/.agents/skills/pr-visual/SKILL.md).
metadata:
  version: "0.1.0"
---

# explain

An explanation is a figure first and prose second. Draw the frame with hand-positioned SVG, present it, and then explain on top of it, sentence by sentence, pointing at what the figure shows. The user's words (2026-11-29): "svg로 그림"; build the explanation on one drawn figure.

## Contract

| Element | Rule |
| --- | --- |
| Figure | One flat frame. Hand-positioned SVG with explicit coordinates and paths. No automatic layout engine (Mermaid, Graphviz, d2). |
| Source of truth | A JSON data file defines nodes, edges, and loops; the drawing code and the SVG carry no structure of their own. |
| Content | The actual objects of the system under explanation: files, functions, stages, state fields, and real values taken from the repository, logs, or command output. |
| Prose | After the figure, three to six short paragraphs or a table. Every sentence either points at a figure element or states a fact the figure cannot hold. |
| Interactive | Selecting a node opens its contract (session, artifact, judgment, count) and dims unrelated edges; branch filters exist when the figure has branches. |

## Procedure

1. Fix the question the figure answers in one sentence, and the audience's starting knowledge.
2. Collect the actual elements: read the code that computes positions, the stage list, the log of a real run. Copy values and paths from the output, never from memory.
3. Write the data file (schema in `references/figure-schema.md`, skeleton in `references/example-figure.json`): nodes with id, kind, label, contract, and box; edges with from, to, kind, label; loops with kind and path. Data first, drawing second.
4. Run the criteria checker. It is data-driven: `references/criteria.json` holds the checks and each row names either an automatic check (`check` is `auto:<id>`) or a manual one (`manual:<id>`). Run:

   ```bash
   python3 ~/.agents/skills/explain/bin/check-figure.py figure.json --criteria my-criteria.json --png figure.png --svg figure.svg
   ```

   Fix every `fail`. State the evidence for every `manual` row in the delivery message, or say which one you did not check. A rendered figure that was never inspected is not delivered.
5. Draw the SVG at absolute coordinates from the data file: edges behind nodes, 1px lines, curves without crossings, one dashed return path, loops by kind (judgment above, rework below and dashed, coordination in a side band).
6. Render to PNG at the delivery width, read the PNG, and check overlaps, clipping, and label size at that width. If the figure is going into a GitHub body, inspect it at about 900px too.
7. Present the figure first, then the prose. Number the figure elements in the prose ("③ gate") instead of describing the layout.

## Extending the criteria

The checks are not prose to be reread; they are rows in a file. To verify something new:

1. Add a row to `references/criteria.json`: `id`, `check`, `severity` (`block` or `warn`), `description`, `evidence` (how the session proves it).
2. For an automatic check, implement it in `bin/check-figure.py`: write a function and register it in `CHECKS` under the same id the row names after `auto:`. The checker exits 2 when a row names an automatic check that does not exist, so a criterion cannot pass by being unimplemented.
3. For a judgment check, name it `manual:<id>` and require the evidence string in the report.
4. A repository that needs its own rules passes them without touching the skill:

   ```bash
   python3 ~/.agents/skills/explain/bin/check-figure.py figure.json --criteria my-criteria.json
   ```

   Rows with the same `id` replace the bundled row; new ids are added in file order.

This is the point of the criterion layer: the user adds what must be verified ("검증하려는 '기준'을 추가해서 확장할 수 있어야돼", 2026-11-29) without rewriting the procedure.

## Figure rules

- Light theme: background `#f6f7f9`, panel `#ffffff`, text `#1d2430`, accent `#2f5bd3`; IBM Plex Sans KR for prose, IBM Plex Mono for identifiers.
- Flows run left to right and top to bottom. Shape carries meaning: stadium for start/end, diamond for a judgment, rect for an action, parallelogram for an artifact, color for the result class (confirmed, rejected, rework).
- Contract on every node: which session or function runs it, which artifact it writes, which judgment it makes, how many times it runs.
- No title, subtitle, or explanatory sentence inside the figure; captions and numbering live in the prose.
- Korean labels with `word-break: keep-all`; keep identifiers in their original spelling.
- Do not convey meaning by color alone: repeat it in the label or the shape.

## Files

| Path | Role |
| --- | --- |
| `references/figure-schema.md` | Field-level schema of the figure data file. |
| `references/criteria.json` | The bundled criteria rows. |
| `references/example-figure.json` | A valid skeleton to copy. |
| `bin/check-figure.py` | Loads the data file, runs the criteria, renders and measures the PNG. |

The wider visual rules (theme tokens, interaction, render verification) live in `~/.agents/skills/visuals/SKILL.md`; this skill narrows them to the explain-with-one-SVG case.
