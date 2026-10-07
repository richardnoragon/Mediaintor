# Local integration verification — 2026-10-07

Result: **PASS for the local further-testing baseline**. All 55 isolated unittest processes exited successfully: **518 test executions**, no skips, failures, timeouts or shutdown crashes. Some files import test classes from other files, so execution count is not a unique-case count.

## Scope and evidence

- [Final suite process results](suite.json); individual `test_*.log` files contain assertions and unittest totals.
- [Sample Lab scenarios](sample-lab.json) and [execution log](sample-lab.log): actual sample fixtures exercised with scratch stores for all thirteen modules. Copy/Move/Link, duplicate rejection, catalog edits, attachment hashes, Trash/restore, organization conflicts/companions/undo, four Calibre EPUB imports and a metadata save, plus thirteen HTML/RTF/PDF reports.
- All **215 original Sample Lab files** were checked by hash and remained unchanged during the scenario run. Scratch catalogs and Calibre mutations were isolated from the installed lab. Calibre is checked through its own CLI because its custom SQLite tokenizer is not available in Python sqlite3.
- [Additional media checks](media-validation.json): PNG decoding, PDF text extraction and full FFmpeg audio/video decoding. The intentionally conflicting organizer destination PDF is a text placeholder and excluded from format validation.
- Existing suite includes real thirteen-module launch/focus/close, single-instance locks, crash/restart, frozen-process isolation, settings/database ownership, metadata merge logic, reports/clipboard/printing, transactional packaging/install/repair and workspace/recovery tests.

## Findings fixed

1. Installer transaction tests used a bare sibling import that failed with module-based unittest invocation. Changed to `tests.test_packaging`.
2. Activity, discovery and recovery Qt tests retained top-level widgets until interpreter teardown. Their assertions passed, but processes could crash on shutdown. Added explicit root-widget deferred deletion while QApplication is alive, without invoking dirty-editor dialogs during teardown. Final full rerun confirms clean exit codes.

## Reproduction

```sh
/usr/bin/python3 scripts/run_isolated_tests.py
QT_QPA_PLATFORM=offscreen /usr/bin/python3 scripts/verify_sample_lab.py   "$HOME/Media-inator Sample Lab/2026-10-07" /tmp/mediainator-lab-verification
```

The suite runner uses three independent subprocesses, a 180-second per-file timeout and separate logs. Sample reports from this run are retained locally under `~/.local/share/mediainator-integration-backups/2026-10-07/sample-reports`.

## Branch consolidation

Before integration, `master` was the only local branch, at `dcd5424`. The additional work was uncommitted. The detached `wind-fedora` worktree was clean at the same commit and is retained. The verified changes are committed and the branch is renamed to local `main`; no other feature branches require merging or deletion. Prior history is retained in Git and in `~/.local/share/mediainator-integration-backups/2026-10-07/before-main.bundle`. No remote changes or pushes are part of this operation.

## Limits / next acceptance

These are local automated and offscreen Qt results, not owner KDE/Wayland visual acceptance. Physical printers, real external-player interaction, live paid/authenticated metadata providers, network shares, production libraries, new Docker acceptance and long-duration stress were not exercised. Metadata provider behavior is covered with fixtures/mocks. Existing owner/release gates remain open; this is not a public release or Everyday promotion.
