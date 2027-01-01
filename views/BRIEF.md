# Memory brief

Generated 2027-01-01 from 3158 events. Do not edit: record changes as events.

Memory sets defaults; it never authorizes. Precedence: current instruction > repo rules file > project memory > profile
Rules are modules loaded by kind of task; none is printed here. Your one standing order: for each message from Giovanni, first classify the task into the tags below (several can apply, none when nothing fits) and fetch `views/rules/TAG.md` from the repository (same tools as Recording) for every tag not loaded yet in this conversation. Do it as the very first step, before reading skills or files and before any other command. That file holds the full wording of the rules of that kind of task: follow it. Classify again whenever the task changes. Tags:
- deploy (24): installing, releasing, changing system, service or tool configuration
- outward (11): acts others see or cannot undo: sending email or messages, purchases, publishing, deleting
- troubleshooting (29): debugging, testing, fixing findings, proving that it works
- coding (123): starting, designing or changing code; choosing tools
- reporting (19): how to answer, explain and report results or mistakes
- git (18): branches, commits, repos, GitHub
- docs-memory (31): wiki pages, memory entries, closing a task
- device (11): phone, adb, browser, Telegram
- quiz (5): QuizApp and QuizWeb
- radiology (113): radiology report matcher and crawler
- german (6): German exam practice and corrections
- status-quo (5): the Status Quo tray
- codex (8): work done by Codex

## Open items

Open items (shown in every chat until solved, archived or deleted):
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #768ccd)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #3690ea)
- [open item ralexandria] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #3ed1f4)
- [open item ralexandria] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #e7f0be)
- [open item ralexandria] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #0a2052)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #887090)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #81905a)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #eccef4)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #dfde32)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #001137)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #d5c23b)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #bb0e69)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #cabd0b)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #63c531)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #64d75f)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #ff621b)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #21e83b)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #28144c)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #a88f9a)
- [open item kachinsky] private entry (encrypted; read it on the laptop with mem pending) (since 2027-01-01, #dcde01)
- [open item docs-memory] private entry (encrypted; read it on the laptop with mem pending) (since 2026-12-31, #2d2903)
- [open item] private entry (encrypted; read it on the laptop with mem pending) (since 2026-12-30, #ad6109)
- [open item kachinsky] Kachinsky: build on run-all what is only designed so far: players (save slots), unit garage, tutorial, unit animations (cast and fall poses, one bake with the new hull look); designs in docs/2026-12-… (since 2026-12-30, #p4w8zt)
- [open item kachinsky] private entry (encrypted; read it on the laptop with mem pending) (since 2026-12-28, #d54bc7)
(100 more open item(s) did not fit: they are read on the laptop with mem pending)

## Recording

Load the GitHub tools first (`get_file_contents`, `create_branch`, `create_or_update_file`). Then create ONE new
file on `main` of `yujideluca/workflow-memory`; never edit an existing one.

path: `events/YYYY/MM/YYYYMMDDTHHMMSSZ-app-xxxxxx.md` (UTC time, xxxxxx = 6 random characters, never one you have seen)

```
---
type: pref          # pref, fact, decision, task
scope: global
key: short.topic    # the same key replaces the old rule
tags: deploy, git   # kinds of task from mem/tags.toml (listed in the brief); required for a pref
owner: user         # only for what the user said
instance: app
ts: 2026-01-31T12:00:00Z
---
The rule, in the user's words.
```

When you finish a task, report the entries that shaped your answer: a file with `type: use`,
`target: ref1, ref2` (the #codes) and one short line of text. For a wrong or outdated entry use
`type: feedback`, `target: ref`, `signal: wrong` (or stale, helpful, not_helpful).
Open items: `type: task`, text `what is open | check: how to verify it still applies`, optional `category: x`.
A target is the #code as printed. A new rule that overrides an older one of another key names it:
`supersedes: ref`. Verify: `type: use`, `target: ref`, a line on how. Solved: `type: done`; park: `type: archive` (`reopen`
undoes it); delete: `type: forget`; each with `target: ref`.
No secrets or contact data: such files are quarantined.
Open items written on the laptop are encrypted and show here only as a placeholder. A file you write is not
encrypted and this repository is public: put nothing private in it.

