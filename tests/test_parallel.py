"""Several sessions on one project at once (ADR-0012).

Found 2026-12-30 with three Kachinsky sessions (two cloud, one on the laptop) writing to the memory in parallel:
- an older rule stayed in force beside the newer one that overrides it, because each session recorded Giovanni's
  words under a key of its own (`kachinsky.field-style-anime-pixel` beside `kachinsky.field-look`, which rejects
  it); every session loading `views/rules/coding.md` got both;
- targets written by the chat app as `#3f7bed`, by a key, or by a short ref that another file repeats reached
  nothing, so a `use`, `done` or `forget` was silently lost.
"""
from datetime import timedelta

from mem import core, events as ev, project, tags
from tests.test_system import NOW, Tmp, mk


def later(minutes):
    return NOW + timedelta(minutes=minutes)


class Targets(Tmp):
    def test_a_hash_ref_reaches_its_entry(self):
        task = mk(id="20261018T120000Z-code-3f7bed", type="task", key=None, body="build it | check: log")
        done = mk(id="20261018T121000Z-app-aaaaaa", type="done", key=None, body="", target="#3f7bed",
                  ts=later(10))
        active, _ = core.fold([task, done])
        self.assertEqual(active, [])

    def test_a_key_reaches_the_newest_ruling_of_that_key(self):
        old = mk(id="20261018T120000Z-code-aaaaaa", key="kachinsky.look", body="anime pixel")
        new = mk(id="20261018T130000Z-code-bbbbbb", key="kachinsky.look", body="calm futuristic", ts=later(60))
        use = mk(id="20261018T140000Z-app-cccccc", type="use", key=None, body="read it",
                 target="kachinsky.look", ts=later(120))
        self.assertEqual(core.uses_from([old, new, use]), [dict(target=new["id"], ts=use["ts"])])

    def test_a_key_never_reaches_a_ruling_written_after_the_target(self):
        old = mk(id="20261018T120000Z-code-aaaaaa", key="quiz.spacing", body="three days")
        forget = mk(id="20261018T130000Z-code-bbbbbb", type="forget", key=None, body="", target="quiz.spacing",
                    ts=later(60))
        again = mk(id="20261019T120000Z-migration-cccccc", key="quiz.spacing", body="three days, ten minutes",
                   ts=later(60 * 24))
        active, _ = core.fold([old, forget, again])
        self.assertEqual([e["id"] for e in active], [again["id"]])

    def test_a_ref_shared_with_control_events_reaches_the_one_entry(self):
        rule = mk(id="20261018T120000Z-app-k7q2vd", key="german.fsp", body="correction first")
        use1 = mk(id="20261017T120000Z-app-k7q2vd", type="use", key=None, body="x", target="zzzzzz",
                  ts=NOW - timedelta(days=1))
        fb = mk(id="20261018T130000Z-app-dddddd", type="feedback", key=None, body="", target="k7q2vd",
                signal="wrong", ts=later(60))
        got = [e for e in core.normalize([rule, use1, fb]) if e["type"] == "feedback"][0]
        self.assertEqual(got["target"], rule["id"])

    def test_a_ref_of_one_rule_in_several_scopes_forgets_it_everywhere(self):
        a = mk(id="20261018T110000Z-harvester-9ba9a0", key="auto.x", body="noise", owner="harvester",
               instance="harvester", scope="project:a", ts=later(-60))
        b = mk(id="20261018T110500Z-harvester-9ba9a0", key="auto.x", body="noise", owner="harvester",
               instance="harvester", scope="project:b", ts=later(-55))
        forget = mk(id="20261018T120000Z-code-eeeeee", type="forget", key=None, body="", target="9ba9a0")
        c = mk(id="20261020T110000Z-harvester-9ba9a0", key="auto.x", body="noise", owner="harvester",
               instance="harvester", scope="project:c", ts=later(60 * 47))
        active, _ = core.fold([a, b, forget, c])
        self.assertEqual([e["id"] for e in active], [c["id"]])  # written after the forget: not what it meant

    def test_two_rulings_sharing_a_ref_stay_unresolved_and_are_reported(self):
        a = mk(id="20261018T110000Z-app-q7m2xk", key="one", body="first rule")
        b = mk(id="20261019T110000Z-app-q7m2xk", key="two", body="second rule", ts=later(60 * 24))
        forget = mk(id="20261019T120000Z-app-ffffff", type="forget", key=None, body="", target="q7m2xk",
                    ts=later(60 * 25))
        active, _ = core.fold([a, b, forget])
        self.assertEqual({e["id"] for e in active}, {a["id"], b["id"]})  # never guess which one was meant
        warning = core.shared_ref_warnings([a, b, forget])
        self.assertEqual(len(warning), 1)
        self.assertIn("#q7m2xk", warning[0])

    def test_order_still_never_matters(self):
        task = mk(id="20261018T120000Z-code-3f7bed", type="task", key=None, body="build it | check: log")
        done = mk(id="20261018T121000Z-app-aaaaaa", type="done", key=None, body="", target="#3f7bed",
                  ts=later(10))
        self.assertEqual(core.fold([task, done]), core.fold([done, task]))


class TopicOfManySessions(Tmp):
    def put(self, e):
        ev.write(self.root, e)

    def test_rule_modules_show_the_day_and_say_the_newer_rule_wins(self):
        self.put(mk(id="20261018T120000Z-code-aaaaaa", key="kachinsky.field-style", tags=["coding"],
                    body="all fields are drawn as anime pixel art"))
        self.put(mk(id="20261019T120000Z-code-bbbbbb", key="kachinsky.field-look", tags=["coding"],
                    body="rejected the anime pixel fields; take StarCraft II maps as the basis",
                    ts=later(60 * 24)))
        texts = project.build(self.root, later(60 * 25))
        coding = texts["rules/coding.md"]
        self.assertIn(tags.NEWER_WINS, coding)
        self.assertIn("(#aaaaaa, 2026-10-18)", coding)
        self.assertIn("(#bbbbbb, 2026-10-19)", coding)

    def test_adding_a_rule_names_older_rules_of_the_topic_it_may_override(self):
        self.put(mk(id="20261018T120000Z-code-aaaaaa", key="kachinsky.field-style", tags=["coding"],
                    body="all Kachinsky fields are drawn as anime pixel art with landmarks"))
        self.put(mk(id="20261018T120500Z-code-cccccc", key="kachinsky.menus", tags=["coding"],
                    body="menu screens use 90 percent of the screen"))
        code, _, err = self.run_cli("add", "--type", "pref", "--owner", "user", "--key", "kachinsky.field-look",
                                    "--tags", "coding",
                                    "rejected all anime pixel Kachinsky fields with landmarks; StarCraft maps")
        self.assertEqual(code, 0)
        self.assertIn("#aaaaaa", err)
        self.assertNotIn("#cccccc", err)
        self.assertIn("--supersedes", err)

    def test_a_restatement_with_supersedes_retires_the_older_rule_of_another_key(self):
        old = mk(id="20261018T120000Z-code-aaaaaa", key="kachinsky.field-style", body="anime pixel art")
        new = mk(id="20261019T120000Z-code-bbbbbb", key="kachinsky.field-look", body="StarCraft II maps",
                 ts=later(60 * 24))
        again = mk(id="20261019T130000Z-code-cccccc", key="kachinsky.field-look", body="StarCraft II maps",
                   supersedes=["aaaaaa"], ts=later(60 * 25))
        active, _ = core.fold([old, new, again])
        self.assertEqual([e["id"] for e in active], [new["id"]])  # the line keeps its first file


class SharedRefsInReview(Tmp):
    def test_review_lists_a_ref_two_rulings_share(self):
        ev.write(self.root, mk(id="20261018T110000Z-app-q7m2xk", key="one", body="first rule", tags=["coding"]))
        ev.write(self.root, mk(id="20261019T110000Z-app-q7m2xk", key="two", body="second rule", tags=["coding"],
                               ts=later(60 * 24)))
        review = project.build(self.root, later(60 * 25))["REVIEW.md"]
        self.assertIn("#q7m2xk names 2 entries", review)

