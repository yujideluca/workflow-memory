# ADR-0011: Checks on the real log never block the rebuild; an untagged user rule is refused when written

- **Status:** proposed
- **Date:** 2026-12-29
- **Type (ISO/IEC/IEEE 14764):** corrective
- **Decided by:** Giovanni (owner) / proposed by Claude Code

## Context

On 2026-12-27 at 21:45 UTC a rule of Giovanni's (`kachinsky.balance-mobility`) was recorded with `mem add --owner
user` and no tag. Nothing refused it: an untagged rule is only a warning in `mem check` (ADR-0007). But the code
tests held one test that reads the real event log, `test_real_log_has_no_unreachable_rule`, and the code tests are
the first step of the `build` job in `mem.yml`. From then on every run stopped there (28 runs, 2026-12-27 21:51 to
2026-12-29 01:47 UTC) and `views/` (BRIEF.md and the rest) was not rebuilt. Two faults made it possible:

1. A data rule was checked only after the fact, in CI, and not where the entry is written.
2. A check on data (events) sat in the same step as the checks on code, so one bad event stopped the rebuild. The
   `append-only` job already avoids this for its own invariant: it turns the run red without stopping the views.

## Decision

- `mem add` and `mem tag` (`mem/cli.py`, `_write`) refuse a `pref` owned by the user with no tag, naming the tags.
  Entries of the agent and the harvester are unchanged.
- The two tests that read the real log move to `tests/real_log.py`, which `unittest discover` does not collect
  (no `test_` prefix). The code tests (build step, quality gate, pre-push) stay hermetic: they never read `events/`.
- `mem.yml` gets a job `real-log` that runs `python -m unittest -v tests.real_log` on every push and every day. Like
  `append-only`, it turns the run red and never stops the `build` job.
- The chat app's recording template says a pref needs tags.

## Alternatives considered

- **Tag the one rule and change nothing else** — the next untagged rule, from any writer, stops the rebuild again.
- **Quarantine an untagged user rule** — moves a valid rule of Giovanni's out of the memory; quarantine is for
  invalid or unsafe events.
- **Mark the check `continue-on-error` in the build job** — the derive step would run, but a real failure of the
  code tests would then also be ignored.

## Consequences

- A writer on the laptop learns at once that a rule needs a tag, and can fix it before pushing.
- A writer that bypasses `mem` (the chat app writes files directly) can still record an untagged rule; then the
  run turns red through `real-log`, the views are still rebuilt, and `mem check` lists the rule.
- Kept true by `test_add_with_tags_and_a_replacement_keeps_them` (refusal) and by the job `real-log`.
