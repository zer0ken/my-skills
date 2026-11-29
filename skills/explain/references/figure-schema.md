# Figure data schema

The figure is drawn from this file and nothing else. Coordinates are SVG user units; the canvas origin is the top-left corner.

```json
{
  "question": "one sentence the figure answers",
  "canvas": {"width": 1200, "height": 900},
  "nodes": [
    {
      "id": "gate",
      "kind": "process",
      "label": "gate · 독립 검증",
      "contract": "fresh session per finding; writes verdicts/<id>.json; judge; once per round",
      "x": 420,
      "y": 300,
      "w": 220,
      "h": 84
    }
  ],
  "edges": [
    {"from": "items", "to": "gate", "kind": "flow", "label": ""}
  ],
  "loops": [
    {"kind": "rework", "path": ["gate", "items", "gate"], "label": "재검증 라운드"}
  ]
}
```

| Field | Rule |
| --- | --- |
| `question` | Non-empty. The question the figure answers; it is not drawn inside the figure. |
| `canvas` | Positive integers. Every node box lies inside it. |
| `nodes[].id` | Unique, matches `[A-Za-z0-9_-]+`. Used as `data-node` in the SVG. |
| `nodes[].kind` | `process`, `decision`, `io`, `verify`, `drop`, or `term`. |
| `nodes[].label` | Short Korean label; identifiers keep their spelling. |
| `nodes[].contract` | What runs the node, which artifact it writes, which judgment it makes, how many times it runs. |
| `nodes[].x/y/w/h` | Box in canvas units; `w` and `h` positive. |
| `edges[].from/to` | Existing node ids. |
| `edges[].kind` | `flow`, `return`, `rework`, or `join`. At most one `return`. |
| `edges[].label` | Required on every outgoing edge of a decision node. |
| `loops[].kind` | `judgment` (above the flow), `rework` (below, dashed), or `coordination` (side band). |
| `loops[].path` | Two or more existing node ids. |

The SVG must carry `data-node="<id>"` (or `id="node-<id>"`) on each node group so the render check can prove every planned node was drawn, and so selection can bind a node to its contract without parsing labels.
