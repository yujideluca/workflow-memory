# ADR-0012: Parallel sessions of one project: older rules of a topic are shown beside newer ones, and targets resolve

- **Status:** proposed
- **Date:** 2026-12-30
- **Type (ISO/IEC/IEEE 14764):** corrective
- **Decided by:** Giovanni (owner) / proposed by Claude (cloud session asked to fix "memory issues with multiple
  instances handling Kachinsky")

## Context

On 2026-12-29 and 2026-12-30 three Claude sessions worked on Kachinsky at once (two in the cloud, one on the laptop,
the laptop one with parallel helpers). The git side held: no push was lost, no event file was edited, every `mem`
run since ADR-0011 was green, and no key was written twice. What went wrong was in the fold:

1. **Older rules stayed in force beside the newer ones that override them.** Each session recorded Giovanni's words
   under a key of its own. `kachinsky.field-look` (2026-12-30: "rejected all eight anime pixel fields") did not
   supersede `kachinsky.field-style-anime-pixel` and `kachinsky.field-style-approved` (2026-12-29: "all fields are
   drawn as anime pixel art"); `kachinsky.days-rules` (a boss every day, shop after a defeat) did not supersede
   `kachinsky.boss-once` (2026-12-26: a boss at most once, no shop after a defeat). Every session that loaded
   `views/rules/coding.md` got both, with no date and no way to tell which one is current. The conflict check only
   compares one key.
2. **Targets that reach nothing.** The chat app writes `target:` by hand. 118 targets in the log name nothing:
   written as `#842262` (as the brief prints it) or as a rule key, and one `forget` (2026-11-18, `9ba9a0`) named a ref
   that eight harvester files share. Parallel app sessions also
   repeat "random" six-character codes (`k7q2mz` five times, `k7q2vd` on a rule and three `use` events).

## Decision

- `core.normalize` resolves a target or supersedes entry written as `#ref`, as a rule key (the newest ruling of that
  key), or as a ref that other files share when only one of them can be meant: control events (`use`, `done`, ...)
  are never targets, and files of one key are one rule (in every scope it was written in). Two different rulings
  under one ref stay unresolved (never guessed) and `views/REVIEW.md` lists the ref under Warnings.
- `forget` and `done` act on every target they resolve to.
- Every line of `views/rules/TAG.md` and `mem rules --full` ends with the day the rule was recorded, and every rule
  module says: where two rules disagree, the newer one is Giovanni's current word; record the replacement.
- `mem add` of a rule prints (on stderr, after writing) up to five active rules of the same topic (the part of the key
  before the first dot) that share three or more words with it, with the command that records a replacement.
- The overridden Kachinsky rules found on 2026-12-30 are retired by restating the newer rule with `supersedes`
  (append-only: a new event, no file edited).

## Alternatives considered

- **Detect contradictions in CI** — needs to understand the text; a word-overlap check flags many rules of one topic
  that agree. Shown to the writer instead, who knows what Giovanni just said.
- **One key per topic, enforced** — Kachinsky has 50+ independent rules; one key would make every new rule replace all.
- **Let the app path use only full ids** — the brief prints short refs on purpose (ADR-0010); writers copy them.

## Consequences

- An old app `use` or `done` that named a `#ref` or a key now counts. A target never reaches a file written after
  it, so the set of active entries did not change on the real log (checked 2026-12-30: 500 before and after).
- A reader still has to compare two rules of one topic; the date and the sentence make the newer one win, but only a
  `supersedes` takes the older one out of the module.
- What must stay true: `test_order_still_never_matters` and the tests in `tests/test_parallel.py`.
