# workflow-memory (for Codex working in this repo)

Principles and what enforces each (decisions and alternatives: `docs/adr/`):
1. Events are append-only: CI job `append-only` in `.github/workflows/mem.yml` (ADR-0002).
2. Views are derived: `test_check_fails_when_a_view_was_edited_by_hand`, rebuilt by CI on every push.
3. Delivery order never matters: `test_order_independent_and_idempotent`, `test_forget_is_order_independent`.
4. Giovanni's own words outrank the harvester: `test_harvester_never_rewrites_user_owned_entry`.
5. No secrets or contact data: `test_privacy_boundary`; invalid events are quarantined.
6. Private entries (open items, use notes, notes) are encrypted in their files and never reach `views/`: `tests/test_seal.py` (ADR-0009).
7. This repo is the only interface between the agent instances (Claude and Codex); no new protocol (ADR-0003).
8. **Errors are loud** (`code.fail-loud`): an error from outside (file, network, user, another program) is returned as a named error value and never stops the program; a state our own code guarantees is checked by an assert that stays on in the shipped program (Python: `raise AssertionError`, never the `assert` statement, which `-O` removes; Shell: `set -euo pipefail` and `exit 1` with a message), whose message names the condition, never data read from a file. A default that replaces a failed operation carries `default-ok: <reason>` on the same line, otherwise the failure is named and reported. The only assert that may be dropped is one in a measured hot loop, with the assert once before the loop (`assert-ok: <measurement>`). Checked by `[code_rules]` in `pipeline-check.toml` (a text search; `??`, `||`, `?:`, `or`, `.get(k, default)` and catch-all branches are left to review).
9. **Abstraction comes late** (`code.abstraction-late`): an interface (trait, interface, behaviour, protocol, base class, record of functions) is written only for two real implementations, or one plus a test stand-in for an outside system, and names its two users in a comment; similar code inside this repository is merged at its third occurrence, not its second (a tool two projects use still lives once, in its own repository); the ADR for a new package or layer names what would not work today without it. Checked by the monthly architecture review.
10. **Files are split by meaning** (`code.files-by-meaning`): a file is split when its parts are read and changed separately, not because it reached a line count; the entry function of a program names its steps in order and holds no detail. The file-length limit (`max_file_lines`) only warns. Checked by that warning and by review.
11. **An unclear structure comes from a trial** (`work.structure-from-trial`): a time-limited throwaway trial, language asked first, in a scratch folder outside `main`, never merged and then deleted, its result one paragraph in `DESIGN.md`; requirements about behaviour still come before the code. Every limit in `pipeline-check.toml` says which damage it prevents. At 5,000 and 10,000 lines the monthly review asks which early decision we would take differently today, each answer a `debt` issue. Checked by the monthly review.
A structural change gets an ADR (`docs/adr/0000-template.md`) in the same commit.

- This repo is the memory itself. `events/` is append-only: never edit or delete an event file; record a change as a new event (`bin/mem add ... --supersedes ID`, `bin/mem forget ID`).
- `views/` is generated. Never edit it by hand; run `bin/mem build` (CI checks it with `build --check`).
- Code quality: `tools/pipeline-check.sh` (Rust, own repository `yujideluca/pipeline-check` pinned in `pipeline-check.version`; limits in `pipeline-check.toml`, ADR-0004) runs `tools/quality_gate.sh` and the fitness checks; CI job `gate` runs it. Rust is the one non-Python tool here, Giovanni's choice.
- Standard library only (for `mem/`), with one exception: `cryptography`, imported only where the key of the private entries exists (ADR-0009). Run the tests before any change: `python3 -m unittest discover -s tests -t .`
- Never force-push. Never put secrets or contact data in an event; the validator quarantines them. There is no automatic health-vocabulary filter, by Giovanni's decision.
- Design, invariants and known limits: `docs/DESIGN.md`.
