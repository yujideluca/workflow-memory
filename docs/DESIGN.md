# Design

## Why a log and not a protocol
The old workflow was a conversation between instances: numbered entries, "seen" cursors, owner folders, sync,
heartbeat, nightly review. It needed a machine alive and coordinating, and every new problem became a new rule.
Here there is one write primitive (create a file) and one pure function (fold the log). Coordination is not
needed because nothing is ever edited.

## Event file
```
---
type: pref            # pref | fact | decision | task | note | digest | feedback | claim | done | forget
scope: global         # global | project:<name> | instance:<name>
key: style.phone      # optional topic; a newer event with the same key replaces the older one
owner: user           # user | agent | harvester | migration | compactor | action
instance: app         # who wrote it
ts: 2026-10-18T12:00:00Z   # any ISO time; offsets are converted to UTC
supersedes: id1, id2  # optional, explicit replacement
target: <event id>    # for feedback, claim, done, forget
signal: helpful       # for feedback: helpful | not_helpful | stale | wrong
tags: deploy, git     # optional, pref/decision/fact: kinds of task from mem/tags.toml; `tags: -` clears
---
The text, one or two sentences (at most 1200 characters).
```
File name `events/YYYY/MM/YYYYMMDDTHHMMSSZ-<instance>-<6 random chars>.md`. The name is the id. Unknown keys are
ignored, so the format grows without breaking old readers. The reader is tolerant of the folder too: a file
anywhere under `events/` is read.

## Rules of the fold (`mem/core.py`)
- Order never matters (sorted by time then id) and re-delivered files count once.
- Latest ruling per (scope, key) wins. The same ruling again (same words in the same order, same negations,
  fillers like "always" ignored) adds evidence and leaves the line unchanged. A negation is a change.
- `forget` and `done` close their target. `feedback` changes salience: helpful and not_helpful move it, stale
  halves it, wrong removes the entry from the brief and lists it in `views/REVIEW.md`.
- A harvester event never overwrites an entry with `owner: user`; it becomes a proposal in REVIEW. A forgotten
  entry is not recreated by the harvester from the same words.
- Two writers giving the same key different texts within 24 hours are listed as a conflict, not merged.
- `claim`: the earliest claim wins, ties by id.
- A target or `supersedes` may be a full id, a short ref with or without `#`, or a rule key (its newest ruling). A
  ref shared with control events means the one entry; a ref shared by files of one key means that rule in every
  scope; two rulings under one ref are never guessed and are listed in REVIEW ([ADR-0012](adr/0012-parallel-sessions-of-one-project.md)).
- Rules of one topic written by parallel sessions under different keys are not compared by the fold. Each rule line
  shows its day, the rule modules say the newer one wins, and `mem add` names the older rules of the topic it may
  override, so the writer records `--supersedes`.
- Tags are part of the ruling: the same words with different tags are a new ruling; an event with no `tags` line only restates.

## Rule tags (`mem/tags.py`, `mem/tags.toml`, [ADR-0007](adr/0007-rule-tags.md), [ADR-0008](adr/0008-router-rules-as-modules.md))
- Rules are modules. The start-up output prints no rule: the router (the one standing order: classify each message into tags, load `mem rules` for tags not loaded yet, classify again when the task changes), an index "tag (n): use when ..." and the how-to lines, at most 1,900 characters; open items follow. `mem brief` prints the same (`--full` gives the old ranked list).
- The prompt hook prints one line on every prompt, the router nudge with the tag names (at most 400 characters).
- `always` is retired: nothing prints it and `mem check` warns about a rule that still carries it. `mem add` refuses empty or placeholder text.
- `mem rules TAG ...` prints a briefing: one line (up to 160 characters, `…` when cut) for every active rule with any of the tags, each once, for the current project and instance. `mem rules --full NAME ...` prints the full wording; NAME is a tag, a rule key or a `#ref` ([ADR-0010](adr/0010-briefings-before-full-text.md)). Open items at start-up are cut to 200 characters without their check (an item that is only a check shows it); `mem pending` prints them whole. A key or `#ref` of a rule outside the current scope is refused as "out of scope here". `mem tag KEY TAG ...` retags a rule; `mem add --tags` tags a new one (a replacement keeps the old tags unless told otherwise).
- A tag must have a use-when line in `mem/tags.toml`; an event with an unknown tag is quarantined. `mem check` warns about user-owned prefs without a tag.
- The chat app reads `views/BRIEF.md` and `views/rules/TAG.md`.

## Relevance
- Preferences never decay and are never dropped; since ADR-0007 they reach a session through their tags, not through the start-up text.
- Other types decay with half-lives: decision and fact 180 days, digest 365, note 7. A task never decays (see Open items). Each use stretches
  the half-life by `1 + log2(1 + uses)`. A use is reported by the AI instance that read the entry: a `use` event
  (`target: ref1, ref2`, one short line saying how), written when it finishes a task; restating a rule counts too.
  An entry is named by its short ref, the `#code` printed after it in the brief (the last segment of its id).
- Cold entries (score below 0.15) leave the brief but stay searchable. `mem compact` writes a reversible
  `digest` event for cold entries older than 30 days; the sources stay in the log. It is a proposal in REVIEW
  until `--apply`.
- Search is a derived SQLite FTS5 index rebuilt from the log on each call, never committed. Vectors can be
  added later without touching the log.

## Where the numbers come from
`scripts/calibrate.py` measures Giovanni's real Claude Code usage (read-only) and prints the recommended
constants next to the ones in the code. On 2026-10-19, from 39 sessions over 8 days:
- Median first-turn context is 44,860 tokens and it is paid again on every turn (cache write once, reads after),
  so the brief is capped at 2.5% of it: 1,122 tokens, about 4,000 characters at 3.6 characters per token (an
  assumption for mixed Portuguese and English). `views/BRIEF.md` is 4,021 characters including 1,121 of fixed
  how-to text, so the lines budget is 2,900.
- The 90th-percentile gap between sessions of the same project is 1.89 days. An unused note goes cold after 8 of
  those gaps and which gives a half-life of 7 days for notes (a cold entry is one scoring under 0.15).
  Compaction waits twice the note cold age: 30 days.
- Facts and decisions describe a stable setup and cannot be calibrated from 8 days of history. They keep 180 days.
  The script prints LOW CONFIDENCE until there are 30 days and 100 gaps; re-run it then (about 2026-11-20) and
  change the constants it recommends.
- Claude app chats are not in the transcripts, so their baseline context is unmeasured.

## Preferences harvested from Giovanni's own words (`mem/harvest.py`)
Only the user's prompt text counts (never tool output or agent text), English and Portuguese, only sentences
that state a rule and name an action. The default scope is the project. A habit seen in two projects (one
sentence fanned out within an hour counts once) or phrased as "in all my projects" becomes global. The topic
key is heuristic ("use pnpm" and "use o pnpm" do not match); that errs toward two entries, the safe side.

## Where things run
- `.github/workflows/mem.yml` on every push to events or code and once a day: tests, quarantine invalid events,
  promote habits, rebuild views, commit.
- Claude Code: hooks (`bin/mem install-hooks`). SessionStart pulls and prints the brief, UserPromptSubmit
  prints the router nudge and harvests preferences silently, Stop pushes new events. Offline it commits locally and pushes later.
  Sessions often start together on one clone, so `mem/sync.py` lets one sync at a time work on it (a lock file in
  the git folder, waited on for at most 15 s) and never uses `git pull` (it fetches without FETCH_HEAD and merges
  or rebases onto the upstream branch).
- Claude app: a pointer in Settings (see `docs/CLAUDE-AI.md`) makes each chat read `views/BRIEF.md` through the
  GitHub connector, and the end of that file explains how to record a correction. Private entries show there as a
  placeholder (see Privacy).

## Privacy
The repository is public (`repos.public`; the GitHub plan then runs its CI without a minute limit), so what is in
a file under `events/` or `views/` is readable by anyone, also in the git history. Two things protect it, whoever
the writer is:

- **Private kinds are encrypted** ([ADR-0009](adr/0009-private-entries-encrypted.md)). `mem.json` names them
  (`"seal": ["task", "use", "note"]`: open items, use notes, notes). Their text is a Fernet token under the header
  `sealed: v1`; the key is `~/.config/mem/key`. Readers without it (the CI job, the Claude app, a fresh clone) get
  a fixed placeholder, and `views/` is always built from the placeholders. Rules (`pref`, `fact`, `decision`) stay
  readable, so no private detail belongs in a rule.
- **No plain fallback.** `mem` refuses to write a private kind when it cannot encrypt it: the key is missing,
  `--key` is given (an entry with a key is compared by its text), `mem.json` is there but cannot be understood, or
  `mem.json` or its `"seal"` is missing while `events/` already holds a sealed entry (a memory without any seals
  nothing; `"seal": []` says on purpose that nothing is private). The last two checks sit in `events.write`, which
  every writer of `mem` goes through. The `target:` and `supersedes:` headers are not encrypted, so `mem use`,
  `mem scope` and `--supersedes` accept only refs that name an entry.
- **No plain copy.** Compaction leaves out an entry of a private kind also when its own file is plain (written by
  hand, by the Claude app, or before ADR-0009); where the private kinds are unknown it copies nothing.

Encryption hides the text only: file names, kinds, times, scopes, categories and targets stay public.

`validate.py` also rejects tokens and keys, email addresses, phone numbers and CPF. There is deliberately no
health-vocabulary filter (Giovanni's decision, 2026-10-19); not storing clinical data about other people is a
standing preference, not an automatic check. Rejected files move to `quarantine/` with a `.reason` note and appear
in REVIEW. A stored entry sets defaults and never authorizes anything. Precedence: current instruction, repo rules
file, project memory, profile.

## Known limits
- Claim-once is not atomic: an append-only log has no compare-and-set, so a losing instance can act before it
  sees the result. Acceptable at this traffic.
- The GitHub connector can write any path on any branch. An instruction is not enforcement. Self-healing
  covers views (rebuilt every run) and events (validated), but not edits to code. Protect `main` if that matters.
- Only `mem` encrypts. A file written by hand or through the GitHub connector (the Claude app) is plain text,
  whatever its kind; `views/BRIEF.md` tells the app to put nothing private there.
- The Claude app cannot read open items written on the laptop: it sees a placeholder for each.
- A lost key loses the private texts; a copy of the key is kept outside the laptop.
- What the app reads lags the laptop until the laptop pushes; Claude Code pushes at the end of each session.

## Open items (pendencies)

What is still open, kept in front of Giovanni until it is dealt with, so goals and known problems are not lost
between sessions or between Claude Code and the Claude app. It is its own flow (`mem/pendency.py`) with its own
budget; nothing else competes with it.

- **What it is.** A `task` event: `what is open | check: how to verify it still applies`, with an optional
  `category`. `mem task --check HOW [--category C] "text"`; the CLI refuses a task without a check. A chat may
  write the same file by hand (the how-to in `views/BRIEF.md` says how); one without a check is shown as
  "(no check recorded)" and listed under Warnings in `views/REVIEW.md`.
- **Nothing lapses.** An open item is announced at the start of every chat until Giovanni decides. Three exits:
  solved (`mem done REF`), parked (`mem archive REF`: no more notifications, still listed with
  `mem pending --archived` and searchable; `mem reopen REF` brings it back when it becomes a problem) and
  deleted (`mem forget REF`: gone from every view and from search; the file stays in the append-only log, like
  any entry). A check (`mem use REF --note HOW`) records when and how it was last verified and changes nothing else.
- **Scope.** Shown everywhere by default: any project, any chat. Only when Giovanni says so is an item, or a whole
  category, made scope-dependent: `mem scope project:X REF` or `mem scope project:X --category C`. That writes a
  `rescope` event; a category rule covers present and future items of that category; the latest applicable
  rescope wins (by timestamp; a tie is settled by event id, so two marks in the same second are arbitrary);
  `mem scope global ...` undoes it. The Claude app has no project, so its file shows global items only.
- **Budget.** 1,000 tokens for the whole printed section, fixed text included (3,600 characters at the same 3.6 characters per token as the brief; ADR-0010), separate from
  the 2,900-character entry budget. `core.brief` ignores tasks, so neither budget can take room from the other.
  Within the ceiling the most recently active items come first; the rest are counted ("N more did not fit") and
  raise a warning that points at solve, archive or delete. One item never takes more than 500 characters. Worst
  case the ceiling is 4.4% of the median first turn (45,740 tokens on 2026-10-20); with no open items it costs
  nothing. Archived items take no budget.
- **Where it shows.** The session-start hook (global items plus those of the current project), `mem brief`, and
  `views/BRIEF.md` for the Claude app. `mem pending [--archived|--all]` lists every item, whatever its scope.
- **Rules it carries.** Session start always tells the reader how to record, solve, park, delete and scope an
  item. When items are shown it adds the verify rule: before reminding Giovanni of one, run its check in the
  current context; if it no longer applies, close it and do not present it as pending; if it could not be checked,
  say "unchecked" and how it was verified.
- **What else knows about it.** `events.py` (types `archive`, `reopen`, `rescope`; field `category`),
  `validate.py` (targets, category), `core.py` (control events are hidden; `compaction_proposals` never digests a
  task), `search.py` (finds open and archived items), `project.build` (section and warnings),
  `scripts/calibrate.py` (counts entry lines only, reports the ceiling). `tests/test_pendency.py` covers each of
  these; a mutation check (25 mutants) was run against it.

Why it exists: on 2026-10-20 an item was reported as open from memory of the conversation, after the system had
already settled it.

## Decision log

Newest first. **Type** is the ISO/IEC/IEEE 14764 category (corrective, adaptive, perfective, preventive). Structural decisions also have an ADR in `docs/adr/`.

| Date | Type | Decision | Why |
|---|---|---|---|
| 2026-12-23 | Corrective | **A private kind is never written in plain text** (issue #5; `mem/events.py` `private_kinds` and `write`, `mem/cli.py`, `tests/test_seal.py`): `mem add --key` with a private kind is refused; a `mem.json` that cannot be understood stops every writer; `mem use`, `mem scope` and `--supersedes` refuse refs that name no entry, and say which position is wrong; a missing `mem.json` or `"seal"` stops every writer once the log holds a sealed entry; compaction (and the proposals in `views/REVIEW.md`) never copies an entry of a private kind, and `mem compact` says "wrote" only after writing. The Privacy section above now says that the repository is public and private kinds are encrypted (issue #4). | `--key` switched the encryption off, a broken or missing `mem.json` was read as "nothing is private", free text given as a ref went into a plain header, and a plain file of a private kind would have been copied into a digest (the last four points from an independent review of the first fix). ADR-0009 point 6 already demands a refusal instead of a plain file, so no new ADR. |
| 2026-12-22 | Preventive | **pipeline-check v0.9.0 and the code-structure rules** (Giovanni's decision of 2026-12-22): the four rules are in `CLAUDE.md`, every limit in `pipeline-check.toml` says which damage it prevents; the file-length limit only warns (`warn_only = true`; his words: "nur Warnung"); `[code_rules]` is on. | A failure must not pass as a result, and code is divided where the work divides it. |
| 2026-12-14 | Preventive | **Monthly architecture review** (due 2026-11-22, run late): pipeline-check v0.8.0, local mode, report of 2026-12-14: 0 falhas, 1 aviso (`protecao-de-branch`, the accepted exception of 2026-10-25), 0 pulados; gate 39.6 s of 300 s, largest file `mem/cli.py` 313 of 400 lines, 231 tests pass; DORA: rework 66.7 %, preventive share 0 %. Bug-finding tests updated (`docs/TESTES-AUTOMATIZADOS.md`, `tests/test_bughunt.py`): two certain defects fixed with the test first (`scripts/repo_sync.py` took the age of the repository folder for the age of the first changed file; `mem/search.py` never closed its database). 5 proposals created as issues #4 to #8 (DESIGN.md says the repository must be private; `mem add --type note --key` writes a private note in plain text; Codex traces in `AGENTS.md` and the `codex` tag; `repo_sync.py` without an ADR; a merged remote branch). Next review due 2027-01-14. | Monthly review standard (ADR-0013 of pipeline-check): the program measures, the skill judges. The review ran 22 days late; the DORA preventive share of 0 % says the debt work of the period was not logged as preventive, which is a reason to schedule the top issues (#4, #5) |
| 2026-11-22 | Perfective | **Briefings before full text** ([ADR-0010](adr/0010-briefings-before-full-text.md), `mem/tags.py` `brief`, `select`; `mem/pendency.py` `BRIEF_LINE`; `mem/cli.py` `rules --full`): `mem rules TAG` prints one line per rule and `--full` with a tag, key or `#ref` prints the wording; open items at start-up are 200 characters without the check, budget 1,000 tokens. | Giovanni asked why token use stayed high after two saving decisions. Measured cause: both trimmed only the start-up text (under 2 % of an average call) and nothing reported the total. Rules of a tag were printed whole (up to 31,000 characters) although a task touches few of them. Measured: tag outputs 55 to 61 % smaller, start-up 9,458 to 6,115 characters. |
| 2026-11-18 | Corrective | **A command on one entry must name exactly one** (`mem/cli.py` `_one_entry`, `tests/test_target.py`): `mem forget`, `done`, `archive`, `reopen`, `claim` and `feedback` are refused when the reference names no entry or is shared by several (harvester entries with the same key share their last segment), and the event is written with the full name. Before, such a command wrote a control event that silently changed nothing: on this day `mem forget 9ba9a0` and `mem forget 225bf6` both did that. |
| 2026-11-18 | Corrective | **Private entries are encrypted** ([ADR-0009](adr/0009-private-entries-encrypted.md), `mem/events.py`, `tests/test_seal.py`): `mem.json` names the private kinds (`task`, `use`, `note`); their text is a Fernet token under the header `sealed: v1`; the key is `~/.config/mem/key`; views are built from masked entries; `mem key init`, `mem key status` | The repository is public and open items held names and amounts from Giovanni's private matters (audit 2026-11-18). A private repository would pay for about 690 CI runs a month |
| 2026-11-07 | Corrective | **Tests never inherit git's repository variables** (`tests/__init__.py`, `tests/test_hermetic.py`). A pre-push run from a git worktree exported `GIT_DIR` (this repository) to the gate; the sync tests' git commands then pushed ten test commits to `main` (the last deleted every file), set `origin` to a temp folder and `user` to t@t. Restored by commit 9805924 with the last good tree (no force-push). The test package now drops the nine git location variables; `test_hermetic` runs the sync tests with a leaked `GIT_DIR` and checks that repository is untouched (fails without the guard). pipeline-check v0.8.0 (PC-19) also strips them from every gate. | Tests that drive git must be unable to reach any repository but their own. |
| 2026-11-07 | Perfective | **Rules are modules; routing is the one standing order** ([ADR-0008](adr/0008-router-rules-as-modules.md)): start-up and `mem brief` print the router and the tag index but no rule body (`always` retired, `mem check` warns); the prompt hook prints a one-line router nudge; new tag `outward`; `mem add` refuses placeholder text; 95 entries cleaned to 75 (empty, expired, contradicting and retired entries forgotten, 8 overlapping rules merged into `work.dedication` and `work.autonomy`, two wrong facts corrected) | Giovanni asked for rules as task modules. A simulation with 7 Claude and Codex models on 15 scenarios: right rules loaded before acting in 50% of runs with the old memory, 96% with the new one |
| 2026-11-06 | Corrective | **Sync without `git pull`, one at a time per clone** (`mem/sync.py`; tests `test_pull_and_push_do_not_depend_on_fetch_head`, `test_concurrent_pulls_of_one_clone_all_succeed`). `pull` is `fetch --no-write-fetch-head` + `merge --ff-only @{u}`, `push` rebases with `fetch` + `rebase --autostash` (pull --rebase without FETCH_HEAD); both run under a `flock` on `.git/mem-sync.lock`, and a failed fetch is tried once more. | Session start showed "memory may be stale: pull skipped: fatal: Cannot fast-forward to multiple branches.": concurrent hook fetches append to FETCH_HEAD, which `git pull` then merges (4 concurrent pulls on a test clone failed 80 of 80 times; also two fetches moving origin/main at once, and two merges in one working tree). |
| 2026-11-05 | Corrective | **Rule tags** ([ADR-0007](adr/0007-rule-tags.md)): every rule carries kinds of task; start-up prints the `always` rules and an index (about 1.7 KB instead of 17 KB); `mem rules TAG` prints the full wording; all 85 rules migrated with `mem tag`; the chat app gets `views/rules/TAG.md` | On 2026-11-04 the rules that would have stopped agent-guard existed but never reached the sessions: the harness shows only the first 2 KB of a 17 KB brief |
| 2026-10-25 | Adaptive | **workflow-memory stays without branch protection; documented as an exception** (pipeline-check v0.5.0, PC-16). The repository is public, but a simulation showed that a required `gate` check rejects the push of the `mem` job (`GH006 Required status check "gate" is expected`), because that job pushes derived files to `main` with the built-in token and GitHub does not let that bot bypass a rule on a personal account. Giovanni chose to keep the local pre-push check (`tools/hooks/pre-push`) and to record the exception in `pipeline-check.toml` (`protection_exception`), so `protecao-de-branch` is `aviso` with the reason, not `falha`. Not chosen: a personal access token for the job (a secret to renew), a separate branch for derived files (changes how every reader gets the views). | A gap accepted on purpose must stay visible and written where the check reads it. |
| 2026-10-25 | Preventive | **Monthly architecture review**: pipeline-check v0.4.0, local mode, report of 2026-10-25: 0 falhas, 0 avisos, 1 pulado (protecao-de-branch); 1 proposal; proposals created as pipeline-check#4 | Monthly review standard (ADR-0013): the program measures, the skill judges |
| 2026-10-24 | Corrective | **First maintenance review: bug-finding tests and four fixes** (`docs/TESTES-AUTOMATIZADOS.md`, `tests/test_bughunt.py`): event headers are collapsed to one line (a newline could forge `owner: user`), GitHub fine-grained, GitLab and Google API tokens count as secrets, international phone numbers count as contact data, a repeated ruling keeps its `supersedes` | The privacy boundary and the file format had gaps no existing test looked at; the check was written from the rules, not from the code |
| 2026-10-24 | Preventive | **`pipeline-check` adopted** ([ADR-0004](adr/0004-program-measures-skill-judges.md)): the shared program (own repository, pinned in `pipeline-check.version`) runs the unit tests once in CI and locally, plus a local pre-push check for code paths | The tests ran only on pushes touching the data paths and nothing blocked a bad push of the tools themselves |
| 2026-10-24 | Preventive | **One list of privacy patterns** (`mem/privacy-patterns.tsv`), read by `validate.py` and copied to the wiki, whose gate compares the copy (issue #3) | Two hand-kept lists had drifted: memory lacked Telegram bot tokens, Google client secrets and `password: value`; the wiki lacked bearer tokens. The union is stricter in both. E-mail stays a per-program policy (memory refuses all, the wiki allows two) | 
