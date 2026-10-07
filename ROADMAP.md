# Roadmap and milestone history

## Local main verification — 2026-10-07

**518 test executions in 55 isolated test files passed**, plus real Sample Lab import/edit/undo/report scenarios across all thirteen modules. All 215 original lab files remained unchanged. See the [integration evidence](test_data/2026-10-07_integration/README.md) for fixes, commands and remaining acceptance limits. Local `main` is the consolidated further-testing baseline; remote branches and release gates are unchanged.

Status date: **2026-10-07**. Development source, packaged candidates and accepted Everyday installations have different milestones. This file preserves the dated status/evidence previously carried in README; historical test totals and checkpoint statements apply to their recorded builds.

## Current direction

| Area | State / next step |
| --- | --- |
| Thirteen-module ecosystem | Implemented in source, with automated validation recorded in [CHANGELOG](CHANGELOG.md). Use the [guide](USER_GUIDE.md) for actual scope. No package upgrade follows automatically from editing source. |
| Shared five-star ratings and Copy/Move/Link imports | Implemented in source. Current behavior supersedes older copy-only/reference-only and 1–10 rating descriptions. |
| Movie/Music/Paper foundations (M17–M19) | Candidates implemented; owner desktop acceptance gates remain distinct from automated/package verification. See the dated follow-ups below. |
| M14 discovery/productivity | M14-08 desktop acceptance remains open in the recorded status. M13 Everyday is promoted; M12 is retained as rollback. |
| Paper M20/M21 | Built-in reading follows in M20; citations, DOI lookup and backup follow in M21. Details remain in Paper planning documents. |
| Later ecosystem work | Conversion, synchronization/shared progress, broader profile-management workflows, docking, and additional integrations require separate scope. Existing named workspaces and the thirteen current modules are already implemented. |

See the [living implementation plan](implementation_plan_hub_bookinator.md), [first release scope](first_release_scope.md), [Paper scope](milestone_19_paperinator_foundation.md) and [decisions](DECISIONS.md). Historical scopes are not a replacement for later accepted changes.

## Recorded milestone status from README

The following entries preserve their original build IDs, acceptance links and wording. In particular, “current” in an older M5/M6 entry refers to that checkpoint; it is not a claim that subsequent development is absent.

Project status: development source change; no package or release published. Automated verification is recorded in the [changelog](CHANGELOG.md); desktop visual acceptance remains pending.

**M19 — Paper-inator Knowledge Foundation: first implementation candidate in source; M19-G OPEN.** Paper-inator is now an available Hub module for research knowledge (Knowledge Items with reviewed versions, managed copies or referenced files, independent reading/handling/flags, tags, collections and optional projects, Markdown notes stored in the profile library, typed connections, search including document text, saved searches, recoverable Trash with previewed permanent deletion; Home dashboard; one library per Hub profile). Fully offline: documents open in an external reader; the built-in reader (M20) and citations, DOI lookup and backup (M21) follow. Qt/KDE regression and owner acceptance pending; nothing packaged or promoted. [Scope and decisions](milestone_19_paperinator_foundation.md), [technical design](technical_design_m19.md), [Paper-inator documents](paperinator/).

**M18 — Music-inator Foundation: first implementation candidate in source; M18-G OPEN.** Music-inator is now an available Hub module (Album → Edition → Copy with discs and track lists; artists as album fields; browse by Albums/Artists/Genres/Years; per-profile rating and favourite; external player via playlist; manual entry, folder scan with tags first and folder fallback, drag-and-drop; no online metadata). Scan grouping awaits owner confirmation. Qt/KDE regression and owner acceptance pending; nothing packaged or promoted. [Scope and decisions](milestone_18_musicinator_foundation.md), [technical design](technical_design_m18.md).

**M17 — Movie-inator Foundation: first implementation candidate in source; M17-G OPEN.** Movie-inator is now an available Hub module (movies only; Movie → Edition → Copy; manual watched/rating; external player; manual entry, folder scan and drag-and-drop; no online metadata). Qt/KDE regression and owner acceptance pending; nothing packaged or promoted. [Scope and decisions](milestone_17_movieinator_foundation.md), [technical design](technical_design_m17.md).

**M14 — Library Discovery & Metadata Productivity: M14-01–M14-07 complete; development build installed with 255 source and 107 installed tests passing; M14-08 owner KDE acceptance pending; M14-G OPEN.** [Approved scope and tasks](milestone_14_library_discovery_metadata_productivity.md). Discovery first, metadata review second; approximately 10,000-book acceptance target. M13-G is CLOSED and **Media-inator Everyday (M13)** is promoted; M12 is retained as Rollback. [M13 acceptance](test_data/m13_workflows/final_acceptance.md) and [promotion](test_data/m13_workflows/promotion.md). M15 remains provisional. No publication.

**M12 — Everyday Usability and Reliability COMPLETE; M12-G PASSED / CLOSED.** Accepted installed build `0.1.0a1-f59e8af9b043f304`: 223 source tests, 64 installed targeted tests, personal KDE acceptance and final saved-data verification passed. [Final gate review and known usability follow-ups](test_data/m12_usability/gate_review.md). M11 unchanged; no publication. Owner-authorized [everyday promotion is complete](test_data/m12_usability/promotion.md); accepted package and current data retained.

**M11 — Promote M10 for Personal Everyday Use COMPLETE; M11-G PASSED / CLOSED.** Use **Media-inator Everyday (M11)**. Exact accepted M10 build installed separately; backup/restore, owner KDE checks and persisted workspace/import/edit/bulk-revert/recovery results verified. [Final gate review](test_data/m11_promotion/gate_review.md). RC1/M9/M10 retained; no publication. Next: personal use or define M12.

**M10 — Hub Workspace Save and Restore COMPLETE; M10-G PASSED / CLOSED.** Accepted build `0.1.0a1-a3a4679f39f4c255`: 215 regression tests, isolated package verification, installed KDE workspace/monitor acceptance and final import/bulk/recovery checks passed. [Final gate review](test_data/m10_workspaces/gate_review.md). RC1 and M9 remain unchanged; nothing published. M11 promotion scope is now approved.

**M9 — Everyday Installation and Safe Upgrade COMPLETE; M9-G PASSED / CLOSED.** Accepted M8 package installed and validated in the separate Docker/KDE test environment, with verified data preservation, snapshot rollback/return and owner desktop acceptance. [Final review](test_data/m9_promotion/gate_review.md). RC1 and the M8 source remain unchanged; M7 observation remains independent. No NAS/live-library deployment or publication.

**M8 — Book-inator Everyday Usability COMPLETE; M8-G PASSED / CLOSED.** Owner confirms all three installed KDE checks passed for candidate `0.1.0a1-184039712b870efd`. Search/filter persistence, progress display and rename/resume are accepted, backed by 185 regression tests, 16 disposable probes and eight installed checks. [Final gate review](test_data/m8_usability/gate_review.md). RC1 and M7 observation remain unchanged; nothing published.

**M7 planned testing COMPLETE; M7-G CONDITIONALLY ACCEPTED.** The owner confirms all planned tests passed and authorizes subsequent work to proceed immediately for business reasons. The seven-day normal-use observation remains an outstanding, non-blocking condition; it has not been completed or waived. RC1 remains frozen. Future milestone gates use explicit tests and pass/fail criteria, with no mandatory elapsed-time requirement. Nothing was published. [Acceptance decision](test_data/m7_daily_use/conditional_acceptance.md).

Current status: **M6 COMPLETE; M6-G PASSED / CLOSED (2026-09-22).** All M6-01–M6-07 tasks are complete. [M6-G closure review](test_data/m6_07_acceptance/gate_review.md). Version remains 0.1.0a1; nothing published. Earlier checkpoint notes are historical.

Completed milestone: **M6 — First Release Readiness**, approved for personal use on Ubuntu 26.04.1 with KDE: per-user installation only, protected operations blocked for unverified Calibre versions without an override, and always-redacted diagnostics with no sensitive-detail opt-in. [Scope, tasks and M6-G](milestone_06_release_readiness.md). M6-01 [technical design](technical_design_m6.md) is complete; M6-02 [package build and isolated-user verification](test_data/m6_package/README.md) is complete; M6-03 [compatibility guards and first-run guidance](test_data/m6_03_compatibility/README.md) is complete; M6-04 [help, instructions and error polish](test_data/m6_04_help/README.md) is complete; M6-05 [always-redacted diagnostic export](test_data/m6_05_diagnostics/README.md) is complete; M6-06 [installation, upgrade and retention verification](test_data/m6_06_installation/README.md) is complete; M6-07 is COMPLETE: [installed application/KWin checks and personal desktop acceptance passed](test_data/m6_07_acceptance/README.md). M6-G is PASSED / CLOSED following final evidence review. No release published; publishing requires separate instruction.

Current M5 status: **M5 COMPLETE; M5-G PASSED / CLOSED** following final evidence review and user desktop acceptance. [Gate review](test_data/m5_acceptance/gate_review.md). All M5-01–M5-07 tasks are complete. Earlier dated/stage checkpoints are historical; no release is implied.

Desktop hub and Book-inator for Ubuntu/KDE, Python and PyQt6. Development version **0.1.0-alpha.1** (`0.1.0a1`); no release published. M1 and G2 are complete for the agreed Calibre 9.2.1 workflow. M2, M3 and M4 are complete, including M3-G, M4-G and final user desktop acceptance.

## M18/M19 verification follow-up (2026-09-27)

The Music/Paper candidate has passed real Qt/Wayland and isolated installed-package verification, including preservation fixes. See [implementation and test evidence](test_data/m18_m19_review/completion.md). Separate M18/M19 acceptance launchers are available. Gates remain open for owner desktop acceptance; no Everyday promotion has occurred.

## M19 daily-use Docker release

The M19 foundation candidate has passed the final 388-test source suite and 93
installed-module tests in its native Wayland Docker image. See
[release evidence](test_data/m19_daily_release/README.md) and
[Docker installation](packaging/docker/README.md). M16 remains a separate fallback;
M18/M19 acceptance data is not part of the daily profile.

## M5 implementation checkpoints (historical)

The open-gate wording in the M5-04 checkpoint below was superseded by final M5 acceptance. Operational recovery instructions now live in the [user guide](USER_GUIDE.md#activity-and-shared-recovery-actions).

M5-03 adds persistent activity/recovery backend storage and records imports, metadata saves/review, bulk edits/reverts and actionable settings/refresh/reader-launch failures. Successful routine preference saves are excluded. Book metadata-review status now survives import-history deletion. Startup no longer automatically opens the import recovery dialog; open Import ebooks or Bulk edit / history manually for existing pending work.

M5-04 adds a default collapsible Activity panel on the Hub and View Full History, including all recorded attempts, dismissed entries and an unresolved-work filter. Select a result and choose View selected details (or double-click/press Enter) to inspect counts, affected items, errors and next steps. The summary above the module tabs offers Open Activity, Review Recovery and Dismiss. Review Recovery currently opens unresolved history; Dismiss hides only the banner for this session, without discarding pending work. Local journals are discovered even when Book-inator is closed. Nothing resumes automatically. M5-05 shared recovery controls and M5-06 automatic emergency preservation/close handling are implemented. Failed saves retain edits; a failed explicit Retry preserves them as described below. [M5-03 verification](test_data/m5_03_integration/README.md): 85 unit/UI tests and 14 disposable checks passed; original-library hashes unchanged. M5-G is PASSED / CLOSED.

[M5-04 verification](test_data/m5_04_activity/README.md): 93 unit/UI tests passed. M5-G remains open pending remaining features and application acceptance.

### M5 acceptance status

M5-07 automated checks pass: 147 unit/UI tests, 21 disposable application checks and two isolated real KWin Wayland shutdown-path scenarios. A duplicate editor Save prompt during KDE window closure was fixed. [Desktop acceptance](test_data/m5_acceptance/README.md) is user-confirmed, including successful close and recovery discovery after restart without automatic writes. **M5-07 is complete; M5-G is PASSED / CLOSED**.

On native KDE Wayland, shutdown uses window-close requests as well as any available session-management support. Cancel keeps the application and draft open; if KDE presents its own logout notification, choose **Cancel Logout** to stop logout. **Log Out Anyway** can override cooperative protection. The isolated tests did not log out or power off the user's desktop.

## Early Book-inator limitations (historical excerpt)

These paragraphs came from the M1/M2-era README. Later implemented imports, exports, modules, ratings migrations and named workspaces supersede the corresponding “later work” statements. Snapshot checks now recognize registered ebook import links. Current data safeguards are described in [Security](SECURITY.md) and [Architecture](ARCHITECTURE.md).

Metadata writes are version-bound to Calibre 9.2.1 and use Calibre's lock. Revalidate after upgrading Calibre. This does not guarantee safety with arbitrary tools that bypass that lock or concurrent reader writes. Private snapshots require disk space and reject symlinks/detected source changes. Unknown reading status remains the default where no verified mapping exists.

Settings remain schema 1, normally `~/.config/Media-inator/Media-inator/settings.json`, with atomic writes and a settings-instance lock. Corrupt/newer settings stop startup without overwrite. Failed preference saves block hub exit. No schema migration or release publication occurred.

Exports, direct move/rename/delete-original operations, conversion, shared progress, multiple profiles, named states, docking and other modules remain later work. The accepted initial viewer-keypress issue remains deferred. PDF evidence covers converted text PDFs, not every scanned document.

## Organize-inator — local organization core

Implemented extension/filename classification, subtitle/artwork grouping, configurable folder layouts, background preview, confirmed Copy/Move/Link and persistent undo journals. Hub lifecycle, preferences, reports and profile database are integrated. Future: metadata extraction, custom rules/manual overrides, cross-module requests, scheduling and cloud/network adapters.
