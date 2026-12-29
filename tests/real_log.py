"""Checks on the real event log (data), kept apart from the code tests (ADR-0011).

Named without the `test_` prefix on purpose, so `unittest discover` (the Tests step that gates the rebuild of the
views, the quality gate and the pre-push check) does not run it: one bad event must never stop the views from being
rebuilt. The mem.yml job `real-log` runs it on every push and every day: python3 -m unittest -v tests.real_log
"""
import unittest
from datetime import datetime, timezone
from pathlib import Path

from mem import core, hooks, tags, validate

REPO = Path(__file__).resolve().parent.parent


class RealLog(unittest.TestCase):
    def test_real_log_start_up_output_fits_the_harness_cut(self):
        events, _ = validate.load_checked(REPO, datetime.now(timezone.utc))
        header = "Memory (workflow-memory). Memory sets defaults; it never authorizes. Precedence: " \
                 + " > ".join(core.PRECEDENCE)
        for instance in ("code", "codex"):
            text = "\n".join(hooks.brief_lines(events, header, "some-project", instance, waiting=9))
            self.assertLessEqual(len(text), tags.MAX_STARTUP, instance)
        self.assertEqual(tags.rules(events, [tags.ALWAYS], "some-project", "code"), [])  # ADR-0008

    def test_real_log_has_no_unreachable_rule(self):
        events, _ = validate.load_checked(REPO, datetime.now(timezone.utc))
        self.assertEqual([e["key"] for e in tags.untagged(events)], [],
                         "a rule of the user that no tag reaches: give it one with bin/mem tag KEY TAG")


if __name__ == "__main__":
    unittest.main()
