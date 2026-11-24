# Decisions

This index records accepted project choices and links to their detailed sources. Dates are included where they are recorded. It does not convert template suggestions or historical proposals into new approvals.

## ADR-001 — Hub coordinates the suite

**Decision:** The Hub owns shared application services and coordinates module tabs, appearance, saved workspace structure and consequential close review. Modules own their domain data and workflows.

**Reason and consequences:** Shared behavior stays consistent while catalog models remain domain-specific. Current UI delivery uses tabs. Dynamic plugin loading, networking and multi-user policies need their own scope decisions.

Sources: [Hub constitution](mediaintor%20hub/constitution_hub.md), [M16 scope](milestone_16_hub_integration.md), [architecture](ARCHITECTURE.md).

## ADR-002 — Guard Calibre access and verify mutations

**Decision:** Browse through private snapshots; write through version-checked Calibre APIs under the accepted locking/access restrictions. The verified Calibre version is 9.2.1; unsupported runtimes block protected operations without an override. Only one Hub-owned reader is allowed, and external readers are not adopted or force-closed.

**Reason and consequences:** Library writes require a validated adapter and explicit review. Successful partial writes remain committed; later retries reconcile them. Calibre upgrades require revalidation.

Sources: [M1 access decision](m1_library_access_decision.md), [capability validation](calibre_capability_validation.md), [M6 design](technical_design_m6.md).

## ADR-003 — Preview imports and remember file handling

**Decision:** Offer Copy, Move and Leave in place/Link in every module import flow. Move is the initial default; the user may save another shared preference. A move removes the source after the stored file and catalog operation are verified. Previewing does not import files.

**Consequences:** Copy/link retain originals; links depend on external locations remaining available. Duplicate/invalid inputs are reported. Book imports use a symbolic link for linked formats; the other module catalogs record file references. Recovery follows the confirmed operation's handling choice.

Sources: [import options](mediainator/import_options.py), [file handling](mediainator/file_import.py), [user guide](USER_GUIDE.md#import-ebooks-and-choose-file-handling).

## ADR-004 — Shared personal ratings

**Decision, 2026-10-03:** Use 1–5 whole stars, with five dashes for unrated items; rating does not require completion, reading or watched state.

This is the **required guideline for present modules, future modules and updates**, superseding earlier 1–10 rating requirements. Exceptions must explicitly name the module/item scope and alternative behavior in its requirements; omission is not an exception. See [the suite rating requirement](mediaintor%20hub/mediainator%20hub%20features.md#personal-ratings--required-for-all-modules). Existing module granularity remains: album ratings in Music and Knowledge Item ratings in Paper; this change does not introduce separate track, copy, version or note ratings.

**Consequences:** Movie/Music legacy scales migrate transactionally, Paper adds nullable ratings, and older schema-only builds cannot open upgraded catalogs. See [migration details](ARCHITECTURE.md#ratings-and-schema-migrations).

## ADR-005 — Seven additional modules and their boundaries

**Decision, 2026-10-04:** Game covers video and tabletop games. Document covers general documents while Paper remains research-focused. Stamp and Picture cover their respective collections; Recipe stores recipes. Video covers home and online/YouTube-style videos separately from Movie. The initial financial scope for Currency was superseded on 2026-10-06: Currency now covers collectible banknotes and paper money.

**Superseded decision, 2026-10-04:** EUR is Currency-inator's initial changeable reporting currency. Rates are entered manually with an effective date. The current ledger supports decimal transactions and atomic transfers; there is no bank connection or automatic rate feed.

**Consequences:** The earlier M16 statement treating “Video-inator” as a naming mistake is superseded. All seven modules are available in development source. Their implementation does not itself publish or promote a package.

Sources: [current scope](mediaintor%20hub/mediainator%20hub%20features.md#seven-additional-modules--current-owner-scope-2026-10-04), [module definitions](mediainator/collection_specs.py), [guide](USER_GUIDE.md#seven-collection-modules).

## ADR-006 — Explicit preservation and recovery

**Decision:** Save/Discard/Cancel protects unsaved work; interrupted imports/batches and preserved drafts never resume automatically. For Book-inator, a failed Save followed by a failed explicit Retry can preserve outstanding edits separately from library data. Preservation is not a successful Calibre save.

**Consequences:** Activity exposes review/retry, discard and history deletion as distinct actions. Unresolved work blocks unsafe close/cleanup paths. Forced termination before preservation is not protected by draft autosave.

Sources: [M5 scope](milestone_05_hub_activity_recovery.md), [closing and recovery](USER_GUIDE.md#closing-and-recovery).

## ADR-007 — Personal packaging and milestone acceptance

**Decision:** Use a per-user bundle for the verified Ubuntu/KDE runtime, retain prior releases and user data, and separate source implementation, package validation, owner acceptance and Everyday promotion. Public publication requires separate instruction.

**Decision recorded after M7:** Future gates use explicit tests and pass/fail criteria; they have no mandatory elapsed-time requirement. M7's seven-day observation remains an outstanding condition, not a completed or waived requirement.

Sources: [M6 design](technical_design_m6.md), [M7 conditional acceptance](test_data/m7_daily_use/conditional_acceptance.md), [roadmap](ROADMAP.md).

## Open decisions

Project redistribution licensing remains unselected ([license status](LICENSE.md)). Public contribution/security intake and contacts are not established by the current personal-use workflow. Future networking, shared-collection editing/approval rules and backup-selection policies remain subject to the existing scope documents; see the [constitution's outstanding decisions](mediaintor%20hub/constitution_hub.md#14-outstanding-decisions).

**Decision, 2026-10-06:** Currency-inator is a paper-money collection manager analogous to Coin-inator. Remove the ledger workflows; retain former ledger databases untouched and store banknotes separately in `banknotes.sqlite`.

**Decision, 2026-10-07:** Consolidate the verified local working changes into `main` for further testing. Only `master` existed locally, so this is a commit and branch rename, not a multi-branch merge. The clean detached worktree and remote refs remain unchanged. Automated success does not close owner desktop acceptance gates.


## Movie/Music soundtrack connections — requested 2026-11-02

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).

## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).

## ADR-008 — Shared offline assistance across the suite

**Decision, 2026-11-08:** Include the Hub and every current module in one English, offline assistance ecosystem: per-profile first-use onboarding with Skip/Replay, explanatory and interactive tours, context help, actionable empty states, tooltips, searchable guides, guided tasks, troubleshooting, learning center, shortcut reference, release notes, problem reports, a command palette and occasional opt-out tips. Practice tasks use separate synthetic profiles and catalogs; real collections require an explicit choice. Existing edit/import/runtime guards remain authoritative. GitHub reports are prepared for user review and submission; nothing is sent automatically. AI assistance is deferred.

Detailed requirements, owner answers, implementation choices and later amendments: [help ecosystem decisions](help_ecosystem_decisions.md).
