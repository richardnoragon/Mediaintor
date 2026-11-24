# Media-inator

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

## Module-specific help — 2026-10-08

Each module now opens its own USER_GUIDE.md from its module folder. The [Hub guide](mediaintor%20hub/USER_GUIDE.md) covers only Hub operations and links to all thirteen module guides. Repeated guide links are blocked within a help session, with a Contact developer button offering a copyable local report until a contact address is supplied. Closing help starts a fresh session.

## Book, Movie and Music actions — 2026-10-08

Book-, Movie- and Music-inator now provide **Actions → Add, Edit, Attach Files, Move to Trash, Restore**. Commands use checked items, falling back to the current item. Add creates a record without requiring a media file; Edit opens a dedicated editor (with an item chooser for multiple checked records). Trash preserves records, metadata and files; Restore is available only in the Trash view. Book trash is stored in Book-inator’s database and leaves Calibre untouched. Attach Files supports Copy, Move and Link for media and supporting documents. See the [workflow details](USER_GUIDE.md#book-movie-and-music-item-actions).

## Expanded Sample Lab — 2026-10-08

Added five-case sample coverage and a confirmed **Reset Sample Lab…** Hub button that restores the disposable lab, retains a dated backup and relaunches. The previous lab is preserved. [Usage and limits](USER_GUIDE.md#expanded-sample-lab-and-reset--2026-10-08).

## Local main verification — 2026-10-07

**518 test executions in 55 isolated test files passed**, plus real Sample Lab import/edit/undo/report scenarios across all thirteen modules. All 215 original lab files remained unchanged. See the [integration evidence](test_data/2026-10-07_integration/README.md) for fixes, commands and remaining acceptance limits. Local `main` is the consolidated further-testing baseline; remote branches and release gates are unchanged.

Media-inator is a Python/PyQt6 desktop Hub for Ubuntu/KDE that organizes media, documents, collections and collectible paper money. Modules share preferences, five-star ratings, activity/recovery tools and saved workspaces.

Available modules: **Book-, Movie-, Music-, Paper-, Game-, Document-, Stamp-, Coin-, Recipe-, Video-, Picture-, Currency- and Organize-inator**. Video covers home/online videos separately from movies; Currency catalogs collectible banknotes and paper money, alongside Coin-inator for coins.

Storage: **Hub.db** centralizes local user/profile administration and preferences. Each module owns its content database; Book-inator keeps ratings/progress in **Bookinator.db** alongside the authoritative Calibre library. See the [storage and migration guide](USER_GUIDE.md#central-user-administration-and-separate-databases).

Development version: **0.1.0a1** (`0.1.0-alpha.1`). Source features, packaged candidates and accepted Everyday installations have separate status; see [Roadmap](ROADMAP.md) and [Changelog](CHANGELOG.md).

Book, Coin, Movie, Music, Paper and Stamp editors offer metadata downloads with **Keep / Overwrite / Merge** review and explicit Save. See [metadata workflows and provider requirements](USER_GUIDE.md).
All modules offer selectable HTML reports, printing, and five named report preferences per user/module, including a default. See [Reports](USER_GUIDE.md#reports-in-every-module).

## Run

From this checkout with the required Python/PyQt6 runtime installed:

```sh
python3 -m mediainator
```

Choose a module button on the Hub. Each module opens in its own process and window; selecting a running module focuses it. Right-click a module button for close and restart controls. Book-inator opens an existing Calibre library; protected library operations require the verified Calibre/runtime combination. Dependency declarations are in [pyproject.toml](pyproject.toml); verified prerequisites and per-user installation instructions are in [packaging/INSTALL.md](packaging/INSTALL.md).

For a read-only sample preview:

```sh
python3 -m mediainator --sample
```

To try writable new-module catalogs with disposable data:

```sh
python3 -m mediainator --sample --collection-library /tmp/mediainator-collections
```

These commands run the source checkout. Installed packages have their own launcher and version.

## Documentation

Start with the [documentation index](TOC.md) or [user guide](USER_GUIDE.md). Detailed information formerly in this README now lives in:

- [Architecture](ARCHITECTURE.md) and [decisions](DECISIONS.md).
- [Roadmap and milestone history](ROADMAP.md) and [changelog](CHANGELOG.md).
- [Testing](TESTING.md) and [contributing](CONTRIBUTING.md).
- [Security and data protection](SECURITY.md) and [license status](LICENSE.md).

The project redistribution license has not yet been established. See [LICENSE.md](LICENSE.md) and the existing package notices before considering public distribution.

**Organize-inator** analyzes local folders, previews document/video/music destinations, keeps matching companions together and records confirmed copy/move/link operations for undo. See the [user guide](USER_GUIDE.md#organize-inator).

Current menu update (2026-10-08): Module menus are ordered Close, Actions, Tools, Settings, Help; Close saves and closes just like the window’s × button. Hub preferences are under Settings; common import/export/report commands are under Tools, and Refresh is under Actions. **Book automatic refresh is temporarily disabled**—use Actions → Refresh after edits/imports. Details are in the [user guide](USER_GUIDE.md#module-tools-and-settings-menus).

Metadata editor update (2026-10-08): Tools → Metadata editor is available in Book, Coin, Currency, Game, Movie, Music, Paper, Picture, Recipe and Stamp. Document, Video and Organize are explicitly marked awaiting user input. The new Currency guide describes coins; adapting it to banknotes awaits clarification. See [metadata editor scope](USER_GUIDE.md#metadata-editors--2026-10-08).

Coin, Currency, Game, Movie, Music, Picture, Recipe and Stamp now have Book-style checkbox selection and a selected count. [Selection behavior](USER_GUIDE.md#checkbox-selection--2026-10-08).

Online metadata settings include **Test provider URL / credentials** and **Test website on current line**. Tests preserve catalog data and saved consent; API credentials remain session-only. See each module’s user guide for details.


## Movie/Music soundtrack connections — requested 2026-11-02

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).

## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).


### Help ecosystem (development source)

The Hub and all current modules share English offline onboarding, tours, context help, searchable guides, guided tasks, isolated synthetic practice, troubleshooting, a learning center, shortcuts, release notes, problem reports, command search and optional weekly tips. Open the Help menu; F1 provides context, Ctrl+Shift+H searches help, and Ctrl+Shift+P finds commands. See [owner decisions](help_ecosystem_decisions.md) and [validation evidence](test_data/2026-11-08_help_ecosystem/README.md). The previous Docker/USB build predates this source implementation.
