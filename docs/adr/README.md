# Architecture decision records

One short file per structural decision (format: [MADR](https://adr.github.io/madr/), trimmed; template
`0000-template.md`). `docs/DESIGN.md` describes how the system works now; an ADR says why, what was rejected and
what must stay true. An accepted ADR is never rewritten: a new decision supersedes it.

| ADR | Decision | Status |
|---|---|---|
| [0001](0001-record-decisions.md) | Record architecture decisions as ADRs | accepted |
| [0002](0002-event-log.md) | One append-only event log folded by a pure function, instead of a protocol | accepted (reconstructed) |
| [0003](0003-roles-and-boundaries.md) | Roles of Giovanni and the Claude instances; workflow-memory is their only shared interface | accepted |
| [0004](0004-program-measures-skill-judges.md) | A program measures and blocks, a skill judges and proposes | accepted |
| [0005](0005-trim-startup-brief.md) | Trim the startup brief and split memory by tool | accepted |
| [0006](0006-clock-skew.md) | An event can never be later than the moment it is read | accepted |
| [0007](0007-rule-tags.md) | Rules are fetched by the kind of task (rule tags) | accepted |
| [0008](0008-router-rules-as-modules.md) | Rules are modules; the one standing order is to route each message to its tags | accepted |
| [0009](0009-private-entries-encrypted.md) | Private entries are encrypted in a public repository | accepted |
| [0010](0010-briefings-before-full-text.md) | Every memory output is a briefing first; the full text is fetched on demand | accepted |
| [0011](0011-data-checks-never-block-the-rebuild.md) | Checks on the real log never block the rebuild; an untagged user rule is refused when written | proposed |
| [0012](0012-parallel-sessions-of-one-project.md) | Parallel sessions of one project: older rules of a topic are shown beside newer ones, and targets resolve | proposed |
