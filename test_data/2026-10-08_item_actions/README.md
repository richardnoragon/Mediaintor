# Item actions verification — 2026-10-08

539 test executions across 60 isolated test files passed. See suite.json and individual logs.

The five new tests cover Movie/Music data and edition preservation through Trash/Restore, Copy/Move/Link attachments across multiple items, duplicate and trashed-target safety, Actions menus and checked-item editing, and Book trash preserving Calibre database bytes and ebook files.

A separate real Calibre 9.2.1 scratch-library check created a book without a file and repeated the same operation UUID: one entry remained, with the expected UUID and no formats. The existing Sample Lab was only read for an EPUB fixture.

Command: `/usr/bin/python3 scripts/run_isolated_tests.py --output test_data/2026-10-08_item_actions`

Qt tests ran offscreen. Native window-manager interaction and external default applications still require manual acceptance. No existing Sample Lab data or reset baseline was reset.
