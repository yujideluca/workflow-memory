"""Private entries: the text of an open item, a use note or a note is encrypted in its file (ADR-0009).

The repository is public. What must hold: the plain text never reaches a file under events/ or views/; a reader
without the key (the CI job, the chat app) still gets a valid entry with a placeholder text; and the views are the
same whether or not the builder has the key, so the laptop and the CI job never disagree about them.
"""
import importlib.util
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from mem import core, events as ev, pendency as pd, project, validate
from tests.test_system import Tmp, NOW, mk

HAVE = importlib.util.find_spec("cryptography") is not None
SECRET = "Call the translator about the sworn translation | check: look in the mail"


@unittest.skipUnless(HAVE, "the cryptography package is not installed here")
class SealedMemory(Tmp):
    """A temporary memory with a test key that seals task, use and note."""

    def setUp(self):
        super().setUp()
        self.key = Path(self._d.name) / "key"
        self.none = Path(self._d.name) / "no-key-here"
        self.use_key(self.key)
        self.assertEqual(self.run_cli("key", "init")[0], 0)
        (self.root / "mem.json").write_text(json.dumps({"seal": ["task", "use", "note"]}))

    def use_key(self, path):
        p = mock.patch.dict(os.environ, {"MEM_KEY_FILE": str(path)})
        p.start()
        self.addCleanup(p.stop)

    def files(self, sub="events"):
        return "\n".join(p.read_text() for p in sorted((self.root / sub).rglob("*.md")))


@unittest.skipUnless(HAVE, "the cryptography package is not installed here")
class Seal(SealedMemory):
    def test_key_init_makes_a_private_file_once(self):
        self.assertEqual(self.key.stat().st_mode & 0o777, 0o600)
        before = self.key.read_bytes()
        self.assertEqual(self.run_cli("key", "init")[0], 0)
        self.assertEqual(self.key.read_bytes(), before, "an existing key is never replaced")

    def test_a_task_is_written_encrypted_and_read_back_with_the_key(self):
        code, _, err = self.run_cli("task", "--check", "look in the mail", "Call the translator about the sworn translation")
        self.assertEqual(code, 0, err)
        self.assertIn("sealed: v1", self.files())
        self.assertNotIn("translator", self.files())
        events, bad = ev.load(self.root)
        self.assertEqual(bad, [])
        self.assertIn("translator", events[0]["body"])
        self.assertTrue(events[0]["sealed"])
        self.assertIn("translator", self.run_cli("pending")[1])

    def test_a_rule_stays_readable_by_everyone(self):
        self.assertEqual(self.run_cli("add", "--type", "pref", "--key", "pm", "use pnpm")[0], 0)
        self.assertIn("use pnpm", self.files())
        self.assertNotIn("sealed", self.files())

    def test_without_the_key_the_entry_is_valid_and_shows_a_placeholder(self):
        self.run_cli("task", "--check", "look in the mail", "Call the translator")
        for other in (self.none, None):
            if other is None:  # a different key: must not crash, must not decrypt
                other = Path(self._d.name) / "other"
                self.use_key(other)
                self.run_cli("key", "init")
            self.use_key(other)
            events, invalid = validate.load_checked(self.root, NOW)
            self.assertEqual(invalid, [])
            self.assertEqual(events[0]["body"], ev.MASK)
            self.assertEqual(pd.section(events)["warnings"], [])

    def test_without_the_key_nothing_private_is_written(self):
        self.use_key(self.none)
        code, out, err = self.run_cli("task", "--check", "x", "Call the translator")
        self.assertEqual(code, 2)
        self.assertIn("key", err)
        self.assertEqual(self.files(), "")

    def test_views_never_hold_the_text_and_do_not_depend_on_the_key(self):
        self.run_cli("task", "--check", "look in the mail", "Call the translator")
        self.run_cli("task", "--check", "look in the mail", "Call the translator again")
        self.run_cli("add", "--type", "pref", "--key", "pm", "use pnpm")
        with_key = project.build(self.root, NOW)
        self.assertNotIn("translator", "\n".join(with_key.values()))
        self.assertIn(ev.MASK.split(" | ")[0], with_key["BRIEF.md"])
        self.assertNotIn("Near-duplicate", with_key["REVIEW.md"])
        self.use_key(self.none)
        self.assertEqual(project.build(self.root, NOW), with_key)

    def test_a_private_entry_is_never_copied_into_a_digest_or_compared(self):
        old = NOW.replace(year=NOW.year - 1)
        notes = [dict(mk(id=f"20251018T120000Z-code-n{n:05d}", type="note", key=None, body=SECRET, ts=old), sealed=True)
                 for n in range(2)]
        self.assertEqual(core.compaction_proposals(notes, [], NOW), [])
        self.assertEqual(core.near_duplicates(notes), [])
        plain = [dict(n, sealed=False) for n in notes]
        self.assertTrue(core.compaction_proposals(plain, [], NOW))

    def test_a_private_entry_cannot_carry_a_key(self):
        e = dict(mk(type="task", key="translation", body=SECRET), sealed=True)
        self.assertTrue(any("private" in w for w in validate.check_event(e, NOW)))

    def test_a_use_note_is_encrypted_too(self):
        self.run_cli("add", "--type", "pref", "--key", "pm", "use pnpm")
        ref = core.ref(ev.load(self.root)[0][0]["id"])
        code, _, err = self.run_cli("use", ref, "--note", "asked the translator")
        self.assertEqual(code, 0, err)
        self.assertNotIn("translator", self.files())


@unittest.skipUnless(HAVE, "the cryptography package is not installed here")
class NeverPlain(SealedMemory):
    """No combination of options writes an entry of a private kind in plain text (issue #5)."""

    def refused(self, *argv, needle):
        before = self.files()
        code, out, err = self.run_cli(*argv)
        self.assertEqual(code, 2, out)
        self.assertIn(needle, err)
        self.assertNotIn("translator", err)
        self.assertEqual(self.files(), before, "nothing is written")

    def test_a_private_kind_with_a_key_is_refused(self):
        for kind in ("note", "task"):
            self.refused("add", "--type", kind, "--key", "topic", "Call the translator", needle="drop --key")

    def test_a_memory_whose_private_kinds_cannot_be_read_refuses_to_write(self):
        for broken in ("<<<<<<< HEAD\n", "[]", '{"seal": "note"}', '{"seal": null}', '{"seal": ["notes"]}'):
            (self.root / "mem.json").write_text(broken)
            self.refused("task", "--check", "x", "Call the translator", needle="mem.json")
            self.refused("add", "--type", "note", "Call the translator", needle="mem.json")
            self.refused("key", "status", needle="mem.json")

    def test_the_one_write_function_refuses_a_plain_private_entry(self):
        e = dict(mk(type="note", key=None, body=SECRET), sealed=False)
        with self.assertRaises(ev.Refused):
            ev.write(self.root, e)
        self.assertEqual(self.files(), "")

    def test_without_a_seal_list_a_memory_that_holds_private_entries_refuses_to_write(self):
        self.assertEqual(self.run_cli("task", "--check", "x", "an earlier item")[0], 0)
        for config in (None, '{"repo": "me/mem"}'):
            if config is None:
                (self.root / "mem.json").unlink()
            else:
                (self.root / "mem.json").write_text(config)
            self.refused("task", "--check", "x", "Call the translator", needle="mem.json")
            self.refused("add", "--type", "note", "Call the translator", needle="mem.json")
            self.refused("key", "status", needle="mem.json")

    def test_a_private_file_that_cannot_be_parsed_still_counts(self):
        (self.root / "mem.json").unlink()
        ev.atomic_write(self.root / "events" / "20261001T000000Z-code-aaaaaa.md", "---\nsealed: v1\nno pair\n---\nx\n")
        self.refused("add", "--type", "note", "Call the translator", needle="mem.json")

    def test_a_private_file_with_an_unfinished_header_still_counts(self):
        (self.root / "mem.json").unlink()
        ev.atomic_write(self.root / "events" / "20261001T000000Z-code-aaaaaa.md", "---\ntype: note\nsealed: v1\n")
        self.refused("add", "--type", "note", "Call the translator", needle="mem.json")

    def test_an_empty_seal_list_says_that_nothing_is_private(self):
        self.assertEqual(self.run_cli("task", "--check", "x", "an earlier item")[0], 0)
        (self.root / "mem.json").write_text('{"seal": []}')
        self.assertEqual(self.run_cli("add", "--type", "note", "a public note")[0], 0)
        self.assertIn("a public note", self.files())

    def old_note(self, body):
        old = NOW.replace(year=NOW.year - 1)
        ev.atomic_write(self.root / "events" / "20251018T120000Z-code-aaaaaa.md",
                        ev.render(mk(id="20251018T120000Z-code-aaaaaa", type="note", key=None, body=body, ts=old)))

    def test_compact_reports_a_refusal(self):
        self.old_note("old cold note")
        (self.root / "mem.json").write_text("not json")
        self.refused("compact", "--apply", needle="mem.json")

    def test_compact_says_wrote_only_after_writing(self):
        (self.root / "mem.json").write_text('{"seal": []}')
        self.old_note("old cold note")
        with mock.patch.object(ev, "write", side_effect=ev.Refused("the disk said no")):
            code, out, err = self.run_cli("compact", "--apply")
        self.assertEqual(code, 2, err)
        self.assertNotIn("wrote", out)

    def test_a_private_kind_in_a_plain_file_is_never_copied_into_a_digest(self):
        self.old_note("Call the translator")  # as the chat app or a memory older than ADR-0009 wrote it
        before = self.files()
        code, out, err = self.run_cli("compact", "--apply")
        self.assertEqual((code, out), (0, ""), err)
        self.assertEqual(self.files(), before)
        for config in ('{"seal": ["note"]}', "not json"):
            (self.root / "mem.json").write_text(config)
            self.assertNotIn("Cold entries", project.build(self.root, NOW)["REVIEW.md"], config)
        (self.root / "mem.json").write_text('{"seal": []}')
        self.assertIn("Cold entries", project.build(self.root, NOW)["REVIEW.md"])

    def test_promote_reports_a_refusal(self):
        for n, name in enumerate("ab"):
            stem = f"20261018T1{n}0000Z-harvester-aaaaa{name}"
            e = mk(id=stem, key="pm", body="always use pnpm", scope=f"project:{name}", instance="harvester",
                   owner="harvester", ts=NOW.replace(hour=10 + n))
            ev.atomic_write(self.root / "events" / f"{stem}.md", ev.render(e))
        (self.root / "mem.json").write_text("not json")
        self.refused("promote", needle="mem.json")

    def rule_ref(self):
        self.run_cli("add", "--type", "pref", "--key", "pm", "use pnpm")
        return core.ref(ev.load(self.root)[0][0]["id"])

    def test_the_item_of_a_scope_must_name_an_entry(self):
        self.run_cli("task", "--check", "x", "an item")
        (item,) = ev.load(self.root)[0]
        self.refused("scope", "project:x", "sworn words", needle="no entry")
        self.assertEqual(self.run_cli("scope", "project:x", "#" + core.ref(item["id"]))[0], 0)
        self.assertEqual([e["target"] for e in ev.load(self.root)[0] if e["type"] == "rescope"], [item["id"]])

    def test_what_an_entry_supersedes_must_name_entries(self):
        ref = self.rule_ref()
        for kind in ("note", "pref"):
            self.refused("add", "--type", kind, "--supersedes", f"{ref},translator words", "a new text",
                         needle="--supersedes 2 of 2 names no entry")
        self.assertEqual(self.run_cli("add", "--type", "note", "--supersedes", f" #{ref} ", "a new text")[0], 0)
        self.assertEqual([e["supersedes"] for e in ev.load(self.root)[0] if e["type"] == "note"], [[ref]])

    def test_a_refused_use_report_says_which_ref_is_wrong(self):
        ref = self.rule_ref()
        self.refused("use", f"{ref},pm", needle="ref 2 of 2 names no entry")
        self.refused("use", f"translator,{ref},pm", needle="ref 1, 3 of 3")
        self.refused("use", "pm", needle="a rule key is not a ref")

    def test_the_refs_of_a_use_report_must_name_entries(self):
        self.run_cli("add", "--type", "pref", "--key", "pm", "use pnpm")
        ref = core.ref(ev.load(self.root)[0][0]["id"])
        self.refused("use", "asked the translator", needle="no entry")
        self.refused("use", ref + ",translator", needle="no entry")
        self.assertEqual(self.run_cli("use", "#" + ref)[0], 0)
        self.assertNotIn("translator", self.files())


class WithoutTheLibrary(Tmp):
    def test_a_sealed_file_is_read_as_a_placeholder_where_nothing_can_decrypt(self):
        text = "---\ntype: task\nsealed: v1\nts: 2026-10-18T12:00:00Z\n---\ngAAAAABnot-a-real-token\n"
        with mock.patch.dict(os.environ, {"MEM_KEY_FILE": str(Path(self._d.name) / "none")}):
            e = ev.parse(text, "20261018T120000Z-code-aaaaaa")
        self.assertEqual((e["body"], e["sealed"]), (ev.MASK, True))
        self.assertEqual(validate.check_event(dict(e, owner="agent"), NOW), [])

    def test_a_memory_that_seals_nothing_writes_plain_files_as_before(self):
        self.assertEqual(self.run_cli("task", "--check", "x", "plain item")[0], 0)
        self.assertIn("plain item", "\n".join(p.read_text() for p in (self.root / "events").rglob("*.md")))
