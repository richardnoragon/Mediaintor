# Common menus verification — 2026-10-08

**PASS:** 520 test executions in 56 isolated unittest processes. No failed processes. See [suite.json](suite.json) and individual logs. Counts include inherited/reused test cases.

Implemented the supplied user-driven change guide and subsequent clarifications: top-level menus, common action/dialog names, generator Settings menu, collection Actions menus and Actions → Refresh in every module. Hub Settings → Preferences replaces its button. Book bulk history moved to Tools.

Book automatic reload is **temporarily disabled**, including timers, activation and post-edit/import callbacks; initial loading and explicit manual Refresh still work. Compatibility, dirty-editor and reader-access checks remain active. Follow-up to restore automatic refresh is recorded in ROADMAP.md.

New tests cover Hub menu routing, report preference menu routing, removed controls, initial/manual versus automatic Book refresh, and existing per-module menu reopening/availability. Updated refresh tests explicitly request refresh when testing access/draft safeguards.

Reproduce: `/usr/bin/python3 scripts/run_isolated_tests.py --output /tmp/mediainator-ui-tests`.

The Sample Lab launcher is updated using its existing profile; its data is not reset. Native visual acceptance remains for the user. The older Testing 2026-10-06 launcher is retained on its previous snapshot.
