# Rules tagged status-quo

Generated 2027-01-01 from 3134 events. Do not edit: record changes as events.

the Status Quo tray

Each rule ends with the day it was recorded. Where two rules disagree, the newer one is Giovanni's current word: follow it, and record the replacement (mem add ... --supersedes REF of the older one).

- [status-quo.all-deps-one-command] Giovanni 2026-11-14: the tray install command must bring ALL its dependencies (system libraries, and Rust on the source path) automatically; nothing left for the user to install first. Test installers against the real environment, not only forced env vars (v0.1.1 always asked sudo because of a pipefail bug). (#b7d0fe, 2026-11-14)
- [status-quo.e2e] After every major Status Quo tray change, repeat the manual pass on the real desktop, update crates/desktop/tests/e2e/manual-baseline.json and desktop_e2e.rs, and run tools/ui_e2e.sh (it needs a free screen: STATUS_QUO_E2E_SCREEN_IS_FREE=1, never while Giovanni uses the screen). (#87315b, 2026-11-05)
- [status-quo.no-code-signing] Giovanni 2026-11-19: Status Quo will not pay for code signing; the Windows installer stays unsigned (SmartScreen notice and Defender command-line detection are accepted limits; document them, do not propose buying a certificate). (#a7b9e9, 2026-11-19)
- [status-quo.one-paste-install] Status Quo must install on any supported system with one copy-paste command in the terminal (Linux: curl | bash; Windows: PowerShell one-liner), no clone, no Rust, from GitHub releases; fallback to source build when no prebuilt exists. Giovanni 2026-11-14. (#0c0933, 2026-11-14)
- [work.plug-and-play-means-everything] Giovanni 2026-11-14: 'plug and play' / 'easy install' means the whole outcome for a layperson in the FIRST build: one copy-paste command that installs every dependency and the program and starts it, beginner-written docs on top, a published release, and the real published command run once. Do not deliver the narrowest literal reading (files on a release page) and wait for a correction; define done as that outcome before building. (#739865, 2026-11-14)
