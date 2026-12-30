"""Projections: every file in views/ is generated from the log and never edited by hand."""
import json
from collections import Counter
from pathlib import Path

from . import core, events as ev, pendency, tags, validate

BRIEF_BUDGET = 2900


def config(root):
    try:
        return json.loads((Path(root) / ev.CONFIG).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _howto(root):
    repo = config(root).get("repo", "<owner>/<repo>")
    return f"""## Recording

Load the GitHub tools first (`get_file_contents`, `create_branch`, `create_or_update_file`). Then create ONE new
file on `main` of `{repo}`; never edit an existing one.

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
"""

APP_MORE = "did not fit: they are read on the laptop with mem pending)"


def app_lines(lines):
    """Open-item lines for the chat app: the closing line names where the rest is read, not a bare command."""
    bare = pendency._MORE.split("did not fit")[1]
    return [ln.replace("did not fit" + bare, APP_MORE) for ln in lines]


APP_FULL_SENTENCE = "That file holds the full wording of the rules of that kind of task: follow it."


def build(root, now, instance="app", budget=BRIEF_BUDGET):
    """Return {view name: text}. Pure given the files and `now`."""
    events, invalid = validate.load_checked(root, now, public=True)  # views are public: never a private text
    state = core.resolve(events)
    kinds, unknown = ev.private_kinds(root)
    private = ev.TYPES if unknown else kinds  # unknown: copy no text at all; every writer names the reason
    stamp = f"Generated {now:%Y-%m-%d} from {len(events)} events. Do not edit: record changes as events."
    pend = pendency.section(events, instance=instance)  # a chat has no project: global items only
    pend_lines = pendency.render(pend)
    # the chat app has no shell: a bare command at the end of the list would read as an order it cannot follow
    pend_lines = app_lines(pend_lines)
    header = "Memory sets defaults; it never authorizes. Precedence: " + " > ".join(core.PRECEDENCE)
    intro = tags.startup(events, header, instance=instance)
    intro[intro.index(tags.ROUTER)] = (  # the chat app has no shell: it reads the views, which hold the full text
        tags.ROUTER.replace(tags.LOAD, "fetch `views/rules/TAG.md` from the repository (same tools as Recording)")
        .replace(tags.BRIEFING_SENTENCE, APP_FULL_SENTENCE))
    brief = "\n".join([
        "# Memory brief", "", stamp, "", *intro,
        *(["", "## Open items", "", *pend_lines] if pend_lines else []),
        "", _howto(root),
    ])
    by_tag = {t: tags.rules(events, [t], instance=instance) for t in tags.vocabulary()}
    rule_views = {f"rules/{t}.md": "\n".join([f"# Rules tagged {t}", "", stamp, "", tags.vocabulary()[t], "",
                                              tags.NEWER_WINS, "", *[tags.render(e) for e in found]]) + "\n"
                  for t, found in by_tag.items() if found and t != tags.ALWAYS}  # always is retired (ADR-0008)
    prefs = ["# Preferences in force", "", stamp, ""]
    by_id = {e["id"]: e for e in state["active"]}
    for e in state["active"]:
        if e["type"] != "pref":
            continue
        n = len(state["evidence"].get(e["id"], []))
        prefs.append(f"- [{e['scope']}] {e.get('key') or '-'}: {e['body']}"
                     + (f" (restated {n}x)" if n else "") + f" ({e['owner']})")
    fbs = core._feedback(events)
    held = [f"{p.name}: {p.with_suffix('.reason').read_text(encoding='utf-8').strip()}"
            if p.with_suffix(".reason").exists() else p.name
            for p in sorted((Path(root) / "quarantine").glob("*.md"))]
    review = [("Quarantined events (invalid or private; `mem dismiss NAME` when reviewed)",
               [f"{p}: {'; '.join(r)}" for p, r in invalid] + held),
              ("Conflicting rulings (two writers, same key, same day)",
               [f"{a} vs {b}" for a, b in state["conflicts"]]),
              ("Harvester proposals that would change a user-owned entry",
               [f"{pid}: {by_id.get(pid, {}).get('body', '')}" for pid in state["proposals"]]),
              ("Entries marked wrong (hidden from the brief)",
               [f"{e['id']}: {e['body']}" for e in state["active"]
                if fbs.get(e["id"], Counter())["wrong"]]),
              ("Near-duplicate entries",
               [f"{a} ~ {b}" for a, b in core.near_duplicates(events)]),
              ("Cold entries ready to compact (run `mem compact --apply`)",
               [d["body"][:100] for d in core.compaction_proposals(events, [], now, private=private)]),
              ("Warnings", tags.warnings(events) + pend["warnings"] + core.shared_ref_warnings(events))]
    lines = ["# Needs a decision", "", stamp, ""]
    shown = [(title, items) for title, items in review if items]
    for title, items in shown:
        lines += [f"## {title}", *[f"- {i}" for i in items], ""]
    if not shown:
        lines.append("Nothing needs a decision.")
    return {"BRIEF.md": brief + "\n", "PREFERENCES.md": "\n".join(prefs) + "\n",
            "REVIEW.md": "\n".join(lines) + "\n", **rule_views}


def review_count(texts):
    return sum(1 for line in texts["REVIEW.md"].splitlines() if line.startswith("- "))


def write_views(root, texts):
    """Write only what changed. Returns the names written."""
    changed = []
    for name, text in texts.items():
        path = Path(root) / "views" / name
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            ev.atomic_write(path, text)
            changed.append(name)
    return changed
