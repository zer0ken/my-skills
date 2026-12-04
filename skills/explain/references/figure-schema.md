# Figure data schema

The figure is drawn from this file and nothing else. Coordinates are SVG user units; the canvas origin is the top-left corner. Every file carries the common fields, and the rest of the file follows the schema of its `form`. Copy the skeleton of the chosen form from `references/examples/<form>.json`.

## Common fields

| Field | Rule |
| --- | --- |
| `question` | Non-empty. The question the figure answers; it is not drawn inside the figure. |
| `form` | Non-empty. The form chosen in procedure step 2: `flow`, `panels`, or another name such as `structure` or `sequence`. A file without it is rejected (exit 2); there is no default form. |
| `form_reason` | Non-empty. One sentence that ties the form to the question, for example: "the question asks what each stage does to the data, not who acts next". |
| `canvas` | Positive `width` and `height`. |
| `title` | Not allowed; captions live in the prose. |

The SVG carries `data-node="<id>"` (or `id="node-<id>"`) on each node, element, and link group, and `data-panel="<id>"` on each panel group, so the render check can prove every planned item was drawn and selection can bind an item to its contract without parsing labels.

## `flow`: control flow

```json
{
  "question": "Where does a finding go between the item session and the posted review?",
  "form": "flow",
  "form_reason": "The question asks where a finding goes next and when a round repeats.",
  "canvas": {"width": 1200, "height": 900},
  "nodes": [
    {"id": "gate", "kind": "process", "label": "gate · 독립 검증",
     "contract": "fresh session per finding; writes verdicts/<id>.json; judge; once per round",
     "x": 420, "y": 300, "w": 220, "h": 84}
  ],
  "edges": [{"from": "items", "to": "gate", "kind": "flow", "label": ""}],
  "loops": [{"kind": "rework", "path": ["gate", "items", "gate"], "label": "재검증 라운드"}]
}
```

| Field | Rule |
| --- | --- |
| `nodes[].id` | Unique, matches `[A-Za-z0-9_-]+`. |
| `nodes[].kind` | `process`, `decision`, `io`, `verify`, `drop`, or `term`. |
| `nodes[].label` | Short Korean label; identifiers keep their spelling. |
| `nodes[].contract` | What runs the node, which artifact it writes, which judgment it makes, how many times it runs. |
| `nodes[].x/y/w/h` | Box in canvas units inside the canvas; `w` and `h` positive. |
| `edges[].from/to` | Existing node ids. |
| `edges[].kind` | `flow`, `return`, `rework`, or `join`. At most one `return`. |
| `edges[].label` | Required on every outgoing edge of a decision node. |
| `loops[].kind` | `judgment` (above the flow), `rework` (below, dashed), or `coordination` (side band). |
| `loops[].path` | Two or more existing node ids. |

## `panels`: one example data set, one panel per stage

The same small example data set is drawn in every panel at the same positions, and each panel shows what one stage does to it (small multiples). Element coordinates are relative to the panel's top-left corner, so the layout is identical in every panel by construction.

```json
{
  "question": "What does loading one batch of documents do to the graph, stage by stage?",
  "form": "panels",
  "form_reason": "Each stage changes which data exist, so one picture cannot hold every state.",
  "canvas": {"width": 1690, "height": 380},
  "elements": [{"id": "i1", "kind": "information", "label": "HBM 매출 증가", "x": 40, "y": 110, "w": 150, "h": 36}],
  "links": [{"id": "l1", "from": "i1", "to": "i2", "kind": "relation", "label": "0.45"}],
  "panels": [
    {"id": "extract", "label": "① 정보 추출", "x": 0, "y": 0, "w": 400, "h": 360,
     "changes": [{"target": "i1", "change": "add", "note": "문장에서 추출"}]}
  ]
}
```

| Field | Rule |
| --- | --- |
| `elements[]` | Non-empty. The example data objects (records, nodes of the data graph, tokens), each with `id`, free `kind` (the data's own type, such as `information`, `entity`, `hypq`), `label`, and a positive box in panel coordinates that fits inside every panel. |
| `links[]` | Relations between elements, each with `id`, `from`, `to` (element ids), free `kind`, and `label` (a real value such as a score, or empty). |
| `panels[]` | Two or more, in reading order. Each has `id`, `label` (stage number and name), a box inside the canvas, and a non-empty `changes[]`. |
| `changes[].target` | An element or link id. An element or link that exists only from some stage on is still listed in `elements[]` or `links[]` and gets `add` in that stage. |
| `changes[].change` | `add`, `remove`, `merge`, `emphasize`, `dim`, or `score`. |
| `changes[].note` | Short label drawn next to the target, such as `벡터 1위` or a threshold; empty when the change speaks for itself. |

A panel draws the state after its stage. `add`, `remove`, and `merge` change which elements and links exist, so they carry into every later panel: a target with `add` is absent before that panel, and a target with `remove`, or the absorbed side of a `merge`, is absent after it. `emphasize`, `dim`, and `score` describe only their own panel; a later panel that keeps the emphasis or the score names it again.

## Other forms

Any other `form` name (for example `overlay` for stages drawn on one shared picture of the data, `structure` for components and ownership, `sequence` for messages between participants) is checked as `other`: `nodes[]` with `id`, free `kind`, `label`, and a positive box inside the canvas, and optional `edges[]` between existing node ids with a free `kind`, a `label` naming the relation, and an optional `id`. Only the checks every form shares apply; state in the delivery message how the drawing follows the form's own convention.

A figure whose stages are drawn on the same picture lists them in optional `steps[]`, in order, each with `id`, `label` (stage number and name), and non-empty `targets` naming the node and edge ids the stage touches; the step controls highlight exactly those targets.

```json
"steps": [{"id": "seed", "label": "① seed", "targets": ["idx-vector", "i1", "i2"]}]
```
