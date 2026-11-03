# Organize-inator foundation validation — 2026-10-09

Run: `/usr/bin/python3 scripts/run_isolated_tests.py --output test_data/2026-10-09_organize_foundation`.

563 tests across 64 isolated test modules. The initial Book menu test expected the old Organize Tools list; its expectation was updated and rerun in `test_book_menus_rerun.log`. All other modules passed in the initial run. Fourteen organizer-specific tests passed, including background UI execution and indexed path restoration.

Sample Lab validation: 20 new references, 15 groups (Collection/Project/Topic), five custom rules, five exact duplicate pairs, and a verified 2,773-file reset baseline. Existing databases were backed up before adding new index tables/fixtures. The lab was extended without resetting existing user test changes.

Manual checks remain: physical printer output, platform focus behavior and exhaustive human review of every dialog. The reference/duplicate workflows and rules are local-only. Managed-file protection covers configured roots and known database markers, not discovery of all external files referenced by arbitrary libraries.
