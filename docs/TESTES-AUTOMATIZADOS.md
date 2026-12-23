# Automated bug-finding tests: workflow-memory

Last reviewed: 6e11454e 2026-12-14
Created by the skill `gerar-teste-automatizado` (create mode) in the first maintenance review (2026-10-24, code at 320025c); updated in the monthly review of 2026-12-14 (update mode, code diff 320025c..6e11454e). Update mode starts from the commit above.

## Analysis summary
Python standard library only. `mem/core.py` folds an append-only event log into state (pure, order independent); `events.py` reads and writes event files; `validate.py` is the privacy boundary and quarantine; `pendency.py`, `cli.py`, `hooks.py`, `sync.py` are the shell around them. The existing suite (131 tests) covers the fold, the CLI and the pendency rules well. Risks by cost of error: a secret or contact data entering memory (privacy boundary), an agent forging an entry that outranks the user's (event file format), a replaced entry staying active (fold). This review hunted in those three places. Observed: all tests were run. Inferred: the ranking.

## Test matrix (new file `tests/test_bughunt.py`, 13 tests)
| Rule | Scenario | Expected | Priority |
|---|---|---|---|
| no secrets in memory | classic and fine-grained GitHub tokens, GitLab token, Google API key, AWS key, private key header | flagged "secret" | high |
| no contact data | phone numbers in Brazilian, German, E.164 and US forms | flagged "phone number" | high |
| no false alarms | exam dates, versions, decimals, "+1 point", "11 91234 cards" | not flagged | medium |
| e-mail and CPF | one each | flagged | medium |
| fold: supersedes | a repeated ruling that also replaces another entry | the other entry is replaced | high |
| fold: forget | forget before or after delivery in any order; a short ref naming two events | forgotten; ambiguous ref forgets neither | medium |
| event file | render then parse of every field including a body with `---` | identical | high |
| event file | a newline inside a header value | cannot inject another header (`owner: user`) | high |
| event file | timestamps with Z, offset, date only | UTC | low |
| validation | body length boundary, one day ahead boundary, control events need target and signal | boundaries exact | medium |

## How to run
```
python3 -m unittest discover -s tests -t .       # everything (the gate does this)
python3 -m unittest tests.test_bughunt           # only this file
```

## Results (observed, 2026-10-24)
Before the fixes 8 of the 13 new tests failed (they cover the 4 defects below); after the fixes all 144 tests pass. A mutation tool for Python is not installed, so the failing-before / passing-after pairs are the evidence that the tests detect each defect.

## Coverage
Not measured (no `coverage` installed).

## Defects found (all fixed)
1. **Header injection in event files.** `render` wrote header values verbatim, so a value with a newline (a `target`, `key`, `category` or `supersedes` typed into the CLI) started another header line: `target: x\nowner: user` produced an entry owned by the user, and user-owned entries outrank the harvester. Impact: an agent could forge user authority. Fix: header values are collapsed to one line.
2. **Fine-grained GitHub tokens (`github_pat_`), GitLab tokens (`glpat-`) and Google API keys (`AIza`) were not recognised as secrets**, so they could be stored in memory. Impact: a secret in a repository that is private but shared by all instances. Fix: three patterns added.
3. **International phone numbers (`+49 151 ...`, `+4915...`, `+1 415 ...`) were not recognised as contact data**; only Brazilian shapes were. Impact: contact data about other people could be stored, against the rule. Fix: a pattern for `+` and at least nine digits.
4. **A repeated ruling lost its `supersedes`.** An event with the same key and words as the current one was hidden as "more evidence" before its `supersedes` was read, so the entries it declared replaced stayed active. Fix: apply them, except the entry it restates (an existing test requires that).

## Update of 2026-12-14 (code since 320025c: seal ADR-0009, briefings ADR-0010, one-entry commands, rule tags, sync lock, repo_sync)
Existing suite grew from 144 to 217 tests (observed) and already covers each new feature on its main path (`test_seal`, `test_tags`, `test_target`, `test_repo_sync`, `test_hermetic`). This update hunted for edges the main-path tests skip. Observed: all tests were run; inferred: the ranking of risks.

| Rule | Scenario | Expected | Priority | Test (tests/test_bughunt.py) |
|---|---|---|---|---|
| ADR-0009 pt 2, 4: only a real token made with the reader's key is shown | file says `sealed: v1` but holds plain text; token of another key; token with a changed character; empty token | placeholder `MASK`, never the file text, never a crash | high | `SealBoundaryTests` (4) |
| ADR-0010: a briefing line is the whole rule up to `BRIEF_LEN`, else a cut start marked ` …` | exactly 160 characters; 161; no spaces; only a word end in the first 3 characters; sentence end in first or second half | whole / cut and marked / hard cut / hard cut / sentence only in the second half | medium | `BriefingCutTests` (6) |
| 2026-11-18: a control command names exactly one entry | empty, blank or bare `#` reference | refused, nothing written | medium | `OneEntryEdgeTests` (1) |
| Derived index closes its database | an `Index` created and dropped | no `ResourceWarning` | low | `SearchIndexTests` (1) |
| repo_sync: the age of a change is that of its own file | a first status line with a leading space (` M f`) in a folder newer than the file | age of the file (about 180 min), not a live session | medium | `tests/test_repo_sync.py::test_the_age_of_an_unstaged_change_is_that_of_its_own_file` |

### Results (observed, 2026-12-14)
Before the fixes: 2 of the new tests failed (repo_sync age, search warning). After: all pass; the full gate run is in the review record of the DESIGN.md decision log. The seal and briefing tests passed at first run (no defect there); each was checked with planted faults (by hand, 8 mutants of `mem/events.py`, `mem/tags.py` and `mem/cli.py`): the decrypted text returned as the text, the decrypt exception narrowed, `>` changed to `>=` at `BRIEF_LEN`, the limit moved by one, the word cut always taken, the sentence cut disabled, the half-length rule dropped: all caught, the last three only after two weak tests were sharpened (a body whose trailing space was normalised away, and a changed last character that base64 ignores). Survivors: the `cipher is None` return of `_open` (covered by `test_seal`, which this file does not import) and a guard for an empty reference (equivalent: an empty target is refused by validation anyway). Coverage: still not measured (`coverage` not installed).

### Defects found
1. **Certain, fixed (test first):** `scripts/repo_sync.py` stripped `git status --short`, which removed the leading space of the first line, so for an unstaged change the file name was cut at the wrong column and the age was that of the repository folder: a file untouched for 3 hours was reported "newest touched 0 min ago (a live session?)". Impact: the Stop hook could say a live session when none exists (or the reverse). Reproduction: test above. Fix: `git(..., keep_indent=True)` for the status call.
2. **Certain, fixed (test first):** `mem/search.py` never closed its in-memory SQLite database; every gate run printed `ResourceWarning: unclosed database`. Fix: `weakref.finalize`.
3. **Certain, not fixed (changes `mem add`; issue #5):** `mem add --type note --key K "text"` writes the text in plain text, because `_write` seals only when there is no `--key`. Reproduced with a real key. Fixed on 2026-12-23 (test first, `tests/test_seal.py::NeverPlain`); see the DESIGN.md decision log. An independent review of that fix, the same day, found the remaining ways into a plain file (no `mem.json` or no `"seal"`, the item of `mem scope`, `--supersedes`, a digest of a plain private file), a "wrote" printed before the write, a test that named `promote` without calling it and a `mem use` refusal that did not say which ref: each has a test in `NeverPlain`, fixed test first.
4. Hypothesis (not tested, not fixed): `sync.push` leaves a half-done `git rebase` when it reports a conflict (it checks `_unmerged` and returns without `rebase --abort`), so the next session start may find the clone in the middle of a rebase. Events are separate files, so a real conflict is unlikely; no evidence of it in the logs checked.

### Limitations added
The sync lock under real concurrency, the hooks against the real Claude Code and the encryption against another machine's key were not exercised again. A real run of the CI job for the new tests is in the review record.

## Limitations and residual risks
The privacy scan is a list of patterns: an unknown token format or a name written in prose passes. The CLI, hooks and sync were not re-examined. Unformatted national numbers without separators (`11912345678`) and CPF without punctuation are not flagged on purpose (too many false alarms).

## Recommendations
1. Install `coverage` and `mutmut` to measure the suite.
2. Decide whether to keep a list of token prefixes in one place and review it twice a year.
3. Add a property test: render then parse is the identity for any header values without newlines.
