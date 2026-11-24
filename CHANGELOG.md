# Changelog

## Metadata connection tests — 2026-10-10

Online metadata settings now offer asynchronous provider URL/credential tests and additional-website tests for all eleven eligible modules, including Hub access. Masked session credentials are shared with lookup dialogs. Tests leave consent and catalogs unchanged; custom websites receive no API credentials. Document and Organize remain excluded.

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

## Default application on double-click — 2026-10-08

Book, Movie and Music now open files with the desktop default on double-click, with a chooser for multiple files. Missing associations offer a selection prompt and explicit DEFAULT-APP-01 placeholder. Eight targeted tests passed covering file routing, association lookup results, the placeholder and existing item actions.

## Individual About menus — 2026-10-08

Each module now shows “About <module name>” in Help, with a matching dialog title, module description and build/version information. The Hub uses “About Media-inator Hub”. Calibre dependency details appear only for Book-inator. Nine targeted help and module-host tests passed, including all registered module descriptions and the menu-to-dialog route.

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

## Common menus — 2026-10-08

All module windows use the left-to-right menu order **Close, Actions, Tools, Settings, Help**. Clicking **Close** requests the same save-and-close workflow as the window’s × button, including unsaved-change prompts and active-work checks. Cancelling a prompt keeps the module open.

- Hub Settings → Preferences replaces the Settings button.
- Standardized Tools labels/dialogs as Report generator, File importer and Catalog exporter. Report preference commands and item selection moved into Settings.
- Collection editing commands moved to Actions, and all module refresh commands now appear under Actions. Book bulk history moved into Tools.
- Temporarily disabled automatic Book library reloads; initial loading and Actions → Refresh remain available. See the roadmap follow-up.

## Local main verification — 2026-10-07

**518 test executions in 55 isolated test files passed**, plus real Sample Lab import/edit/undo/report scenarios across all thirteen modules. All 215 original lab files remained unchanged. See the [integration evidence](test_data/2026-10-07_integration/README.md) for fixes, commands and remaining acceptance limits. Local `main` is the consolidated further-testing baseline; remote branches and release gates are unchanged.

## Disposable sample lab — 2026-10-07

- Added a reproducible sample-data generator for all thirteen modules: real EPUB/PDF/PNG/audio/video fixtures, populated catalogs, Trash and linked-file exercises, duplicate inputs, report presets and organization/undo scenarios.
- Installed a separate Sample Lab launcher and profile with per-module import/export/report folders and a walkthrough.

## Existing-profile startup fix — 2026-10-06

- Synchronize installed modules before registering database connections, so adding a module such as Organize-inator does not cause a foreign-key failure on existing Hub databases. Registry and connections update in one transaction; existing preferences and content are retained.

## Organize-inator — 2026-10-06

- Added the thirteenth module with local document/video/music organization, companion matching, configurable layouts and background preview.
- Added verified copy/move/link execution, per-file SQLite journals and undo with changed-file protection.
- Integrated Hub lifecycle, Tools/Settings menus, database details and shared reports.

## Currency-inator paper-money collector — 2026-10-06

- Replaced the account ledger with collectible banknotes: issuer, denomination, series/date, catalog and serial numbers, signatures, watermark, grading, ownership and valuation fields.
- Enabled image/PDF imports, attachments, recoverable Trash and collector reports/exports; added Tools and database details menus matching Coin-inator.
- Removed financial UI and transaction/rate operations. Historical catalogs and attachments remain untouched; new banknotes use `banknotes.sqlite`.

## Collection menus and database identity — 2026-10-06

- Added Tools menus for Document, Game, Picture, Recipe, Stamp and Video report/import/export actions; moved Refresh there except in Document.
- Moved Coin Refresh and Movie/Music reload into Tools; Movie/Music now label it Refresh.
- Display configured database filenames or the no-database prompt in all ten affected modules, with path/profile/file details under Settings and in the Hub settings. Empty databases retain their identity.

## Module menu layout — 2026-10-06

- Moved report and import controls into Tools for Coin, Movie, Music and Paper; Coin export and Paper reload are also in Tools.
- Moved Movie/Music player selection and Paper reader selection into Settings.
- Corrected Movie/Music status-bar library prompts.

## Book-inator menu layout — 2026-10-06

- Moved Choose library into Settings, alongside Preferences.
- Moved Generate report, Edit metadata, Import ebooks, Duplicates and Find / review into Tools, retaining library compatibility and selection checks.

Current M5 status: **M5 COMPLETE; M5-G PASSED / CLOSED** following final evidence review and user desktop acceptance. [Gate review](test_data/m5_acceptance/gate_review.md). All M5-01–M5-07 tasks are complete. Earlier dated/stage checkpoints are historical; no release is implied.

## Unreleased — 0.1.0-alpha.1

### Report output options (2026-10-06)

- Add visible Save as RTF, Save as HTML, Copy to Clipboard and Print controls to the shared viewer used by all twelve modules.
- Export RTF with basic text formatting and Unicode support; copy the whole report as HTML, RTF and plain text while retaining ordinary selection copying.
- Keep atomic file saves and existing printing. Verify report tests and a LibreOffice RTF-to-text round-trip in a disposable profile.

### Customizable module reports (2026-10-05)

- Add shared report configuration and item context actions across all twelve modules, with selected/current-view/all-loaded scopes and Paper collection/note scopes.
- Select fields, notes and attachment listings; optionally include full file paths. Generate escaped standalone HTML, save atomically, print, copy and search in the viewer.
- Store five numbered, named preference slots per Hub user/module in central Reports.sqlite; one slot can be the default. Preserve user/module isolation and replace/delete preferences explicitly.
- Report saved records rather than editor drafts; use read-only Calibre metadata enrichment and background HTML generation. Downloaded metadata fields, personal fields and domain-specific sections remain selectable.

### Movie, Music, Paper and Stamp metadata downloads (2026-10-05)

- Add explicit asynchronous lookup, record/artwork preview, Keep/Overwrite/Merge review and draft-only handoff in all four editors. Save continues through existing revision checks.
- Add TMDb movie metadata, MusicBrainz release metadata with Cover Art Archive front covers, Crossref DOI/title lookup, and Wikidata stamp/edition lookup with optional primary images.
- Store extended catalog fields and provenance in Movie/Music/Paper schema 3; migrate schemas 1/2 transactionally. Stamp adds typed collection fields. Keep personal data, owned editions/copies, local tracks and attachments separate.
- Validate 164 targeted tests across provider/UI/migration and existing module suites. Live Crossref, MusicBrainz and Wikidata record lookups passed, including stamp artwork. TMDb authenticated lookup remains dependent on a user read access token.

### Coin-inator catalog and metadata downloads (2026-10-05)

- Register Coin-inator as a separate process/window with a profile-owned coin catalog, Hub settings, collection tracking and attachments. Currency-inator remains the financial ledger.
- Add asynchronous Numista type search and optional issue selection, previews and Keep/Overwrite/Merge review. Downloads update drafts; explicit Save retains revision conflict checks.
- Keep personal collection data out of incoming metadata, retain source identity/date and catalog image URLs, and use session-only API credentials. No automatic valuations or image downloads.
- Validate with offline provider/UI fixtures and Hub/module lifecycle tests. Authenticated Numista retrieval requires the user's API key and has not been verified live.

### Book metadata downloads (2026-10-05)

- Add Download metadata to the book editor, with Open Library and Google Books search, edition preview, cover download and optional session-only Google API key.
- Review downloads with Keep / Overwrite / Merge and explicitly save the resulting draft through the existing verified Calibre workflow. Missing provider values and personal ratings/progress are preserved.
- Include optional bibliographic/source details in descriptions without requiring custom Calibre columns; document mappings and provider limitations in the user guide.
- Run network requests off the UI thread with timeouts, size limits, cancellation and visible errors. Offline adapter/UI tests cover policy behavior, failures and cancellation; a live Open Library ISBN/author/cover check passed. Google returned HTTP 429 during the live check.

### Central Hub database and module-owned data (2026-10-05)

- Introduce Hub.db for local user/profile/device identity, shared preferences, module settings, module registration and library connections. Preserve the existing profile identity and retain settings.json as a one-time migration source.
- Retain all ten existing module catalog stores; register their locations without moving content. Reject shared database paths across different modules. Keep multi-user access control deferred.
- Add Bookinator.db for personal book ratings and reading-progress provenance, with one-time, non-destructive migration of legacy JSON. Calibre remains the authoritative book catalog.
- Add Keep / Overwrite / Merge to book metadata review and conflict resolution. Merge fills empty fields, combines author/tag lists and requires scalar-conflict decisions; verified Calibre saving remains in place.
- Validate migration failures, unknown schemas, retained originals, module isolation, concurrent preference saves, metadata review and existing process/reader workflows: 66 targeted tests pass across nine files, plus a disposable-profile entry-point migration smoke check.

### Separate module processes and windows (2026-10-04)

- Make the standard entry point launch a lightweight coordinating Hub and one independently locked process/window per module. Repeated launches focus the existing window; a replacement Hub reconnects to surviving windows.
- Report Installed, Starting, Running, Unresponsive and Error from asynchronous startup, UI heartbeats and exit signals. Keep unavailable registry entries Not Installed.
- Add Hub close/restart controls and explicitly confirmed force actions. Preserve module draft/import/reader reviews; restart only after the old process exits.
- Merge settings changes atomically across windows, retain module geometry separately, scope activity recovery and Book reader ownership, and bound activity lock waits.
- Adapt named workspaces to asynchronous requests and acknowledgements. Cancelled/failed restores preserve already completed window changes and pause workspace autosave; cross-window restoration is no longer an atomic tab-layout transaction.
- Verify actual child processes, one instance and focus for all eleven modules, deliberate module suspension, crash/restart, reconnect, independent launch locks, concurrent launch convergence, settings propagation, draft cancellation and Hub shutdown. Focused validation: 74 tests pass across nine isolated test files, plus a standard-entry-point smoke check.

### Hub launch status and responsive layout (2026-10-04)

- Order module buttons alphabetically in a responsive grid, keeping labels readable and buttons rectangular.
- Show Running beneath open modules; repeated launch focuses the existing instance. Cancelled close review retains the running indicator.
- Verify launch, focus, close and cancelled-close status across the module registry. This earlier step retained a shared UI process; the separate-process revision above supersedes that limitation.

### Hub module registration and settings (2026-10-04)

- Present all eleven launch controls as text-only buttons using the exact module names; reopening focuses the existing tab.
- Register applicable module preferences and expose them through Hub Settings → Modules without requiring module launch. Add General import defaults alongside shared Appearance settings.
- Persist changes before updating open module controls; retain prior values on invalid input or save failure. Route registry close requests through the Hub's existing draft/task/reader review.
- Verify every module's launch/focus/close cycle, editable settings, live/reopened views, shared defaults/appearance and save-failure behavior.

### Project documentation organization (2026-10-04)

- Follow the suggested TOC with project-specific Architecture, Contributing, Decisions, License, Roadmap, Security, Testing and User Guide documents, plus a root documentation index.
- Extract detailed workflows, ratings/migrations, verification and milestone history from README; retain a short overview and quick start with links to the new homes.
- Preserve the existing changelog and evidence links. Label superseded checkpoint/limitation statements as historical, and record the existing unresolved license status without selecting new terms.
- Keep reference templates and packaged help in their existing locations; this change reorganizes development documentation only.

### Seven collection modules (2026-10-04, development source)

- Enable Game, Document, Stamp, Recipe, Video, Picture and Currency tiles with profile-owned SQLite catalogs, tailored metadata, Grid/List search and status filters, ratings, notes, recoverable Trash, export and file attachments.
- Reuse preview/confirmation and saved Copy/Move/Link import preferences, verify files before deleting move sources, roll back failed imports, detect duplicate contents and relocate missing links.
- Currency follows the owner's financial-account scope: decimal ledger, atomic transfers, dated manual exchange rates, EUR reporting, ledger/CSV export and account statement attachments. Games include video and tabletop games; Video covers home and online videos; Document remains separate from research papers.
- Integrate module reopening, workspace capture/restore and selections, unsaved-edit close review, activity events and background import guards. Add `--collection-library` for writable disposable catalogs in sample mode.
- Add domain, financial and Qt integration tests; existing planned-module test now uses an unknown id because Video-inator is explicitly available. No package or deployment performed.
- Verification: 433 test assertions pass across 41 isolated test files, including 29 new collection/ledger/UI checks. The Activity panel reports all eight tests OK but segfaults during Qt teardown; the same crash reproduces on unchanged HEAD. The installer tests require unittest discovery to resolve their local helper import. Compilation and `git diff --check` pass.


### Personal star ratings across the suite (2026-10-03)

- Add a shared keyboard-accessible selector to Book, Movie, Music and Paper: 1–5 stars, five grey clickable dashes when unrated, and Clear rating. Newly imported or unfinished items can be rated immediately without changing reading, watched or favourite state.
- Show ratings in catalog lists and details (also Book/Movie/Music grids). Save per-profile ratings immediately; report failed writes and restore stored values.
- Store Book ratings outside Calibre, scoped to profile/library/book identity. Store Paper ratings on Knowledge Items, retained through Trash/restore.
- Upgrade Movie/Music catalogs to schema 2; convert all profiles' 1–10 ratings once by dividing by two and rounding up, retaining nulls and unrelated fields. Upgrade Paper libraries to schema 2 with nullable 1–5 ratings. Transactions roll back failed migrations; older schema-1-only builds refuse upgraded files. Settings stay schema 1.
- Record this as the required guideline for existing modules, future modules and updates unless a scoped exception is explicitly documented. Earlier 1–10 requirements are superseded.
- Verification: 397 tests reported OK across 38 isolated test-file runs, including nine new rating tests covering mouse/keyboard selection, clearing, profile/library isolation, persistence, save rollback, all legacy scale values, migration rollback/ownership and Paper Trash/restore. All four module suites and the rating suite exited cleanly. The combined run reported 395 tests OK before a Qt shutdown segmentation fault; the isolated M14 and recovery processes also crashed after reporting OK. The same M14 shutdown crash reproduces on unchanged HEAD; recovery passes on a serial rerun (27 tests). This existing Qt teardown issue prevents claiming a completely clean aggregate process exit. `git diff --check` passed. Desktop visual acceptance pending. Source changes only; no package or release published.

### M18/M19 review fixes (2026-09-27)

- Collect multiple draft/module close and workspace decisions before changing drafts; Cancel preserves pending work.
- Validate Paper library ownership before recovery and protect active staged copies with a file-operation lock.
- Apply Paper document imports off the GUI thread, with cancellable chunked copying and GUI-thread result updates.
- Replace Qt stand-in assumptions in tests with native button actions and asynchronous waits; add preservation, responsiveness and metadata-precedence regressions.

### M19 Paper-inator Knowledge Foundation (development only)

- Paper-inator becomes an available Hub module with one library per Hub profile (`Paper/profiles/<profile id>/`): Home dashboard (Inbox, Continue reading, Needs review, Recently opened, Active projects, Recent notes), Library, Notes, Projects and Trash; startup view Home/Library/Projects/Restore last view.
- Knowledge Items (11 types) with an item editor (Save/Discard/Close, validation keeping input, revision conflict review); versions of a work with a preferred version; documents and attachments as managed copies or referenced files (explicit choice); locate moved files with a content check; external reader (desktop default or configured command).
- Independent reading progress, library handling and flags for one or many selected items; tags; bulk organize with an explicit scope; collections and optional projects without duplicating items.
- Markdown notes (independent or on an item) stored authoritatively in the library, with formatting commands, stable internal links, a safe preview and Markdown export that never overwrites; typed connections (Supports, Contradicts, Extends, Uses, Derived From, References, Related To) between items, notes and projects.
- Search across metadata, tags, notes and document text (optional Poppler `pdftotext`; FTS5), filters, sorts and saved searches.
- Import of PDFs and folders or by drag-and-drop with a reviewable preview: local metadata proposals with sources (optional `pdfinfo`/`pdftotext`, no network), identical files skipped, possible versions offered but never merged automatically, required file-handling choice, revalidation before writing, originals never modified; *Propose metadata from PDF…* applies checked fields only.
- Recoverable Trash keeping notes, connections, memberships and reading state; restore; permanent deletion only after an exact preview, removing managed copies only and finishing interrupted deletions on the next load.
- Reader, annotation and metadata-provider adapter interfaces defined for M20/M21 (no engine selected, no provider implemented).
- Hub: fourth module in the combined close review and shutdown guard; workspaces accept Paper-inator and its selected item; activity guidance and library-reload retry; `--paper-library` for disposable libraries.
- Documents: technical overview and features updated with the owner decisions (SQLite-authoritative notes, PDF engine chosen in M20, DOI lookup in M21, M19–M22 sequence).
- New tests: `test_paper_core.py` (no Qt, 29) and `test_m19_paperinator.py` (Qt, 20; run on a headless stand-in only). Full-suite KDE run, packaging and owner acceptance pending; M19-G open.

### M18 Music-inator foundation (development only)

- Music-inator becomes an available Hub module: catalog tab with Grid/List, Browse by Albums/Artists/Genres/Years, search across album, artists and track titles, genre/format/favourite-and-rating filters and sorts; album editor with Save/Discard/Cancel and revision conflict review; editions with discs and track lists; physical copies and digital copies (sets of audio files); per-profile rating 1–10 and Favourite.
- Import by file/folder selection or drag-and-drop with a reviewable preview: tags first (optional ffprobe), folder and file names as fallback, disc subfolders joined, FLAC/MP3 rips of one release grouped as copies of one edition, compilations under Various Artists, matching to existing albums and editions. Files are never copied, moved, renamed, retagged or deleted.
- Play album: playlist written to application data and opened in the desktop default or configured player (`{playlist}`, `{files}`, `{file}`); moved folders can be located.
- Hub: third module in the combined close review and shutdown guard; workspaces accept any combination of Book-, Music- and Movie-inator plus the selected album; activity guidance and catalog-reload retry; `--music-catalog` for disposable catalogs.
- New tests: `test_music_core.py` (no Qt, 22) and `test_m18_musicinator.py` (Qt, 15; run on a headless stand-in only). Full-suite KDE run, packaging and owner acceptance pending; scan grouping awaits owner confirmation; M18-G open.

### M17 Movie-inator foundation (development only)

- Movie-inator becomes an available Hub module: catalog tab with Grid/List, search, genre/format/watched filters and sorts; detail editor with Save/Discard/Cancel and revision conflict review; editions and physical/file copies; per-profile watched flag and rating.
- Import by file/folder selection or drag-and-drop with a reviewable preview; same title/year files are grouped into one movie; optional ffprobe technical details. Files are never copied, moved, renamed or deleted.
- External player (desktop default or configured command); missing files offer Locate….
- Hub: generic tab close, combined close review, workspaces with Movie-inator tab and selection, activity guidance, `--movie-catalog` for disposable catalogs.
- New tests: `test_movie_core.py` (no Qt) and `test_m17_movieinator.py` (Qt). Full-suite KDE run, packaging and owner acceptance pending; M17-G open.

### M9 closure

- M9-01–M9-07 COMPLETE; M9-G PASSED / CLOSED after migrated-data verification, isolated snapshot rollback/return and all three owner KDE checks. [Evidence](test_data/m9_promotion/gate_review.md).
- Accepted package unchanged; personal test/validation environment only. No RC1/source modification, live NAS deployment or publication.

### M8 closure

- M8-01–M8-07 COMPLETE; M8-G PASSED / CLOSED after owner acceptance of installed KDE launch/filtering, rename/resume and restart persistence.
- Accepted candidate `0.1.0a1-184039712b870efd`, backed by 185 regression tests, 16 disposable probes and eight installed checks. [Gate review](test_data/m8_usability/gate_review.md).
- Closure documentation only: accepted archive remains unchanged; no RC1 change, active-installation promotion or publication. M7 observation remains independent.

### M8 search/filter integration (development only)

- Added title/author/series search, multi-value tag/format/status filters, persisted criteria/panel state and Clear All without clearing selection.
- Full regression: 185 tests passed, including progress malformed-record and rename-history checks. Final desktop search/filter acceptance remains pending; M8-G open.

### M8 progress integration (development only)

- Added bounded viewer-position reading, UTC timestamp selection, tied-format summaries and Unknown progress/status fallbacks.
- Added independent per-format details and application-owned rename provenance; matching identity and unchanged content can resume through an explicit viewer position without rewriting Calibre records.
- Automated regression and disposable rename tests passed; integrated desktop acceptance remains pending. RC1 and active M8 data unchanged.

### M8 scope approved

- Approved independent resume availability, Unknown percentage/status when unavailable, and a clearly labelled most-recently-read-format card summary with per-format details. Three-format desktop resume/navigation confirmed; UI integration remains pending.

- Approved viewer focus reliability, title/author/series search, AND-across/OR-within filters, persisted criteria and Clear All, and Calibre-based per-format progress/resume. Manual progress/status editing and synchronization are deferred.
- M8-01 scope definition complete; separate setup and capability verification remain pending. RC1 unchanged; M8-G remains open with test-based acceptance. [M8 plan](milestone_08_everyday_usability.md).

### M7 conditional acceptance — 2026-09-22

- Owner confirms all planned tests passed; M7-G conditionally accepted and subsequent work authorized immediately. Seven-day observation remains a non-blocking condition, not a completed result.
- Future gates use test-based acceptance without mandatory elapsed-time requirements. [Decision](test_data/m7_daily_use/conditional_acceptance.md). No candidate change or publication.

### M6 closure — 2026-09-22

- M6-01–M6-07 COMPLETE; M6-G PASSED / CLOSED after review of all eight criteria and personal desktop acceptance. See [M6-G closure review](test_data/m6_07_acceptance/gate_review.md).
- Accepted artifact reproduced exactly; no application change, version bump, working-account installation or publication. Earlier checkpoints retain their historical status.

### Added

- Hub and Book-inator with private-snapshot browsing, grid/list views, title/author search, format buttons and remembered profile/device preferences.
- Single-book metadata editor for title, ordered authors, unordered tags, series/number, basic formatted description and local cover replacement/removal.
- Explicit Save/Discard/Cancel, field-level conflicts and global choices, partial-save reporting and retry, and automatic cover-backup recovery.
- Version-bound Calibre 9.2.1 metadata helper with database locking, UUID verification, validation and field read-back. Explicit saves may trigger Calibre-managed path changes.
- Focus/30-second refresh with draft/access deferral; combined metadata/reader/loading close review.
- 41 automated tests, 16 disposable adapter/fault checks and 17 real hub/editor checks on a 101-book copy.

### Behaviour and recovery

- Preferences save immediately; book metadata remains a draft until explicit Save.
- Discard never rolls back successful partial writes. Retry rereads current values and detects new conflicts.
- Clearing Series hides/ignores its internally retained number without a failure; assigning a new series defaults to 1. Non-negative finite decimals are allowed.
- Commas in tag names are rejected with an explanation; commas and order in author names are preserved.
- Untouched description HTML is preserved exactly. Failed cover recovery retains backup data and reports its location.
- Readers open selected-library files. Owned-reader closure is verified/version-bound; no force-close or adoption of external applications.

### Acceptance and known limits

- M1 and G2 viewer lifecycle complete for Calibre 9.2.1, including user-confirmed EPUB/MOBI/PDF reading and both hub close outcomes.
- M2 implementation and automated verification passed; final desktop sign-off is complete. See [acceptance report](test_data/m2_acceptance/README.md).
- Original-library hashes unchanged during M2 acceptance; all mutations targeted disposable copies.
- Concurrent-writer safety beyond Calibre locking is not claimed. Initial viewer keypress remains deferred. Imports, exports, conversion and direct file-management controls are outside M2.

No release or commit has been created. Development version and schema 1 remain unchanged. The workspace has no Git repository; publication requires release/versioning checks and commit references.

### M3 — Safe Ebook Imports (accepted)

- Copy-only EPUB/MOBI/PDF intake via file selection, recursive folders and drag/drop, with mandatory preview/confirmation, exact-content duplicate protection and explicit no-overwrite attachments.
- Source/library revalidation, staged writes, durable version-1 import journals, tracked partial-record repair and commit-before-ack reconciliation. Stop/Review/Retry/Discard Pending never resume writes automatically or remove completed imports.
- Filename/Unknown fallback warnings, a Needs Metadata Review filter and independent completeness/review states. Only explicit Mark Reviewed clears review status.
- Fixed missing destination identity after repair and ensured similar-title rows require an explicit action.
- M3 and M3-G complete: 50 tests, 23 import/recovery checks, five catalog checks and all three user desktop confirmations. Original-library/fixture hashes unchanged during verification.
- Existing hub settings remain schema 1; import journals are a separate versioned store. No release published. Subsequent M4 work is recorded below.

### M4 — Bulk Metadata Editing (accepted)

- Added temporary multi-selection, all-search-result selection, selected count and sorting.
- Added single-operation bulk tag, series and exact-author updates with ordered sequence numbering and mandatory previews.
- Added per-book conflict review, durable partial-save recovery, pending review/retry/discard and field-scoped batch revert.
- Added library-specific history retained until explicit confirmed deletion. Ordinary selections clear when the module closes.
- Passed 64 unit/UI tests, 25 disposable application checks including 101-book edit/revert, and 8 Calibre fault checks; original-library hashes unchanged. User confirmed all desktop checklist items on 2026-09-21; M4 COMPLETE and M4-G PASSED/CLOSED. No release published.

### M5-03 — Production activity and recovery integration

- Added owner-scoped durable activity/attempt history, operation journal integration and actionable-failure recording without successful preference-save telemetry.
- Added recovery payload storage, revision/identity/integrity checks, alternate-location registration and explicit preservation/review APIs. Automatic emergency preservation and close continuation remain M5-06.
- Migrated book-review provenance/status independently of import journals; history cleanup cannot silently clear review warnings.
- Removed automatic startup import-dialog opening in preparation for the M5-04 summary UI.
- Passed 85 unit/UI tests and 14 real disposable integration checks; original-library hashes unchanged. M5-03 complete, M5-G open; no release published.

### M5-04 — Hub Activity, history and startup summary

- Added default collapsible Activity panel with module/operation groups, distinct attention counts and latest success/actual failure details.
- Added read-only full history, all attempt details, dismissed/unresolved filters and next-step guidance.
- Added one non-modal summary above the tabs, including local-journal discovery with Book-inator closed; no automatic resumption. Summary Dismiss retains all work.
- Passed 93 unit/UI tests using isolated stores; recorded offscreen UI evidence. Shared actions remain M5-05, automatic emergency preservation/close handling M5-06, and M5-G open. No release published.

### M5-05 — Shared recovery actions

- Added selected-operation Review / Retry, durable Dismiss, current-revision Discard Pending and separately confirmed Delete History to Activity details.
- Routed imports/bulk edits through existing review/confirmation workflows; recovered single-book edits require identity/conflict review and explicit Save. Partial recovery keeps only outstanding edits; verified completion resolves the copy.
- Added restart-safe, explicitly retried cleanup with owned-file hashes, generation tracking, deletion markers and preservation of book-review status and separate revert descendants.
- Passed 119 unit/UI tests and 13 real-Calibre checks on a fresh disposable copy; seed unchanged, original library untouched. M5-05 complete; automatic emergency preservation/close handling remains M5-06 and M5-G remains open. No release published.

### M5-06 — Automatic emergency preservation and close handling

- Automatically preserve outstanding valid edits after failed Save and failed explicit Retry, with durable registration, current-revision checks and Preserve Elsewhere on failure.
- Continue an already-requested editor/tab/Hub close after successful preservation; ordinary editing stays open. Cancellation leaves no latent close. Existing task, reader and settings-save safeguards remain enforced.
- Show truthful preservation notices and retain startup recovery; ignore validation errors/cancelled conflicts when counting failed writes. Later successful Save resolves preserved work.
- Handle cooperative Qt desktop shutdown with the existing review, or veto noninteractive shutdown with outstanding work.
- Passed 143 unit/UI tests and 14 real disposable Calibre checks; disposable seed unchanged and original library untouched. M5-06 complete; M5-G remains open for M5-07 application/desktop acceptance. No release published.

### M5-07 — Automated acceptance and native KDE close fix

- Passed 147 unit/UI tests and 21 application/scale checks on a fresh 101-book disposable copy; seed unchanged. Prepared an isolated desktop acceptance fixture.
- Passed real KWin 6.6.6 Wayland Cancel and preservation/close scenarios on a private bus/runtime, without host logout or shutdown.
- Fixed duplicate editor Save prompts when KWin separately closes a Hub whose current editor revision was already protected and approved for closure.
- Desktop acceptance is user-confirmed, including successful close and restart recovery without automatic editor opening or cover application. M5-07 complete; M5-G open as requested. No release published.

- M5-07 desktop testing exposed a snapshot-thread destruction failure on close. Suppress new refreshes during close and join owned background reads before destroying widgets; Cancel permits refreshing again. All 147 regression tests and both isolated KWin scenarios pass. Successful desktop close (exit code 0) and restart recovery are user-confirmed; M5-G stays open.

### M5 — Formal milestone and gate closure

- Completed the final evidence review: all 11 M5-G criteria pass. M5 is COMPLETE and M5-G is PASSED / CLOSED for the agreed scope.
- Recorded user acceptance of desktop recovery and isolated KWin evidence; host logout/poweroff was not performed. No release published.
- Updated planning, scope, technical design and module documents; earlier checkpoint status remains historical. See [gate review](test_data/m5_acceptance/gate_review.md).

### M6 — Approved release-readiness scope

- Recorded personal-use packaging, first-run/help improvements, separate Calibre prerequisite checks and privacy-default diagnostic export with preview.
- Added M6-01–M6-07 tasks and M6-G criteria, including upgrade/uninstall data preservation and installed-package acceptance. Implementation not started; M6-G open. No release published.

- Final M6 decisions confirmed: current-user installation only; missing/incompatible/unverified Calibre blocks protected operations with detected/supported-version guidance and no override; diagnostics always exclude book data, paths, library names, backup locations and recovery contents, including in logs/tracebacks. Sensitive-detail opt-in is deferred. M6-01 technical design is next; no version bump or publication performed.

### M6-01 — Technical design complete

- Selected a per-user versioned installation bundle using the verified system Python/PyQt6 runtime; documented upgrade/uninstall preservation and pending clean-environment qualification.
- Recorded the exact Calibre 9.2.1 baseline, shared operation-boundary compatibility guards, and always-redacted typed diagnostics with safe error templates/stack frames.
- No application code, dependency installation or version changes. M6-02–M6-07 remain pending; M6-G open. See [technical design](technical_design_m6.md).

### M6-02 — Installable package built and verified

- Added deterministic offline per-user bundle construction, runtime checks, a menu entry and launcher, versioned activation, installation locks and program-only uninstall.
- Verified 153 unit/UI tests and seven private-namespace install/Hub-smoke/reinstall/uninstall checks; no working user installation or original library changed. Package version remains 0.1.0a1.
- Fresh-OS dependency closure, interrupted/populated-state upgrades and KDE desktop acceptance remain M6-06/07. Calibre operation guards remain M6-03. M6-G open; no release published.

### M6-03 — Compatibility guards and first-run guidance

- Enforce the verified runtime and Calibre 9.2.1 at library, helper and viewer boundaries; missing/unverified versions block without an override. Tool changes invalidate cached checks.
- Add asynchronous first-run guidance and explicit Recheck, preserving local recovery access and preventing automatic replay. Stop pending import/bulk work before further protected operations when compatibility is lost.
- Passed 162 unit/UI tests and 10 disposable/installed checks. Rebuilt the unpublished 0.1.0a1 personal bundle. M6-04–M6-07 remain pending; M6-G open.

### M6-04 — Help and error guidance

- Added offline Help topics/search, F1 and About/version information; packaged standalone installation, workflow and troubleshooting guides.
- Improved startup/settings/missing-format guidance and installed runtime-import errors; accepted Hub exit closes help too. Existing recovery and compatibility safeguards remain unchanged.
- Passed 166 unit/UI tests and seven installed-help checks. Rebuilt personal preview 0.1.0a1; M6-G open, no publication. Next: M6-05 diagnostics.

### M6-05 — Always-redacted diagnostics

- Added Help → Preview redacted diagnostics with frozen exact JSON preview, explicit local export, atomic owner-only files and safe retry after failure.
- Added strict version/state/feature allowlists and bounded current-session fixed error summaries with sanitized stack symbols. Raw logs, metadata, paths and recovery contents are never attached; no sensitive-detail opt-in or automatic upload.
- Passed 174 unit/UI tests and seven installed diagnostic checks. Rebuilt unpublished personal preview 0.1.0a1; M6-G open. Next: M6-06 installation/upgrade qualification.

### M6-06 — Installation/upgrade and retained-data verification

- Added durable installer transactions, explicit repair, interrupted-action launch blocking and hash-checked cleanup without removing application data.
- Passed 177 tests and 14 checks in a fresh package-derived Ubuntu userspace, including a real prior-build upgrade, installed startup, native Qt dependencies, uninstall/reinstall and retained recovery/history read-back.
- Retained the M6-05 artifact as an upgrade baseline. No schema or preview-version bump; original library and working installation untouched. M6-07 desktop acceptance remains pending; M6-G open, nothing published.

M6-07 installed acceptance checkpoint: [21 application and two isolated KWin checks passed](test_data/m6_07_acceptance/README.md) against the unchanged M6-06 artifact. A real installed launcher with isolated HOME/XDG directories is prepared for personal desktop checks. Personal acceptance passed on 2026-09-22, including restart persistence without automatic recovery/resumption. M6-07 is COMPLETE; M6-G is OPEN pending final evidence review and nothing was published.

## M7 scope approved — 2026-09-22

Personal daily-use validation is the next milestone: normal-account installation/KDE menu, dedicated testing library, one-week validation and fixes/usability corrections only. External testing and publication remain excluded. Backup/restore procedure and trial-clock details await clarification. [M7 plan](milestone_07_daily_use_validation.md). M7-G OPEN; no installation or trial started by this documentation update.

M7 clarification confirmed: manual complete-library/application-data copies and isolated restoration only; seven consecutive logged normal-use days on the final candidate, restarting after code/package/configuration fixes changing that build. Daily-use template prepared; installation and trial remain unstarted.

M7-01 complete: inspected expected host installation/data paths, prepared durable Docker-state/test/backup/restore directories and verified a fresh 101-book copy and accepted package hash. Docker deployment replaces native installation by user instruction. GUI mode, runtime and writable database access require M7-02 qualification. No installation or trial started.

M7 testing separated from development: copied and hash-verified the accepted package and 101-book library into sibling `Mediaintor-M7-Testing`, with independent persistent home, backup/restore, deployment and evidence directories. Original preparation files retained. Docker installation and trial not started.

M7 display choice confirmed: native KDE windows for the Docker-contained Hub and Calibre viewer, with host KDE menu launch. Implementation/qualification remains M7-02; no installation or trial started.

M7-02 in progress: prepared standalone Docker deployment and native KDE/Wayland launcher drafts; host SQLite storage checks pass. Docker remains uninstalled pending local administrator commands. No image/runtime acceptance or seven-day trial claimed.

M7-02 update: built/pinned independent Docker image, installed accepted package, verified exact runtime/native Wayland/SQLite locking/private snapshots and throwaway Calibre writes. Added labelled KDE menu launch; verified isolated mounts. User display/viewer/relaunch acceptance remains pending. Trial not started; M7-G OPEN.

M7-02 COMPLETE following user confirmation of native KDE catalog, EPUB/MOBI/PDF reader operation and menu relaunch retaining List view. M7-03 is next; the seven-day trial has not started and M7-G remains OPEN.

M7-03 COMPLETE: manual copies/isolated restore, recovery review/Save and populated-state upgrade/uninstall/reinstall passed 16 checks. Fixed helper-generated bytecode altering installed release inventories; strict installer checks retained, legacy caches quarantined after hash verification. Corrected M7 candidate installed with all retained data unchanged. 177 existing tests plus new helper regression passed. M7-G OPEN; trial not started; original M6 artifact preserved.

RC1 pre-trial deployment approved and completed: pinned Compose, self-contained local image/application bundle, configuration example and verified non-overwriting backup/restore scripts. Eighteen extracted-bundle checks pass. Frozen checksum record substitutes for unavailable Git tag. KDE shortcut now uses Compose; personal handoff and Day 1 agreement pending. No publication/version bump; seven-day trial not started.

M7-04 STARTED: user confirmed all six RC1 acceptance checks and authorized Day 1 on 2026-09-22. Daily result pending; earliest uninterrupted Day 7 is 2026-09-28. No frozen artifact changed; M7-G OPEN.

## 2026-10-29 — Paperinator bibliographies and Writer preview

Added reviewed BibTeX/RIS/CSL JSON imports, library checkbox/project bibliography selection, missing-metadata review, HTML bibliography export and read-only Bookinator source links. Bundled pinned citeproc-js/CSL assets for APA 7, Cite Them Right Harvard, Chicago 18 author–date and notes/bibliography, and IEEE. Added a buildable Linux LibreOffice extension with linked citations, page locators, manual refresh, style switching, footnotes, project bibliographies and embedded ODT reference data.


## Movie/Music soundtrack connections — requested 2026-11-02

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).

## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).


### Collectible discovery (development source, 2026-11-03)

Coin-inator, Currency-inator and Stamp-inator share an owned-items discovery dialog with optional country and exact-year or inclusive time-frame filters, alias matching, dynamically disabled empty facets, multiple category/item selection and a confirmation before opening filtered destination modules. Closed-module navigation uses the current profile and configured catalogs; destination records are rechecked and unsaved edits are reviewed. Clear filters restores a full collection view. Wishlist and other statuses are tracked in the roadmap.


### Shared assistance ecosystem (development source, 2026-11-08)

The Hub and every module now share offline English onboarding with Skip/Replay, explanatory and interactive control tours, contextual F1 help, tooltips, actionable empty states, help search across guides, guided tasks with explicit data-mode choice, isolated synthetic practice, symptom-based troubleshooting, a learning center, shortcut reference, release notes, live command search and opt-out weekly tips. Reports can be edited, copied/saved or opened as a GitHub draft for manual submission. Existing runtime checks and operation confirmations remain authoritative; AI help is deferred. See `help_ecosystem_decisions.md` for the owner-approved scope and design decisions. This source implementation does not update the prior Docker/USB distribution.
