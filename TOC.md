# Project documentation

This index implements the suggested structure in [Project Documents Templates/TOC.md](Project%20Documents%20Templates/TOC.md). The templates remain reference material; the root files contain project-specific information.

| Document | Contents |
| --- | --- |
| [README](README.md) | Overview, quick start and entry points. |
| [USER_GUIDE](USER_GUIDE.md) | Module workflows, imports, ratings, metadata, closing and recovery. |
| [ARCHITECTURE](ARCHITECTURE.md) | Hub/modules, storage relationships, shared services, adapters and extensions. |
| [DECISIONS](DECISIONS.md) | Accepted choices, rationale, consequences and unresolved decisions. |
| [ROADMAP](ROADMAP.md) | Current scope, open acceptance work and dated milestone history. |
| [TESTING](TESTING.md) | Test commands, disposable environments, verification evidence and known test-process issues. |
| [CONTRIBUTING](CONTRIBUTING.md) | Development/review expectations, documentation and personal release handoff. |
| [SECURITY](SECURITY.md) | Reporting status, privacy, protected operations, stored data and backup/recovery boundaries. |
| [LICENSE](LICENSE.md) | Existing unresolved project license/redistribution status and third-party notices. |
| [CHANGELOG](CHANGELOG.md) | Existing chronological change record and validation notes. |

## Existing detailed references

- [Hub constitution](mediaintor%20hub/constitution_hub.md), [features](mediaintor%20hub/mediainator%20hub%20features.md), [overview](mediaintor%20hub/mediainator%20hub%20overview.md).
- [Living implementation plan](implementation_plan_hub_bookinator.md) and [first-release scope](first_release_scope.md).
- Module/milestone technical designs are indexed in [Architecture](ARCHITECTURE.md#extending-a-module); historical milestone evidence is linked from [Roadmap](ROADMAP.md).
- [Installation/upgrades](packaging/INSTALL.md), [packaged user guide](packaging/USER_GUIDE.md), [troubleshooting](packaging/TROUBLESHOOTING.md), [Docker](packaging/docker/README.md).
- [Paper-inator planning documents](paperinator/) and [versioning reference templates](Versioning/).

## Material extracted from README

| Former README material | New home |
| --- | --- |
| Seven modules, running/browsing, ratings, editing, imports, bulk editing, closing and recovery | [USER_GUIDE](USER_GUIDE.md). |
| Rating ownership/storage and schema migrations | [ARCHITECTURE](ARCHITECTURE.md#ratings-and-schema-migrations). |
| Required rating guideline and later module-scope choices | [DECISIONS](DECISIONS.md). |
| Milestone statuses, M5 progress/acceptance, M18/M19 follow-ups, Docker-release status and superseded limits | [ROADMAP](ROADMAP.md). |
| Development commands and M2/M3/M4/M5 verification totals/links | [TESTING](TESTING.md). |
| Current access, settings, preservation and data-protection boundaries | [SECURITY](SECURITY.md), with historical wording retained and labeled in [ROADMAP](ROADMAP.md#early-book-inator-limitations-historical-excerpt). |

[CHANGELOG](CHANGELOG.md) retains its existing history. Root documentation is for the development checkout; package documents remain the payload used by the existing installer/build workflow.


## Movie/Music soundtrack connections — requested 2026-11-02

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).

## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).

- [Shared media relationship technical design](technical_design_media_links.md).


## Assistance ecosystem

- [Scope, owner answers and decisions](help_ecosystem_decisions.md)
- [Validation evidence](test_data/2026-11-08_help_ecosystem/README.md)
- [Getting started content](mediainator/help_assets/getting-started.md)
- [Learning center](mediainator/help_assets/concepts.md)
