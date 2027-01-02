# Rules tagged quiz

Generated 2027-01-02 from 3190 events. Do not edit: record changes as events.

QuizApp and QuizWeb

Each rule ends with the day it was recorded. Where two rules disagree, the newer one is Giovanni's current word: follow it, and record the replacement (mem add ... --supersedes REF of the older one).

- [project.quizapp] QuizApp lives in ~/dev/QuizApp (Kotlin, GitHub remote yujideluca/german-quiz): a German B2 quiz with 3 modes and Anki-style scheduling, tested on the phone over adb. (#d368f5, 2026-11-07)
- [quiz.push-main] Giovanni 2026-11-18: german-quiz main is protected for the owner too (enforce_admins). Push with tools/push_main.sh (branch ci-<commit>, CI, then main); a plain git push to main is refused. The other repositories keep the admin exception and rely on the local pre-push hook (ADR-0015 in QuizApp). (#5e6dc6, 2026-11-18)
- [quiz.signing-key-backup] QuizApp signing key backup: german-quiz-release.jks is in Giovanni's Google Drive (My Drive root), uploaded 2026-10-22; original in ~/.android. Passwords are kept by Giovanni, not on Drive. (#8c714a, 2026-11-05)
- [quiz.web-standalone-release] QuizWeb may ship a standalone maintenance release when it contains relevant changes, without waiting for another Android release. Ports of unreleased Android features still follow app promotion. (#3a001b, 2026-11-07)
- [release.pool-promote] Question-pool updates (tools/data, i18n) that pass the automated pipeline (gate + mutation check, then beta) may be promoted to the stable app and the web version without asking again; app code releases still need Giovanni's go-ahead (2026-10-25). (#8c704c, 2026-11-07)
