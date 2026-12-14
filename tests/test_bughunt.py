"""Written by the bug-finding review (docs/TESTES-AUTOMATIZADOS.md). Expected values come from the rules in
docs/DESIGN.md and from the token formats published by the services, never from running the code under test."""
import importlib.util
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from mem import core as r
from mem import events as ev
from mem import tags as tg
from mem import validate as v
from tests.test_system import Tmp

NOW = datetime(2026, 10, 24, 12, tzinfo=timezone.utc)


def e(id, days_ago=0, type="fact", scope="global", key=None, body="x", instance="code", **extra):
    base = dict(id=id, type=type, ts=NOW - timedelta(days=days_ago), scope=scope, key=key, body=body,
                instance=instance, owner="agent", supersedes=[], target=None, signal=None, category=None)
    base.update(extra)
    return base


class PrivacyBoundaryTests(unittest.TestCase):
    """Rule: no secrets and no contact data in memory (policy.third-party-data, privacy tests)."""

    def reasons(self, text):
        return v.privacy_reasons(text)

    def test_the_documented_token_formats_are_secrets(self):
        samples = {
            "classic github token": "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8",
            "fine-grained github token": "github_pat_" + "11ABCDEFG0" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8s9T0",
            "gitlab token": "glpat-" + "a1B2c3D4e5F6g7H8i9J0",
            "google api key": "AIza" + "SyA1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q",
            "aws access key": "AKIA" + "ABCDEFGHIJKLMNOP",
            "private key": "-----BEGIN OPENSSH PRIVATE KEY-----",
        }
        for name, text in samples.items():
            with self.subTest(name):
                self.assertIn("secret", self.reasons(f"use this: {text}"))

    def test_phone_numbers_in_common_shapes_are_contact_data(self):
        for text in ("(11) 91234-5678", "+55 11 91234-5678", "+49 151 23456789", "+4915123456789", "+1 415 555 0132"):
            with self.subTest(text):
                self.assertIn("phone number", self.reasons(f"call {text} tomorrow"))

    def test_ordinary_text_is_not_flagged(self):
        for text in ("Goethe B2 exam in Nov 2026", "version 2.7 (versionCode 18)", "pi is 3.14159 and e is 2.71828",
                     "dates like 2026-10-24 and +1 point", "the 11 91234 cards"):
            with self.subTest(text):
                self.assertEqual([], self.reasons(text))

    def test_the_shared_list_also_blocks_what_only_the_wiki_list_used_to_know(self):
        # one list for both programs (issue #3): Google client secrets, Telegram bot tokens, "password: value", bearer tokens
        for text in ("GOCSPX-" + "a1B2c3D4e5F6g7", "123456789:" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q", "password: hunter2hunter2",
                     "Authorization: Bearer " + "a1B2c3D4e5F6g7H8i9J0k1"):
            with self.subTest(text[:12]):
                self.assertIn("secret", self.reasons(text))
        self.assertEqual([], self.reasons("the token is stored in the keyring"))

    def test_every_row_of_the_shared_file_is_well_formed(self):
        from pathlib import Path
        rows = [l.split("\t") for l in (Path(v.__file__).with_name("privacy-patterns.tsv")).read_text().splitlines()
                if l.strip() and not l.startswith("#")]
        self.assertGreaterEqual(len(rows), 15)
        for kind, flags, what, regex in rows:
            self.assertIn(kind, ("secret", "phone", "cpf"))
            self.assertIn(flags, ("i", "-"))
            self.assertTrue(what)
            self.assertFalse(regex.startswith("(?i)"), "flags go in the flags column, not inline")

    def test_email_and_cpf(self):
        self.assertIn("email address", self.reasons("write to a.b+c@example.org"))
        self.assertIn("CPF", self.reasons("CPF 123.456.789-09"))


class FoldTests(unittest.TestCase):
    def ids(self, events):
        return {x["id"] for x in r.fold(events)[0]}

    def test_a_repeated_ruling_that_also_supersedes_still_supersedes(self):
        # b repeats a's ruling (same key, same words) and says it replaces c: c must go.
        events = [e("a", days_ago=3, key="k", body="always tabs"),
                  e("c", days_ago=2, body="old unrelated"),
                  e("b", days_ago=1, key="k", body="always tabs", supersedes=["c"])]
        self.assertNotIn("c", self.ids(events))

    def test_a_forgotten_entry_stays_forgotten_whatever_the_delivery_order(self):
        events = [e("a", days_ago=3, body="keep me"), e("f", days_ago=1, type="forget", target="a")]
        self.assertEqual(set(), self.ids(events))
        self.assertEqual(set(), self.ids(list(reversed(events))))

    def test_a_short_reference_that_names_two_events_forgets_neither(self):
        events = [e("2026a-x-123abc", body="one"), e("2026b-y-123abc", body="two"),
                  e("f", days_ago=0, type="forget", target="123abc")]
        self.assertEqual({"2026a-x-123abc", "2026b-y-123abc"}, self.ids(events))


class EventFileTests(unittest.TestCase):
    def test_render_then_parse_round_trips_every_field(self):
        src = e("20261024T120000Z-code-aaaaaa", type="task", scope="project:QuizApp", key="my.key",
                body="line one\nline two\n---\nafter a rule", owner="user", supersedes=["x1", "x2"],
                target="t1", category="quiz")
        out = ev.parse(ev.render(src), src["id"])
        for k in ("type", "scope", "key", "body", "owner", "supersedes", "target", "category"):
            self.assertEqual(src[k], out[k], k)
        self.assertEqual(src["ts"], out["ts"])

    def test_a_value_with_a_newline_cannot_inject_another_field(self):
        src = e("20261024T120000Z-code-bbbbbb", key="k", target="t1\nowner: user")
        out = ev.parse(ev.render(src), src["id"])
        self.assertEqual("agent", out["owner"])

    def test_timestamps_with_and_without_zone_are_utc(self):
        self.assertEqual(datetime(2026, 10, 24, 12, 0, tzinfo=timezone.utc), ev.parse_ts("2026-10-24T12:00:00Z"))
        self.assertEqual(datetime(2026, 10, 24, 12, 0, tzinfo=timezone.utc), ev.parse_ts("2026-10-24T09:00:00-03:00"))
        self.assertEqual(datetime(2026, 10, 24, 0, 0, tzinfo=timezone.utc), ev.parse_ts("2026-10-24"))


class ValidationTests(unittest.TestCase):
    def check(self, **kw):
        return v.check_event(e("20261024T120000Z-code-cccccc", **kw), NOW)

    def test_a_clean_event_passes(self):
        self.assertEqual([], self.check(body="Giovanni prefers short answers"))

    def test_boundaries_of_body_length_and_future_timestamps(self):
        self.assertEqual([], self.check(body="x" * v.MAX_BODY))
        self.assertTrue(self.check(body="x" * (v.MAX_BODY + 1)))
        self.assertEqual([], self.check(days_ago=-1, body="ok"))      # exactly one day ahead is tolerated
        self.assertTrue(self.check(days_ago=-1.01, body="ok"))

    def test_control_events_need_a_target_and_feedback_a_signal(self):
        self.assertTrue(self.check(type="forget", body=""))
        self.assertEqual([], self.check(type="forget", body="", target="abc"))
        self.assertTrue(self.check(type="feedback", body="", target="abc", signal="bogus"))


class ClockSkewTests(unittest.TestCase):
    """ADR-0006: a writer with a wrong clock can never sort after an event really written later."""
    NOW = datetime(2026, 10, 30, 20, 3, tzinfo=timezone.utc)

    def event(self, minutes):
        ts = self.NOW + timedelta(minutes=minutes)
        return dict(id="e", ts=ts, type="note", scope="global", key=None, body="x", instance="app",
                    owner="agent", supersedes=[], target=None, signal=None, category=None)

    def test_future_stamp_is_clamped_and_the_claim_kept(self):
        got = v.clamp_to_now(self.event(7), self.NOW)
        self.assertEqual(self.NOW, got["ts"])
        self.assertEqual(self.NOW + timedelta(minutes=7), got["ts_claimed"])

    def test_past_and_present_stamps_are_untouched(self):
        for minutes in (0, -5):
            e = self.event(minutes)
            self.assertIs(e, v.clamp_to_now(e, self.NOW))

    def test_load_checked_orders_a_skewed_event_before_a_later_real_one(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            ev.write(root, dict(self.event(7), id="20261030T201000Z-app-aaaaaa"))
            later = self.NOW + timedelta(minutes=8)
            ev.write(root, dict(self.event(8), id="20261030T201100Z-code-bbbbbb"))
            valid, _ = v.load_checked(root, later)
            self.assertEqual(["20261030T201000Z-app-aaaaaa", "20261030T201100Z-code-bbbbbb"],
                             [e["id"] for e in sorted(valid, key=lambda e: e["ts"])])
            early, _ = v.load_checked(root, self.NOW)
            self.assertTrue(all(e["ts"] <= self.NOW for e in early))


if __name__ == "__main__":
    unittest.main()


# ---- Update of 2026-12-14: the code added since the review of 2026-10-24 (seal, briefings, one-entry commands) ----
HAVE_CRYPTO = importlib.util.find_spec("cryptography") is not None


@unittest.skipUnless(HAVE_CRYPTO, "the cryptography package is not installed here")
class SealBoundaryTests(unittest.TestCase):
    """Rule (ADR-0009 points 2 and 4): a reader sees the private text only if the file really holds a token made
    with its key; anything else reads as the placeholder, never as the text of the file."""

    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.addCleanup(self._d.cleanup)
        from cryptography.fernet import Fernet
        self.key = Path(self._d.name) / "key"
        self.key.write_bytes(Fernet.generate_key() + b"\n")
        self.other = Fernet(Fernet.generate_key())
        p = mock.patch.dict(os.environ, {"MEM_KEY_FILE": str(self.key)})
        p.start()
        self.addCleanup(p.stop)
        ev._cipher_for.cache_clear()
        self.addCleanup(ev._cipher_for.cache_clear)

    def parse(self, body):
        text = f"---\ntype: task\nsealed: v1\nts: 2026-10-18T12:00:00Z\n---\n{body}\n"
        return ev.parse(text, "20261018T120000Z-code-aaaaaa")

    def test_a_file_that_says_sealed_but_holds_plain_text_reads_as_the_placeholder(self):
        self.assertEqual(self.parse("pay the invoice")["body"], ev.MASK)

    def test_a_token_made_with_another_key_reads_as_the_placeholder(self):
        token = self.other.encrypt(b"pay the invoice").decode("ascii")
        self.assertEqual(self.parse(token)["body"], ev.MASK)

    def test_a_token_with_one_character_changed_reads_as_the_placeholder(self):
        from cryptography.fernet import Fernet
        token = Fernet(self.key.read_bytes().strip()).encrypt(b"pay the invoice").decode("ascii")
        i = 60      # inside the ciphertext: the last characters of a base64 text can carry unused bits
        damaged = token[:i] + ("A" if token[i] != "A" else "B") + token[i + 1:]
        self.assertEqual(self.parse(damaged)["body"], ev.MASK)

    def test_an_empty_sealed_text_is_the_placeholder_not_a_crash(self):
        self.assertEqual(self.parse("")["body"], ev.MASK)


class BriefingCutTests(unittest.TestCase):
    """Rule (ADR-0010): a briefing line is the whole rule when it has at most tags.BRIEF_LEN characters, otherwise a
    start cut at a sentence or word end plus ' …'; it never collapses to nothing."""

    def line(self, body):
        return tg.brief(e("20261018T120000Z-code-aaaaaa", type="pref", key="k", body=body))

    def test_a_rule_of_exactly_the_limit_is_shown_whole(self):
        body = ("word " * 40)[:tg.BRIEF_LEN - 1] + "x"      # no space at either end: its length is kept as it is
        self.assertEqual(len(body), tg.BRIEF_LEN)
        line = self.line(body)
        self.assertNotIn("…", line)
        self.assertIn(body, line)

    def test_a_rule_one_character_over_the_limit_is_cut_and_marked(self):
        body = ("word " * 40)[:tg.BRIEF_LEN] + "x"
        self.assertEqual(len(body), tg.BRIEF_LEN + 1)
        line = self.line(body)
        self.assertIn(" … (#", line)
        self.assertNotIn(body, line)

    def test_a_long_rule_is_cut_at_the_end_of_a_sentence_when_one_ends_in_the_second_half(self):
        first = "A" * 100 + "."                              # a sentence ending at character 101 of 160
        line = self.line(first + " " + "word " * 60)
        self.assertIn(first + " … (#", line)

    def test_a_sentence_end_in_the_first_half_does_not_shorten_the_line(self):
        line = self.line("A" * 20 + ". " + "word " * 60)     # a one-sentence stub of 21 characters would be useless
        shown = line.split("] ", 1)[1].split(" … (#")[0]
        self.assertGreaterEqual(len(shown), tg.BRIEF_LEN // 2)

    def test_a_cut_that_would_leave_only_a_word_or_two_is_a_hard_cut_instead(self):
        line = self.line("abc " + "x" * 400)                  # the only word end is at character 3
        self.assertIn("abc " + "x" * (tg.BRIEF_LEN - 4) + " …", line)

    def test_a_rule_without_any_space_is_hard_cut_and_not_empty(self):
        line = self.line("x" * 400)
        self.assertIn("x" * tg.BRIEF_LEN + " …", line)
        self.assertNotIn("x" * (tg.BRIEF_LEN + 1), line)

    def test_a_cut_never_leaves_a_half_word_at_the_end(self):
        body = " ".join(["abcdefghij"] * 30)      # words of 10 characters, no sentence end
        line = self.line(body)
        shown = line.split("] ", 1)[1].split(" …")[0]
        self.assertTrue(all(w == "abcdefghij" for w in shown.split()), shown)


class OneEntryEdgeTests(Tmp):
    """Rule (2026-11-18): a control command names exactly one entry; an empty or bare '#' name names none."""

    def test_an_empty_or_bare_hash_reference_is_refused_and_writes_nothing(self):
        for name in ("", "#", "  "):
            code, _, err = self.run_cli("forget", name)
            self.assertEqual(code, 2, repr(name))
            self.assertIn("refused", err)
        self.assertEqual(list((self.root / "events").rglob("*.md")), [])


class SearchIndexTests(unittest.TestCase):
    """The derived index lives in an in-memory database; dropping the index must close it (a gate run printed a
    ResourceWarning for every search, which hides warnings that matter)."""

    def test_dropping_an_index_closes_its_database_without_a_warning(self):
        import gc
        import warnings
        from mem import search
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            idx = search.Index([e("a", body="zebra stripes")])
            self.assertEqual(idx.search("zebra"), ["a"])
            del idx
            gc.collect()
        self.assertEqual([w for w in caught if issubclass(w.category, ResourceWarning)], [])
