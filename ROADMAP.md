# Roadmap and milestone history

## Metadata connection tests — completed 2026-10-10

Provider and added-website test buttons are implemented in shared online metadata settings. Credentials remain session-only. Live authenticated acceptance testing requires user credentials; no credentials are seeded in Sample Lab.

## Online metadata consent and import review — 2026-10-10

Successful imports and file attachments now offer per-item metadata review in all eleven collection modules. Consent, selected provider, manual website links and source-page approvals are saved per profile/module in central OnlineMetadata.sqlite. Settings are available in each module and in Hub Modules settings. Allow starts lookup; the user selects a match, chooses Keep/Overwrite/Merge and saves the editor draft. Declined, failed and no-match lookups retain current metadata and imported files.

Existing catalog services are reused, Currency adds Numista banknotes, and Game/Picture/Recipe/Video support approved source-page URLs containing compatible JSON-LD. The latter need a source URL; there is no general website search or arbitrary-site scraping. Additional unsupported sites are manual links. API keys/tokens are session-only. New artwork downloads follow the same consent; cached thumbnails remain usable offline. Document and Organize are excluded. The Sample Lab adds five scenarios per eligible module without granting consent or seeding credentials.


## Metadata artwork thumbnails — 2026-10-10

Book covers, movie posters and album covers now use background thumbnail loading. Other collection modules prefer primary metadata imagery, then attached images; saved custom thumbnail choices take precedence. Paper renders page one of the preferred PDF in the background. Editors allow Choose thumbnail and Use automatic with normal Save/Discard behavior (Book retains its Calibre cover editor). Organize and Document have no thumbnails. Missing/unreadable artwork uses a placeholder; downloaded/generated images are cached locally. Currency adds front/back image URLs and Video a thumbnail URL. The Sample Lab launcher is updated without resetting test data.


## Organize-inator foundation — 2026-10-09

Organize-inator now indexes unmanaged staging files with reference-only collections, projects/topics, tags, notes and ordinary search. Tools adds rule editing and size/SHA-256 duplicate review. Preview supports manual destination overrides, preserves companion groups, and requires confirmation for Copy/Move/Link. Indexed move paths follow execution and undo. Known managed library/application roots and recognizable catalog directories are blocked, including rechecks before physical changes. Document-inator retains OCR, conversions, extraction and PDF/Office editing; AI, semantic search and managed-library reorganization remain deferred. The Sample Lab has five new organizer cases and an extended reset baseline. [Module guide](organizator/USER_GUIDE.md).


## Five-case interaction lab — 2026-10-09

Media-inator — Sample Lab now points to a new `Media-inator Sample Lab/2026-10-09-interactions` folder beside this project on the Projects drive. The previous home-folder lab and its baseline remain intact. All modules have five report and export configurations. Document-inator has 120 prepared job examples across 24 five-case interaction groups, including each processing operation, each native Office editor, each OCR language choice and repaired failures for Retry. The current dialog inventory provides 970 manual scenarios across 194 entries. Reset restores the expanded fixtures and settings. [Validation and rebuild instructions](test_data/2026-10-09_interaction_lab/README.md).

## Document OCR and native Office editing — 2026-10-09

Document-inator adds local English/German OCR for PDF and image inputs, producing searchable PDF and UTF-8 text copies. Language selection is saved with the workspace. Native Office editing prepares verified working copies and requests LibreOffice Writer/Calc/Impress; originals remain untouched. Prepared Office outputs can be reopened for editing. Job success tracks preparation, not external editor saves. English and German Tesseract data is installed for this machine. OCR does not change the text-only fidelity limit of PDF-to-Office reconstruction; embedded editors remain deferred. [Workflow and limits](dokumentinator/USER_GUIDE.md).

## M20 — Document-inator toolbox — 2026-10-09

Document-inator now uses a file workspace, processing queue, outputs and durable job history instead of a catalog UI. It supports PDF merge/split/rotate/reorder/insert/delete/extract, Office-to-PDF, explicitly labelled text-only PDF-to-DOCX/XLSX/PPTX reconstruction, text/image extraction, heuristic text-table CSV extraction and PDF metadata editing. Originals and existing outputs are preserved in all operations. Batches continue after failures, provide error logs and retry failed/interrupted jobs. Processing uses isolated workers with time limits and normal-close guards.

DocumentJobs.sqlite is separate from the preserved legacy document catalog. Job history uses the shared five-slot report/export settings. OCR, AI, native Office editing, Office metadata editing, high-fidelity PDF-to-Office reconstruction and catalog features remain deferred. [Document-specific guide](dokumentinator/USER_GUIDE.md).

## Export settings and saved configurations — 2026-10-09

Catalog exporter now opens configuration first in all thirteen modules, including newly exposed exports for Book, Movie, Music and Paper. Report generator opens Report settings first. Each workflow has five independent named slots per user/module, with selectable fields, record scope, sorting, file-path inclusion and a default. Catalog configurations use CatalogExports.sqlite; existing Reports.sqlite preferences are preserved. Saved scopes apply to current data rather than retaining record IDs. Selected-field JSON uses schema 2 and does not copy attachments or replace a full backup.

## DEFAULT-APP-01 — application selection placeholder

- [ ] **Deferred:** implement the default-application chooser and saving Linux file associations for Book-, Movie- and Music-inator.
- Double-click opens the current item's file with the desktop default. Multiple files offer a chooser. With no association, “No default application selected” asks whether to select one; Yes currently shows an explicit placeholder directing users to Linux desktop settings.
- Association checks run asynchronously; missing files and lookup/launch failures have separate messages. Existing reader/player buttons remain available.


## Individual About menus — 2026-10-08

Each module now shows “About <module name>” in Help, with a matching dialog title, module description and build/version information. The Hub uses “About Media-inator Hub”. Calibre dependency details appear only for Book-inator. Nine targeted help and module-host tests passed, including all registered module descriptions and the menu-to-dialog route.

## Open follow-up: developer contact destination

- [ ] **Deferred — awaiting user input:** provide the email address or issue-tracker URL for **Contact developer** in Hub and module help.
- Until supplied, keep the copyable local report fallback; nothing is sent automatically.
- Once supplied, connect the contact action to that destination, update the help documentation and verify the workflow in Sample Lab.

## Module-specific help — 2026-10-08

Each module now opens its own USER_GUIDE.md from its module folder. The [Hub guide](mediaintor%20hub/USER_GUIDE.md) covers only Hub operations and links to all thirteen module guides. Repeated guide links are blocked within a help session, with a Contact developer button offering a copyable local report until a contact address is supplied. Closing help starts a fresh session.

## Book, Movie and Music actions — 2026-10-08

Book-, Movie- and Music-inator now provide **Actions → Add, Edit, Attach Files, Move to Trash, Restore**. Commands use checked items, falling back to the current item. Add creates a record without requiring a media file; Edit opens a dedicated editor (with an item chooser for multiple checked records). Trash preserves records, metadata and files; Restore is available only in the Trash view. Book trash is stored in Book-inator’s database and leaves Calibre untouched. Attach Files supports Copy, Move and Link for media and supporting documents. See the [workflow details](USER_GUIDE.md#book-movie-and-music-item-actions).

## Checkbox selection — 2026-10-08

Coin, Currency, Game, Movie, Music, Picture, Recipe and Stamp now support catalog checkboxes in both Grid and List views. The shared count shows all checked items, including those hidden by the current filter. Select all search results adds the visible results; Clear selection clears every check. Checks survive sorting/filtering and refresh while their records remain available, and are cleared when the module closes. Selected-item reports use checked records, falling back to the focused item when none are checked, matching Book-inator. Playback still uses the focused item. The subsequent Book/Movie/Music actions update adds checked-item editing, attachment and Trash/Restore workflows to those three modules.

## Expanded Sample Lab — 2026-10-08

Added five-case sample coverage and a confirmed **Reset Sample Lab…** Hub button that restores the disposable lab, retains a dated backup and relaunches. The previous lab is preserved. [Usage and limits](USER_GUIDE.md#expanded-sample-lab-and-reset--2026-10-08).

## Metadata editors — 2026-10-08

- Added Tools → Metadata editor for Book, Coin, Movie, Music, Paper and Stamp, reusing existing save/conflict safeguards. Movie, Music and Paper now allow draft editing of named extended catalog fields.
- Added Game/Picture/Recipe guide fields and Tools metadata editors for those modules plus Currency (existing banknote fields).
- **Awaiting user input:** Document-inator, Video-inator and Organize-inator. Their Tools menus display a disabled “Metadata editor… (awaiting your input)” action. Their existing workflows remain available. Organize also needs its editing target defined.
- **Currency guide clarification:** the supplied Currency guide describes coins, conflicting with the previously confirmed banknote purpose. Tools → Metadata editor exposes the existing banknote fields; guide-specific adaptations await the user’s answer. Currency-inator has not been converted back to coins.
- Structured recipe ingredients, richer game edition/copy records and automated photo extraction remain follow-ups. [Scope and limitations](USER_GUIDE.md#additional-metadata-guides--2026-10-08).

## Local main verification — 2026-10-07

**518 test executions in 55 isolated test files passed**, plus real Sample Lab import/edit/undo/report scenarios across all thirteen modules. All 215 original lab files remained unchanged. See the [integration evidence](test_data/2026-10-07_integration/README.md) for fixes, commands and remaining acceptance limits. Local `main` is the consolidated further-testing baseline; remote branches and release gates are unchanged.

Status date: **2026-10-08**. Development source, packaged candidates and accepted Everyday installations have different milestones. This file preserves the dated status/evidence previously carried in README; historical test totals and checkpoint statements apply to their recorded builds.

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

## Common menus and temporary Book refresh suspension — 2026-10-08

All module windows use the left-to-right menu order **Close, Actions, Tools, Settings, Help**. Clicking **Close** requests the same save-and-close workflow as the window’s × button, including unsaved-change prompts and active-work checks. Cancelling a prompt keeps the module open.

Implemented the user-driven common Settings/Tools/Actions menus and File importer, Catalog exporter and Report generator naming. Book bulk history is under Tools; every module's Refresh is under Actions. Report preference actions and item selection are under the generator's Settings menu.

**Open follow-up:** Book-inator's automatic refresh is temporarily disabled at the user's request. Initial load remains; use Actions → Refresh for subsequent reloads, including after an edit/import. Investigate repeated redraws and agree on criteria before restoring background refresh. Manual compatibility, dirty-draft and external-reader protections remain active.


## Movie/Music soundtrack connections — requested 2026-11-02

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).

## SOUNDTRACK-01 deferred items

- **SOUNDTRACK-01-D1 — Library availability semantics: RESOLVED.** Previously deferred, then required before the first version. The user has now decided: only entries with available playable files qualify. Physical-only and catalog-only entries are excluded. Automatic matching runs only when the Related movies/soundtracks button opens. Partial availability is resolved: an album qualifies with at least one playable track and is labelled Incomplete when files are missing. Existing links remain visible as Unavailable, with Play disabled, when files cannot be accessed. Implemented in development source; source validation is recorded in the feature evidence. No other SOUNDTRACK-01 items are currently explicitly deferred by the user. See [feature specification](movie_music_soundtrack_request.md).


## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).

## Physical media relationship support — future consideration

- **MEDIA-LINKS-02-D1 — Physical-only books (explicitly deferred):** first-version links exclude physical-only books. Revisit discovery, display and ownership labels for physical books without accessible digital files in a possible future version; no date agreed.
- **MEDIA-LINKS-02-D2 — Physical-only movies/music (under consideration):** the user is considering analogous future support. Existing first-version availability rules remain in force; no approval to include physical-only entries now.
- Entire book-series links and audiobook relationships are confirmed scope, not deferred. Their navigation, availability and ebook/audiobook actions are implemented in development source. See [Book/Movie/Music request](book_movie_music_links_request.md).


## Collectible discovery — future status support

- **COLLECTIBLE-DISCOVERY-01-D1:** Extend the shared Coin-inator / Currency-inator / Stamp-inator country and time discovery browser to wishlist (currently Wanted / Wishlist) and other collection statuses. The first version deliberately includes only records whose status is Owned, outside Trash. Future work should provide explicit status selection and apply it consistently to availability counts, greyed-out options and destination views. Requested 2026-11-03; no release date committed.


## Assistance ecosystem follow-up

The full non-AI assistance scope is implemented in development source (2026-11-08); see [owner decisions](help_ecosystem_decisions.md). **HELP-D1 — AI-assisted help/search** is deferred; essential help remains offline. Owner desktop acceptance and any Docker/USB redistribution of this new help implementation are separate delivery steps, with no release date committed.
