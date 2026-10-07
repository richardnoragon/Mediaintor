# Testing and verification

## Local main verification — 2026-10-07

**518 test executions in 55 isolated test files passed**, plus real Sample Lab import/edit/undo/report scenarios across all thirteen modules. All 215 original lab files remained unchanged. See the [integration evidence](test_data/2026-10-07_integration/README.md) for fixes, commands and remaining acceptance limits. Local `main` is the consolidated further-testing baseline; remote branches and release gates are unchanged.

Tests cover domain validation, durable storage, failure/rollback paths, import previews, Qt workflows, packaged installations and native desktop acceptance. Automated success is recorded separately from owner desktop acceptance and release promotion; see [Roadmap](ROADMAP.md) and [Contributing](CONTRIBUTING.md).

## Central database and metadata review verification (2026-10-05)

The targeted run passes **66 tests** across nine files: `test_hub_store`, `test_book_database`, `test_metadata_choices`, `test_module_processes`, `test_process_hub`, `test_progress`, `test_ratings`, `test_metadata` and `test_hub_module_settings`. Process lifecycle tests now use Hub.db, while legacy JSON compatibility remains separately exercised. A standard-entry-point smoke check migrates a disposable JSON profile, verifies unchanged original bytes and stable profile identity, connects to the separately running Book-inator window and closes it normally.

New database tests cover failed/unknown-schema migrations, retained JSON, duplicate database paths and hard links, bounded concurrent preference merges, one-time ratings/progress imports, profile isolation and authoritative new values. Metadata tests cover all three modes, list deduplication, required conflict choices, paired series/number handling and the actual review dialog. Run Qt test files in separate processes when checking the existing suite.

## Separate-process module verification (2026-10-04)

The focused validation run passes **74 tests** across nine independently executed test files, plus a standard-entry-point smoke check. New coverage is in `test_module_processes`, `test_process_hub` and `test_module_host`. The regression set includes `test_hub_module_settings`, `test_m16_hub`, `test_workspace_restore`, `test_workspaces`, `test_activity_recovery` and `test_collection_ui`.

Run each Qt test file in a separate process, for example:

```sh
QT_QPA_PLATFORM=offscreen python3 -m unittest tests.test_module_processes -v
QT_QPA_PLATFORM=offscreen python3 -m unittest tests.test_process_hub -v
QT_QPA_PLATFORM=offscreen python3 -m unittest tests.test_module_host -v
```

The lifecycle tests start real module processes against temporary profiles/catalogs. They verify all eleven launch/focus/close paths, independent instance-lock rejection, concurrent-launch convergence, reconnect, crash/restart and Linux SIGSTOP/SIGCONT freeze isolation. The suspended process becomes Unresponsive while the coordinator timer and another module remain operational. Additional tests cover shared settings/geometry merges, close cancellation with a draft, scoped activity recovery, bounded storage-lock contention and retained shutdown sessions. Offscreen focus acknowledgements verify activation requests. A native Wayland smoke run on this machine also reported the Hub, Game-inator and Music-inator active after focus requests and closed both module processes normally. Owner desktop acceptance remains separate.

## Development commands

```sh
python3 -m mediainator --sample
python3 -m mediainator --test-library /path/to/registered/disposable/library
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -v
```

Test libraries require `.mediainator-disposable.json` with their canonical `root` and purpose `mediainator-disposable-test`. Never mark a live library as disposable. Sample mode has no metadata writes. Dependencies are in `pyproject.toml`.

**41 tests pass**, including M1 regressions. M2 also passed 16 adapter/fault checks and 17 real Qt/application checks on fresh 101-book copies. Both runs confirmed unchanged original-library hashes. See [M2 acceptance](test_data/m2_acceptance/README.md), [technical design](technical_design_m2.md), [M1 evidence](test_data/m1_acceptance/README.md) and [living plan](implementation_plan_hub_bookinator.md).

The 41-test result above is the historical M2 checkpoint, not today's suite size. An explicit `--collection-library` path also enables writable collection catalogs in sample mode; use a disposable directory:

```sh
python3 -m mediainator --sample --collection-library /tmp/mediainator-collections
QT_QPA_PLATFORM=offscreen python3 -m unittest tests.test_collections tests.test_collection_ui -v
```

The same pattern supports `--movie-catalog`, `--music-catalog` and `--paper-library` for their disposable stores. Read-only sample mode without overrides must not create live catalogs. The Python interpreter needs the repository's PyQt6 runtime; the generic dependency range in [pyproject.toml](pyproject.toml) does not replace the exact compatibility requirements for protected Calibre operations.

## Current recorded source verification

The 2026-10-04 collection implementation recorded **433 passing test assertions across 41 isolated test files**, including 29 collection/finance/UI tests. The Activity-panel process reports its eight tests successful but segfaults during Qt teardown; the same crash was reproduced on unchanged HEAD. Do not describe that as a clean aggregate process exit. [CHANGELOG](CHANGELOG.md) preserves this result and earlier rating verification.

The combined suite can be slow or affected by Qt teardown between test groups. To isolate a group while retaining test-local imports, use discovery:

```sh
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -p 'test_activity_panel.py' -v
QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s tests -p 'test_install_transactions.py' -v
```

The installer transaction tests import a helper from the tests directory and need that discovery/import context. Record the command, interpreter/runtime, counts and process exit status. Keep failure output separate from passing assertion counts.

## What changes should verify

- Stores: field validation, module/profile identity, revision conflicts, transactions, restart readback, Trash/restore and content identity.
- Imports: preview performs no writes; Copy/Move/Link work as selected; failed commits retain sources; moves verify committed data; duplicates and changed inputs are handled; cancellation stops safely.
- Finance: decimal amounts, future-dated transactions, atomic transfers, currency-change restrictions, dated direct/inverse rates, missing-rate reporting and exports.
- Qt/Hub: launch/focus/close, saved preferences, search/filter selection, shared ratings, unsaved-edit cancellation, workspace restoration and background-operation guards.
- Packaging: deterministic archives, manifest validation, upgrade/uninstall retention, interruption repair and checks against a disposable user/data environment.
- Documentation-only work: check links, anchors and extracted content; application regression runs are not needed when behavior is unchanged.

## Disposable-library and desktop acceptance

Use only registered test libraries or explicitly disposable catalog roots for mutation/fault tests. Never mark a live Calibre library disposable. Native KDE/Wayland acceptance checks cover reader lifecycle, close review, saved-state restoration, installed launchers, source/library preservation and user-visible failures. Headless Qt tests do not replace these desktop checks.

## Historical verification extracted from README

M3-G passed 50 tests, 23 real import/recovery checks, five hub/catalog checks and all user desktop confirmations. See [M3 acceptance](test_data/m3_acceptance/README.md) and [technical design](technical_design_m3.md).

M4 and M4-G are complete following 64 unit/UI tests, 25 application checks, 8 fault checks and user desktop sign-off: [specification](milestone_04_bulk_metadata_editing.md), [technical design](technical_design_m4.md), [test evidence](test_data/m4_acceptance/README.md).

[Verification](test_data/m5_05_actions/README.md): 119 unit/UI tests and 13 real disposable checks passed. M5-05 is complete. Automatic emergency preservation and close continuation are implemented in M5-06; M5-G is PASSED / CLOSED following full application acceptance.

[M5-06 verification](test_data/m5_06_emergency/README.md): 143 unit/UI tests and 14 real disposable checks passed. M5-06 is complete; M5-07 full application/desktop acceptance is next. **M5-G is PASSED / CLOSED.**

Other evidence: [M5 acceptance](test_data/m5_acceptance/README.md), [M6 acceptance](test_data/m6_07_acceptance/README.md), [M18/M19 follow-up](test_data/m18_m19_review/completion.md), [M19 Docker release](test_data/m19_daily_release/README.md). Counts in those reports belong to their own candidates and dates.

Book metadata download checks (offline):

```sh
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_book_metadata_download tests.test_book_metadata_dialog tests.test_metadata_choices
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_metadata
```

The first command checks provider fixtures, bounded responses, missing fields, Keep/Overwrite/Merge, asynchronous dialog success/failure/cancellation and no automatic writes. The second exercises the existing verified-save/conflict/recovery editor behavior. A manual live check on 2026-10-05 retrieved Open Library ISBN 9780140328721, its author and cover; Google Books returned HTTP 429, so successful live Google access remains dependent on quota/API credentials.

Coin-inator checks:

```sh
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_coin_metadata tests.test_collections
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_collection_ui
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_hub_module_settings
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_process_hub
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_module_processes
```

Run GUI/process files separately. Coverage includes coin normalization and issue identity, protection of personal fields, all three review policies, authentication errors, asynchronous cancellation, draft-only handoff followed by explicit save, separate catalog identity, workspace restoration, settings and actual single-instance launch/focus/close for every registered module. No authenticated Numista live download was performed; a valid user API key is required for that acceptance check. Local photo attachments and catalog image URLs are supported; remote image downloads are not.

Movie/Music/Paper/Stamp metadata download validation:

```sh
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_catalog_downloads
```

The 14 focused tests cover provider field mappings, identity/date precision, personal-field protection, nested detail merge conflicts, unsafe transport targets, size limits, credential redirects, cancellation, artwork validation, schema-2 upgrades, optimistic revision conflicts, draft handoff and explicit Save in all four modules. Legacy rating migration fixtures now remove the schema-3 column when constructing genuine schema-1 catalogs.

Existing suites also passed separately: `test_movie_core` (16), `test_music_core` (22), `test_m17_movieinator` (12), `test_m18_musicinator` (15), `test_paper_core` (29), `test_m19_paperinator` (20), `test_m19_review_fixes` (7), `test_ratings` (9), `test_collection_ui` (13), and `test_module_processes` (7): **164 targeted tests total**, including the new suite.

Read-only live checks on 2026-10-05 retrieved Crossref DOI `10.1038/nphys1170`, a MusicBrainz *Kind of Blue* release and Wikidata `Q107701` (*Penny Black*), including its primary image in a disposable directory. No authenticated TMDb live check was performed because no read access token was supplied. Provider coverage/quotas and optional artwork remain external dependencies.

Shared report validation:

```sh
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_reports
```

Eight report tests cover all twelve module entry points/snapshots, five-slot limits, user/module isolation, shared user identity across profiles, default replacement, independent preference writes, escaped HTML, excluded nested notes/paths, read-only Calibre enrichment and identity checks, HTML file saving, and actual Qt document-to-PDF printing. The physical-printer dialog itself was not exercised against printer hardware.

Regression suites passed separately: `test_collection_ui` (13), `test_module_processes` (7), `test_hub_module_settings` (7), and `test_process_hub` (4), for **39 tests total** including the report suite. Module lifecycle tests include opening/focusing/closing all twelve modules with their report controls installed.

Report output options (2026-10-06): `tests.test_reports` now has 10 passing tests, including RTF escaping/Unicode, whole-report clipboard MIME formats, export cancellation/failure, and existing HTML/PDF checks. An isolated headless LibreOffice RTF-to-text round-trip verifies accented characters, CJK, emoji, braces, backslashes and list content. No physical printer was used.
