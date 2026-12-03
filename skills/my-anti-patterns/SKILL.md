---
name: my-anti-patterns
description: "Explains what an anti-pattern is and lists the anti-patterns the user keeps (the ten patterns of The Big List of Slop), each with what it looks like, why it harms, and its treatment. Descriptive only: it sets no review procedure, gate, or check. Use when the user calls /my-anti-patterns, asks for 내 안티패턴, or asks what an anti-pattern or a listed pattern means."
metadata:
  author: hrlee
  version: "0.1.0"
  domain: review
  triggers: my-anti-patterns, 내 안티패턴, anti-pattern, 안티패턴, slop
---

# my-anti-patterns

This skill only explains what an anti-pattern is and which ones the user keeps. It does not say where or how to check for them; the user is trying it out before deciding that. The user's words (2026-12-03): "내 안티패턴이라는 것을 추가해. 이건 안티패턴이란 무엇인지만 설명하는 용도야. 그 다음에 내가 어떤 식으로든 써보면서 생각해볼게."

## Terms

| Term | Meaning | Source |
| --- | --- | --- |
| anti-pattern | "An antipattern is just like a pattern, except that instead of a solution it gives something that looks superficially like a solution but isn't one" (Koenig, 1995, quoted by Fowler). A documented anti-pattern names the better solution, the refactored solution, next to the bad one. | [Fowler, AntiPattern](https://martinfowler.com/bliki/AntiPattern.html) |
| code smell | "a surface indication that usually corresponds to a deeper problem in the system" (Fowler). A smell points to where to look; it is not a defect by itself. | [Fowler, CodeSmell](https://martinfowler.com/bliki/CodeSmell.html) |
| slop | "code (or any writing) that is statistically likely but provides no value" (Ravid). The list below is a catalog of slop anti-patterns, most of them common in code an LLM writes. | [Ravid, The Big List of Slop](https://ohadravid.github.io/posts/2026-11-list-of-slop/) |
| false positive | A pattern instance that has no net harmful effect, for example one imposed by a design pattern, a framework, an optimisation, or generated code. Fontana et al. classify these as imposed and inadvertent anti-patterns. | [Fontana et al., SANER 2016](https://ir.cwi.nl/pub/25394/paper.pdf) |

So an instance of a pattern below is a reason to look, and it becomes a defect when the harm it names holds in that code and nothing imposes it.

## The list

The ten patterns of The Big List of Slop (Ohad Ravid, 2026-11-30), in its order. The descriptions paraphrase the post; read the post for its examples.

| # | Pattern | What it looks like | Why it harms | Treatment |
| --- | --- | --- | --- | --- |
| P1 | MacGyver Class | A class that cobbles low-level building blocks (a lock with a socket) into an ad hoc primitive with no clear purpose. "A modern take on NIH (Not Invented Here) meets a god class." | Hard to use correctly, causes hard-to-catch bugs, and stays forever once someone depends on it. | Usually a symptom of a design bug: fix the design. If such a primitive is really needed, someone has likely built it already. |
| P2 | Validate, Don't Parse | The inverse of "parse, don't validate": code establishes an invariant (sorts a list), then checks it again with an assert or a validator instead of encoding it in a type. | More lines to read and run, and edge cases still slip by while looking covered. | Remove the check, or use a type that guarantees the invariant (a `SortedVec`). |
| P3 | Load-bearing Façade | A wrapper or helper that production does not need but that tests or another unneeded wrapper keep alive, so it looks load-bearing. | Dead code kept "for show" after refactors. | Remove it, and check whether the thing that claims to need it is itself still needed. |
| P4 | Paranoia-Driven Tests | Tests that assert things that cannot happen (`assert sum(1, 2) != 5`, a string that is never produced). | Change-detector tests: they cost maintenance and catch nothing. | Each test must produce value; delete the ones that don't. |
| P5 | Insanity-Driven Tests | Tests that assert every line of an implementation, such as each log call and metric write. | The extreme form of change-detector tests: any refactor breaks them. | Delete them. |
| P6 | Sneaky Dict Side Dish | An untyped dict used as a side channel next to the real API: an extra `stuff: dict` argument or a `(value, dict)` return carrying timings and flags. | Readers must guess the keys, which drift by source; "You will regret pushing this one to prod". | If it matters, type and document it; if not, remove it. |
| P7 | Thesaurus-Oriented Naming | Names chosen for variety (Coupler, Junction, Nexus, Conduit) instead of the one plain name (`connect`, `Connection`), or one concept under several names. | Hurts human readers most and pushes the code toward LLM-only edits. | Use the plain name; add a qualifier only when a contrasting variant exists. |
| P8 | Pinching Keystrokes | Abbreviations that are not well-known conventions (`import json as j`, `**dd`). `np` for numpy is a convention. | Readers decode names instead of reading code. | Use the full name unless the abbreviation is common and documented. |
| P9 | Parsing XML with Regexes | Parsing or escaping structured text (XML, JSON, SQL, URLs) with regexes, `replace` chains, or hand-written scanners where a parser or library exists. | It may cover today's cases, but it is "a bug waiting to be triggered". | Avoid; usually a sign that something went wrong elsewhere, so fix that root issue. |
| P10 | Disposable Reusable {Closure,Struct,Interface} | A named closure, small class, or one-method interface that is defined, documented, maybe tested, and used once. | Spaghettifies the code and makes it harder to follow. | Inline it unless the name earns its place in context. |

## Related catalogs

Other fields keep their own named lists; these are pointers, not part of the user's list: code smells grouped as Bloaters, OO Abusers, Change Preventers, Dispensables, and Couplers (Mäntylä); design smells by violated principle, abstraction, encapsulation, modularization, and hierarchy (Suryanarayana, Samarthyam, Sharma); SQL antipatterns (Karwin, see `~/.agents/skills/sql-expert/SKILL.md`); test smells ([Open Catalog of Test Smells](https://test-smell-catalog.readthedocs.io/)); exception handling anti-patterns ([Padua and Shang](https://arxiv.org/abs/1704.00778)). The survey behind this skill is `~/work-artifacts/research/2026-12-03-antipattern-perspective/`.
