---
name: pr-visual
description: "Draw the change visual, the one image at the top of a PR body that shows what the PR changes at a glance: a hand-positioned SVG card that draws as-is (base) and to-be (PR head) on the same real input with the PR's observable result, for code hygiene, behaviour, and performance changes alike, rendered to PNG, and drawn again from the current head whenever the head it shows is not the PR head, and with every text on the card checked by anti-slop to zero findings before it is rendered. Use whenever you make or update the image of a PR body (PR 변경 그림, PR 이미지를 만들거나 고칠 때), together with the pr skill, which posts it."
metadata:
  author: hrlee
  version: "1.2.0"
  domain: workflow
  triggers: PR 이미지, PR 변경 그림, change visual, as-is to-be, PR 본문 그림
---

# PR change visual

Write labels in Korean with the neutral technical written-style rule (`~/.agents/skills/sucks/SKILL.md`). The general visual preferences (theme, fonts, chart and diagram rules) are in `~/.agents/skills/visuals/SKILL.md`, and how the PNG goes into the body is in `~/.agents/skills/pr/SKILL.md`, "Change visual"; read both with this skill.

**No text inside the change visual may be slop: a card whose text has even one `anti-slop` finding is not rendered, not attached, and not posted, however good its drawing is.** The words drawn into the PNG are the first prose a reader of the PR sees, and no check after the render reads them, so the "Prose check" section below is a required step of every card, not a final polish. The user's words (2026-12-01), on the text inside the image: "(…) 슬롭이 아니어야된다고 강조해라".

## Requirement

The body opens with one image that shows at a glance what the PR changes, before any prose. The user's words (2026-11-17), given as a general instruction for every future PR: "앞으로 PR을 작성할때, 그 PR이 무엇을 바꾸는지, 힐끗 봐도 바로 알 수 있는 html 아티팩트를 작성해서 pr에 삽입하거나, 이미지로 만들어서 PR 본문 맨위에 넣을거야. 예를 들어서, emem에서 정보 추출 방식을 변경하는 PR이 있다고 하면, AS-is와, to-be를 바로 이해할 수 있어야돼. 설명만 있는게 아니라, 실제 데이터를 가지고 보여줘야돼. 특정 기사 본문을 표시하고, 원래는 정보가 이렇게 뽑혔는데, 지금은 이렇게 뽑힌다고 딱 그림으로 표시하는식."

Whatever the kind of change, code hygiene, behaviour, or performance, the image draws as-is and to-be and shows the PR's observable result. The user's words (2026-11-18), shown a performance PR whose image was only a chart of the speedup per path, the form this skill then gave performance changes: "그림이 저게 최선인가. 뭘 바꾼건지 안드러나고 숫자만 드러나잖아.", and "스킬도 개선해.as-is, to-be가 반드시 드러나야 하고, 코드 위생 / 기능 변화 / 성능 변화 등 PR의 관찰 가능한 결과를 보여줘야돼". These words replace the split the user's words of 2026-11-17 had set ("기능 변경의 경우 이런 시각화가 유용하고, 성능 개선의 경우는 chart 시각화를 넣어라."). The image draws as-is and to-be on one real input the change acts on, as an SVG drawing whose shapes, connectors, and arrows show what differs; text rows listed in boxes are not a change visual (the user's words, 2026-11-17: "그림을 그리라고 그림을", "SVG 몰라?", "강조해"). As-is is what the base commit produces for that input and to-be is what the PR head produces, both obtained by running that code or reading that file, not described or invented; for the user's example, one real article body with the information the old extraction and the new extraction pull from it marked on the text. A change to text, such as a document, a rule, or a prompt, shows the real passage before and after; a change whose base has no such behavior shows what the base does with the same input, such as an error or an empty result. A code hygiene change draws the code's shape in both states, such as the definitions and their callers, with the counts of definitions or call sites as its result. A performance change draws the work each state does on the input, such as the calls it makes and the rows it reads, with the measured or proved numbers of each state as its result; a chart of numbers alone is not a change visual, and per-case numbers go in a chart under the drawing.

## Drawing

The change visual is the one image at the top of a PR body that shows what the PR changes at a glance; the `pr` skill (`~/.agents/skills/pr/SKILL.md`, "Change visual") holds how it goes into the body. Whatever the kind of change, code hygiene, behaviour, or performance, it draws two states of the same real input side by side, `AS-IS · main` and `TO-BE · 이 PR`, and it shows the PR's observable result: what a reader could see or measure differ between the two states. The user's words (2026-11-18), shown a performance PR's change visual that was only a `ztd-charts` bar of the speedup per path ("main ÷ 이 PR" over 16 paths), the form this section then prescribed for performance changes: "그림이 저게 최선인가. 뭘 바꾼건지 안드러나고 숫자만 드러나잖아.", and, as a general instruction for this skill: "스킬도 개선해.as-is, to-be가 반드시 드러나야 하고, 코드 위생 / 기능 변화 / 성능 변화 등 PR의 관찰 가능한 결과를 보여줘야돼". These words replace the split by kind that the user's words of 2026-11-17 had set, after approving three as-is/to-be examples: "기능 변경의 경우 이런 시각화가 유용하고, 성능 개선의 경우는 chart 시각화를 넣어라." A performance change still shows its numbers, as the result part of the as-is/to-be drawing; a chart of numbers alone is not a change visual, because it does not show what changed.

The kind of change decides what the two states draw and which result they show:

| Kind of change | As-is and to-be draw | Observable result |
| --- | --- | --- |
| Code hygiene, such as duplication, dead code, or a misplaced responsibility | The code's shape: each definition as a shape joined to the callers that use it, for example 33 copies of one SQL projection, each tied to its own query, against one definition every query points to | Counts the reader can check in the tree: definitions, call sites, files, lines |
| Behaviour or output | What the code produces from the input, drawn by the table below | The outputs that differ and their count, such as extracted items or returned rows |
| Performance | The work the code does on the input: the path it takes, the calls it makes, the rows or items it touches, for example a function called once per document row against one join with a group index | The measured or proved numbers of each state, such as time, calls, or rows read |

So every change visual is a hand-positioned SVG drawing of both states. **The change visual is a drawing, not text in boxes.** The user's words (2026-11-17), shown PR change visuals that listed each state's items as text rows in boxes: "야. PR에 그림 넣는거, (…) 그냥 글자만 대충 상자 안에 넣고 올리잖아. 장난하냐? 그림을 그리라고 그림을", then "SVG 몰라?" and "강조해". So the body is an SVG whose shapes, positions, connectors, and arrows carry the change, with text only as short labels on them, as the "Charts and diagrams" and "Structural visualization" sections of `~/.agents/skills/visuals/SKILL.md` describe; two columns of text rows, with or without colored tags, are not a change visual however the rows are styled.

Choose the drawing by what the change acts on, and draw that thing; a performance or hygiene change acts on calls, resources, or relations between definitions as much as a behaviour change acts on data:

| The change acts on | Draw |
| --- | --- |
| Flow of data, such as which input becomes which output | The input pieces and the outputs as shapes joined by arrows; a dropped path ends in a cut mark where it stops |
| Relations, such as a reference, a merge, or a split | Nodes and the edges between them, with the new or removed edge in the accent color |
| Time, such as a lifetime, an order, a timeout, or a retry | One shared time axis with a lane per state and bars for what lives when, the event that ends each bar drawn as an arrow from its cause |
| An amount of a resource, such as CPU cores, memory, or calls | The amount as a grid of unit cells or a bar to scale per state, filled to what each state uses |
| Text, such as a document, a rule, or a prompt | The real passage before and after, with the changed spans marked on the text and joined to what they cause |

Each state comes from the same real input, read from an actual run of the base commit and of the PR head, or the actual text of the file before and after. What the change touches is in the accent color, what the change removes stays in place in gray with its path cut, so the two states line up, and unchanged parts stay neutral gray. Each state ends with one line of its observable result, the numbers from the table above, such as the count of extracted items, the definitions left, or the time of one run. Pick the input that shows the difference most plainly and cut it to the part where the difference lies.

When the result spans many cases, such as the time of each search path, the drawing shows one representative case and the per-case numbers go under it in the same card as a `ztd-charts` chart of main against this PR per case, such as a grouped bar of the two values per case or a bar of the speedup per path. Write the spec and render it as the "Charts and diagrams" section of `~/.agents/skills/visuals/SKILL.md` says, and place the PNG as an `<img>` below the drawing, so the PR still carries one image.

The visual uses one card style, the `ztd-charts` light theme card: a title, a one-line subtitle naming what is compared, the body, a bold one-line takeaway at the bottom, one accent color for what changed and neutral gray for the rest, and a small source line naming the input or the measurement. The user's words (2026-11-17), asking for this while the examples were made: "디자인 스타일을 좀 통일해주면 좋겠어", and, told that the card puts a title inside the figure against the rule above: "좋아. 일단 이렇게 하자". So the visuals skill's rule against titles and explanatory sentences inside a figure does not apply to the change visual. Write the card as HTML on `examples/card.css`, which holds the theme tokens, the card frame, and the SVG classes, with the drawing as an inline `<svg class="fig">` between the subtitle and the takeaway, and with no margin outside the card's border, so the card's border is the edge of the PNG, and with no background outside the border, so the page is transparent and the PNG's only fill is the card (the user's words, 2026-11-19: "pr 이미지 만들때 여백 없게 해라", "테두리 여백", then "테두리 바깥 배경색 없애"), with a `fonts/` directory beside it holding the Pretendard files copied from `~/.local/share/ztd-charts-runtime/node_modules/ztd-charts-cli/fonts`, and render it to PNG with `~/.agents/skills/browser-render/SKILL.md` using `--viewport 900x100 --fullpage --transparent`, where `--transparent` drops the browser's default white page background, which keeps the page 900px wide, about the width GitHub shows a body at, and grows its height to the content. Inspect the PNG before posting: Korean text renders in Pretendard, nothing overlaps or is clipped, the difference is visible without zooming, and a reader who skips every label still sees what changed from the shapes and arrows.

The examples in `examples/` show the shape; a real PR draws its own real data. `pr1415` (flow: lines without facts cut before they become nodes) and `pr1437` (relation: a `refers_to` edge merges two nodes) are as-is/to-be drawings on placeholder data, each as its HTML source and PNG. `container-cleanup` (time and amount: on one time axis from the SIGKILL, each state's container lifetime bar with the 10-second observations as filled and hollow dots, the Ryuk arrow that ends the container, and a 64-cell core grid filled per state) is an SVG and PNG drawn on the real numbers of its PR; shown it beside the same PR's text-row card, the user said "이게 더 낫다" (2026-11-17). `pr1460-chart` (keyword search: p50 speedup per path) and `pr1423-chart` (thread count, main against this PR per case) are per-case result charts, each as its `ztd-charts` spec and PNG; each is the part that goes under a drawing, and neither is a change visual alone.

A card is not ready to post until its text gives `[]` in the "Prose check" section below; a card that looks right but was not checked is not ready.

## Prose check

**Every text on the card, the title, the subtitle, the labels on the drawing, the takeaway, and the source line, goes through `anti-slop` to zero findings before the card is rendered to PNG, and again after every change to its text.** The user's words (2026-12-01), about the image the pr skill puts in the PR body: "(…) 거기에 sucks / anti-slop 같은 산문 보정을 반드시 하도록 해줘.", then "sucks 말고  anti-slop만". The PR body's anti-slop check reads only the image's alt text, not the words drawn inside the PNG, so this is the only check those words get. On 2026-12-01 the examples `pr1415.html` and `container-cleanup.svg` each carried findings (`가짜`, `것`).

Collect the text nodes of the card's HTML or SVG, skipping `<style>` and `<script>`, and feed them to the checker:

```bash
python3 -I -c '
import sys
from html.parser import HTMLParser
class P(HTMLParser):
    skip = 0
    def handle_starttag(self, t, a): self.skip += t in ("style", "script")
    def handle_endtag(self, t): self.skip -= t in ("style", "script")
    def handle_data(self, d):
        if not self.skip and d.strip(): print(d.strip())
P().feed(open(sys.argv[1], encoding="utf-8").read())' change.html > change.txt
anti-slop text --format json --label 변경그림 < change.txt
```

The checker exits 0 even when it reports findings, so judge by its output being `[]`, and run it as its own step, never chained to the render or the post with `&&`. Fix each finding in the card source with the replacement that fits the sentence, or with a word naming the object the label points to, and run it again until the output is `[]`; when anti-slop flags a normal usage, follow "Issues for anti-slop malfunctions" in `~/.agents/skills/issue/SKILL.md` instead of rewording around it.

## Freshness

A change visual shows one head: the commit whose code produced its to-be state. Record that head as the full SHA of `git rev-parse HEAD` in `change.head` beside the card's HTML when you render it, and keep the base commit of the as-is state on the card's source line. Before every post or edit of the PR body, compare `change.head` with the PR head (`gh pr view <number> --json headRefOid`); when they differ, or `change.head` is missing, run both states again on the current base and head and render the card again, then attach the new PNG. An image already in the body, or already on disk, is not a reason to keep it: whether the newer commits changed what it shows is decided by drawing it again, not by judging the diff. The image of the early draft PR, opened at the first commit while the work goes on, is a placeholder; the PR task that completes the body always draws it anew from the head it pushes. The case (2026-11-25): leads drew a rough image for the draft PR and, when they completed the PR, saw an image in place and kept it; the user said "가끔 pr드래프트 쓸때 이미지 대충 만들어놓고 pr 보강할때 이미지 있네? 하고 재생성 안하는 경우가 있어".

