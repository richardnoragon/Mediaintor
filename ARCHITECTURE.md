# Architecture

Media-inator is a Python/PyQt6 desktop suite for Ubuntu/KDE. The Hub coordinates separate module processes/windows, shared settings, activity access, workspace restoration and close review. The older in-process Hub remains the module host implementation and regression-test harness. The [Hub constitution](mediaintor%20hub/constitution_hub.md) describes behavioral commitments; individual milestone designs describe their implementation. See [Decisions](DECISIONS.md) for accepted choices and their consequences.

## Components and communication

```mermaid
flowchart TD
    Entry[Python entry point] --> Hub[Hub and module registry]
    Hub --> Books[Book-inator]
    Hub --> Catalogs[Movie, Music and Paper]
    Hub --> Collections[Eight collection modules]
    Hub --> Shared[Settings, activity, recovery and workspaces]
    Books --> Snapshot[Private read snapshots]
    Books --> Helper[Version-checked Calibre helpers]
    Helper --> Calibre[Calibre library]
    Catalogs --> Stores[Application-owned SQLite stores]
    Collections --> Stores
    Catalogs --> Files[Managed files or external references]
    Collections --> Files
```

| Code | Responsibility |
| --- | --- |
| [Entry point](mediainator/__main__.py) | Arguments, application identity, settings/instance lock and Hub construction. |
| [Process Hub](mediainator/process_hub.py), [process manager](mediainator/module_processes.py), [registry](mediainator/modules.py) | Asynchronous launch/focus/close/restart, heartbeat status and one instance per module. |
| [Module host](mediainator/module_host.py), [module UI lifecycle](mediainator/window.py), [Hub settings](mediainator/hub_settings.py) | One module per child Qt application; retained draft/import/reader review and module preferences. |
| [Process settings](mediainator/process_settings.py), [process workspaces](mediainator/process_workspaces.py) | Locked delta merges, shared preference synchronization and asynchronous named workspace coordination. |
| [Settings](mediainator/settings.py), [appearance](mediainator/appearance.py) | Versioned preferences, atomic saving and inherited application appearance. |
| [Workspace model](mediainator/workspaces.py), [capture UI](mediainator/workspace_ui.py), [restore controller](mediainator/workspace_restore.py) | Named layouts, module selections, UUID-based selection and transactional restoration. |
| [Activity](mediainator/activity.py), [recovery](mediainator/recovery.py), [recovery actions](mediainator/recovery_actions.py) | Durable operation outcomes, preserved work and explicit review/retry actions. |
| [Collection specifications](mediainator/collection_specs.py) | Domain fields, statuses, supported attachment types and validation for seven modules. |
| [Collection store](mediainator/collection_store.py), [collection UI](mediainator/collection_ui.py) | Profile-owned catalogs, revisions, Trash, attachments, editors and views. |
| [Collection discovery](mediainator/collection_import.py), [import choices](mediainator/import_options.py), [file handling](mediainator/file_import.py) | Read-only preview, shared Copy/Move/Link preferences and verified file placement. |

Widgets use Qt signals/slots and callbacks to coordinate state and saving. Long-running import preparation/file work uses workers or executors; completion is reflected on the GUI thread. Catalog mutations are explicit operations, while clean views can refresh periodically. Module registration is code-driven; a dynamically loaded third-party plugin API is not part of the current implementation.

## Storage and relationships

| Module/service | Relationships and ownership |
| --- | --- |
| Book-inator | Books and formats remain in a Calibre library. Private snapshots serve catalog reads; guarded helper processes use Calibre's APIs for writes. Application-owned ratings/review/recovery data live outside Calibre metadata. |
| Movie-inator | Movie → Edition → Copy. Digital copies identify files; physical copies record location. Personal watched state and ratings belong to the profile. |
| Music-inator | Album → Edition → Tracks and Copies → Audio files. Personal favourite state and ratings belong to the profile. |
| Paper-inator | Knowledge Item → Version → Document files; notes, connections, projects/collections, search indexes and recoverable Trash share the profile library. |
| Eight collection modules | Items hold validated domain fields and revisions; files reference items and record paths, source paths, handling mode, content hash and size. Catalog identity records module, profile and UUID. |
| Currency-inator | Profile-owned banknote collection records and image/PDF attachments. Uses `banknotes.sqlite`; previous financial `catalog.sqlite` files are preserved without modification. |

The standard entry point stores central administration in `~/.config/Media-inator/Media-inator/Hub.db`. Its schema version is independent of the schema-1 preference payload. `QStandardPaths` determines configuration and application-data roots. Legacy `settings.json` is migrated once and retained unchanged; it is no longer the active settings store. Database transactions and the existing bounded merge lock protect concurrent window saves. The instance lock prevents competing Hubs for that configuration root.

Paper libraries use `Paper/profiles/<profile id>/`. New collection libraries use `Collections/<module id>/profiles/<profile id>/`, containing `catalog.sqlite` and managed `files/`. Movie/Music catalogs reside under their application-data folders. CLI overrides enable explicitly selected disposable catalogs in sample mode. Imported links retain external storage dependencies; managed copies and move destinations belong to the module library.

## Calibre adapters and external applications

[Snapshot](mediainator/snapshot.py) builds and checks coherent private copies. [Library loading](mediainator/library.py) reads catalog data; [compatibility](mediainator/compatibility.py) gates protected operations. [Metadata](mediainator/calibre_metadata_helper.py) and [import](mediainator/calibre_import_helper.py) helpers verify their Calibre version before opening a library. Registered ebook import links are recognized by [ebook link handling](mediainator/ebook_links.py); unrelated symlinks are rejected by the protected library checks.

External reader ownership is tracked through verified process identity. Other applications remain externally owned. Collection attachments and source URLs open through desktop associations; video metadata can use ffprobe, and Paper metadata/text extraction can use optional Poppler tools. Paper's reader/provider adapter contracts are extension points for later milestones.

## Ratings and schema migrations

Ratings belong to the current profile: one per book, movie, album or Paper Knowledge Item. Book ratings are stored beside Hub settings under `ratings`, isolated by library path/UUID and book UUID; they do not edit Calibre metadata. Paper ratings stay with items through Trash and restore. Read-only sample catalogs remain read-only.

Movie and Music catalogs automatically migrate from schema 1 to schema 2 on first access, converting **1/2 → 1 star, 3/4 → 2, 5/6 → 3, 7/8 → 4, 9/10 → 5** for every profile. Unrated values remain unrated. Conversion is transactional and runs once. Paper schema 2 adds an optional rating; existing items start unrated. Older builds that support only schema 1 cannot open these upgraded catalogs. Hub settings remain schema 1.

The eight collection modules store each item's rating in its profile-owned catalog. Their account, item and attachment schemas are independent of the Calibre library. A bundle rollback does not imply a safe data-schema downgrade.

## Extending a module

Add a domain definition to `collection_specs.py` when the shared item/attachment model fits; provide a dedicated model/store/UI when the domain needs different relationships. Preserve module/profile identity checks, preview/confirmation, revision conflict handling, shared ratings, workspace selection and close-review behavior. Add targeted store and UI tests. Changes to an accepted behavior also belong in the relevant design and decision records.

Detailed designs: [Book M1](technical_design_m1.md), [metadata M2](technical_design_m2.md), [imports M3](technical_design_m3.md), [bulk M4](technical_design_m4.md), [activity M5](technical_design_m5.md), [packaging M6](technical_design_m6.md), [workspaces M10](technical_design_m10.md), [Hub M16](technical_design_m16.md), [Movie M17](technical_design_m17.md), [Music M18](technical_design_m18.md), [Paper M19](technical_design_m19.md).

## Process isolation and lifecycle

The standard entry point constructs `ProcessHub`. Each registered module runs `mediainator.module_host` in its own process, with its own Qt event loop and top-level window. `QProcess` startup/exit signals and user-only local sockets keep coordination asynchronous. A per-module `QLockFile` prevents duplicate hosts, including direct launches; a stable socket name allows reconnecting after Hub failure. No synchronous process wait or module UI call occurs in the Hub. Heartbeats originate in the module UI event loop. Runtime metadata and logs live beside settings under `module-runtime/<module id>/`.

Normal close invokes the existing module review inside its own process. Force actions require a user confirmation and use the owned QProcess or a Linux pidfd to avoid killing a reused PID. Restart waits for exit. Shared settings use a short bounded lock, delta merges and atomic replacement, while module geometry is stored separately. Activity locks have a bounded wait, recovery of interrupted attempts is module-scoped, and non-book hosts do not inherit Book-inator reader ownership. Installed module hosts retain the shared installation lock while alive.

Workspace selection snapshots are cached from module heartbeats, avoiding synchronous catalog access from the Hub. Restores await module acknowledgements and time out without freezing the coordinator. This is staged coordination, not an all-windows atomic transaction: a cancelled review stops further work and pauses autosave without reversing completed or in-flight window changes. Existing workspace files are retained. Each host uses a separate private workspace journal.

## Central administration and module databases (2026-10-05)

The [ecosystem guide](mediaintor%20hub/medianinator%20hub%20eco%20system.md) guides the separation between Hub administration and module content. [HubStore](mediainator/hub_store.py) stores the local user, profile and device identities, shared preferences, module settings, module registry and library connections. This version keeps one local user/current profile; multi-user login, role enforcement and profile-switching UI are not introduced. Profile identifiers remain stable across migration.

| Owner | Database | Contents |
| --- | --- | --- |
| Hub | Configuration root / `Hub.db` | Users, profiles, devices, preferences, module settings, installed-module registry, library connections |
| Book-inator | Application data / `Books/Bookinator.db` | Profile/library/book-scoped ratings and reading-position provenance |
| Calibre | Selected library / `metadata.db` | Authoritative book metadata and format catalog; remains externally managed |
| Movie-inator | Application data / `Movies/catalog.sqlite` | Movie catalog and module-owned personal data |
| Music-inator | Application data / `Music/catalog.sqlite` | Music catalog and module-owned personal data |
| Paper-inator | Application data / `Paper/profiles/<profile id>/library.sqlite` | Research library, notes and relationships |
| Each of Game, Document, Stamp, Coin, Recipe, Video and Picture | Application data / `Collections/<module id>/profiles/<profile id>/catalog.sqlite` | That module's own content and personal records |

Explicit catalog/library overrides retain their existing meaning. The Hub registers these locations without opening or relocating the content. It rejects configurations that assign the same database to different modules, including resolved symlinks and existing hard links. Modules refer to centrally defined profile IDs; their database backups do not depend on cross-database SQL foreign keys.

Hub initialization validates legacy settings, creates a temporary database transactionally, then publishes it atomically. Active legacy module windows block the first migration so JSON and SQLite cannot become competing live stores. Unknown schemas and malformed legacy files are preserved and reported. Book ratings and reading-progress JSON migrate lazily on first access into Bookinator.db; per-source migration markers prevent cleared ratings or newer progress from being overwritten by stale legacy files. Original JSON and Calibre files are retained. Operational activity/workspace/recovery journals continue using their existing formats and are not folded into content databases in this change.

Book metadata review offers Keep existing, Overwrite with incoming edits, and Merge. Merge fills empty values, combines authors/tags without case-insensitive duplicates, and requires explicit resolution of differing non-empty scalar fields. Series names and numbers are reviewed together. These choices update a draft; the existing protected Calibre save, identity checks and conflict recheck remain authoritative. File-import Copy/Move/Link choices are separate from metadata handling.

## Reviewed online catalog proposals

`metadata_sources.py` provides read-only TMDb, MusicBrainz/Cover Art Archive, Crossref and Wikidata adapters. `download_metadata.py` bounds responses, restricts HTTPS destinations and credential redirects, spaces request starts, validates structured metadata and implements field-level Keep/Overwrite/Merge. `catalog_download_ui.py` runs requests on retained workers, discards results after cancellation, caches validated primary artwork and hands accepted values to existing editor drafts. It never writes catalog records; each editor's normal Save and optimistic revision check remain authoritative.

Movie, Music and Paper schema 3 adds a JSON `catalog_metadata` column to the work/item table. Native editable fields remain in their existing columns. Structured extension fields include external IDs, provider/source/time, release or bibliographic detail and music track reference data. Migration from schemas 1 and 2 runs inside the existing write transaction. Stamp uses its existing JSON field store with added validated domain fields. Artwork is a module-local content-addressed cache; canceled previews can leave cache files, and catalog removal does not delete image files. No provider writes, private collection synchronization or credential persistence is implemented.

## Reports and user preferences

`reports.py` normalizes saved module snapshots and renders escaped standalone HTML without resource links. `report_ui.py` supplies field/scope selection, preference slots, asynchronous generation, and a resource-blocking Qt viewer with HTML save/print/copy/find. Module registration in the Hub attaches the shared workflow to each module panel. Book enrichment reads Calibre metadata in a read transaction and verifies book UUIDs.

Central `Reports.sqlite`, beside `Hub.db`, contains `report_preferences(user_id,module_id,slot,name,options,is_default)`. A slot CHECK restricts values to 1–5, the composite primary key prevents a sixth slot, and a partial unique index permits only one default per user/module. Preference writes run in transactions. Hub profiles resolve to their owning user; legacy JSON installations fall back to profile identity. Saved choices do not include item identities or catalog contents, and are separate from device-scoped general settings.

Currency-inator uses `Collections/currencyinator/profiles/<profile-id>/banknotes.sqlite`. Hub connection registration and database details resolve this same filename. Existing financial catalogs and their attachments are retained separately; the collector does not read or migrate financial rows.

## M20 Document processing

DocumentPanel replaces the generic document collection UI. Legacy catalog.sqlite remains untouched; profile-scoped DocumentJobs.sqlite stores job specifications, status, output references, errors, retry ancestry and the saved workspace. The Hub registers the job database. DocumentJobs runs a serial continue-on-failure queue through isolated document_worker subprocesses. Workers use pypdf for PDF page manipulation, Poppler for extraction and an isolated LibreOffice profile for conversions. Outputs are built in temporary job directories and published into unique destination subfolders; source files are never modified. Normal close is refused while a queue is active; interrupted jobs are retained for review/retry. Linux parent-death signalling ends orphan workers. Reports/exports snapshot history records.

### OCR and Office working copies

OCR jobs render PDF pages individually with pdftoppm and run Tesseract with validated language selections; recognized pages are assembled with pypdf, and both searchable PDF and text are published into the job output directory. Office-edit jobs copy and hash-verify inputs before publication. The GUI launches the associated LibreOffice component detached against only the published output. External Office editing is not tracked as an active document job or controlled during module closure.

## Organize-inator intake boundary

The existing per-profile Organize catalog also holds intake_files, intake_groups, intake_members and intake_rules. Collections/projects/topics and annotations reference paths only. Organization journals remain the authority for physical copy/move/link/undo. Background workers scan/hash and execute plans; GUI controls capture protected roots before submission. Rules cannot be edited during a pending operation. Registered library roots and recognizable catalog directories are excluded; this is not discovery of every externally linked managed asset. Document content processing remains exclusively in Document-inator.

## Metadata artwork thumbnails

The shared thumbnails loader runs bounded image decoding, HTTP(S) image retrieval and first-page Poppler rendering in worker threads. Qt pixmaps are created only on the GUI thread. Source paths, size and modification time key the local thumbnail cache. Collection thumbnail overrides use an optional thumbnail_path field in the existing JSON record; Movie/Music/Paper retain the override in catalog_metadata. No schema migration is required. Chosen images are copied as small PNGs into thumbnail-overrides beside the database; canceled drafts may leave harmless unreferenced copies there. Book keeps Calibre authoritative for its cover. Organize/Document bypass thumbnail loading. No image data is embedded in report or catalog exports; ordinary backup must include thumbnail-overrides.

## Online metadata boundary and preferences

online_metadata.Preferences stores consent/provider/manual-site/source-origin choices by profile and module in central OnlineMetadata.sqlite. Credentials are never serialized; module processes hold optional API access in session memory. Import paths enqueue only successfully affected item IDs, deduplicating targets. ImportReview leaves file-import transactions independent from metadata drafts and uses each module's existing editor/save/conflict handling. Book retains Calibre as the catalog authority. Document/Organize bypass this workflow.

Existing provider transports retain their host restrictions and bounded workers. The source-page connector accepts approved HTTPS URLs, refuses redirects pending approval of the final URL, limits page size/time, parses JSON-LD without executing JavaScript or following its context URLs, filters supported item types, and maps only permitted public fields. Unknown/private fields cannot overwrite notes, ratings or ownership information. New artwork fetches check module consent; already cached artwork can be rendered offline. Explicit browser links remain manual actions.


## Movie/Music soundtrack connections — requested 2026-11-02

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).

## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).


## Shared assistance ecosystem

`assistance_core.py` binds stable assistance IDs to real module controls and stores assistance preferences per profile/module outside catalogs. `assistance_content.py` reads installed English articles and existing module guides and provides deterministic local search. `assistance_ui.py` installs the same core Help entries in the process Hub and module windows: onboarding, tours, contextual help, task choice, troubleshooting, reports and the live command palette. Interactive guidance observes control signals, while explanatory mode remains keyboard navigable; a final task check requires explicit result verification.

`assistance_practice.py` prepares a fresh synthetic profile, sample files and separate catalog paths, then launches an independent Hub. It strips the Sample Lab registration environment, isolates XDG and Calibre settings and retains normal compatibility checks. Practice processes are detached from their originating Hub, so closing real-data guidance cannot terminate a practice session with unsaved edits. Practice folders are retained until the user explicitly removes them after closing all practice windows.

Installed bundles include `help_assets`, guides and the assistance Python modules. No AI service is used. Problem reports collect no catalog or log data automatically and only open an external GitHub draft after explicit user action. See [decisions](help_ecosystem_decisions.md) for confirmed requirements, rationale and deferrals.
