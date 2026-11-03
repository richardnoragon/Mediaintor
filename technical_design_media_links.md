# Shared Book/Movie/Music relationships — implementation

References: SOUNDTRACK-01 and MEDIA-LINKS-02. Implemented in the development source on 2026-11-03. Installed releases are separate; no promotion or deployment is implied.

## Storage and identity

`related_core.py` stores relationships in `app_data/MediaLinks.sqlite`, schema 1 (`PRAGMA user_version`). Each row belongs to a profile and contains a source endpoint, target endpoint, relationship type and descriptive endpoint snapshots. A relationship is read from either side; deleting it removes that one relationship from both sides. Updates use SQLite transactions and a five-second busy timeout. Unsupported relationship databases are refused.

Endpoints use module + catalog UUID + record kind + record ID. Movies and albums use their native IDs; songs use the native edition-track ID, with a stable file-ID fallback for audio copies without catalog tracks. Books use Calibre library UUID + book UUID. Series use the Calibre series ID, so a renamed series retains its identity. Series membership is resolved from the current catalog; its relationships appear on every current member. There is no inferred transitive relationship between books, movies and music.

Catalog readers use SQLite `mode=ro` and `query_only=ON`. They do not initialize, migrate or modify Calibre, Movie or Music catalogs. Movie/Music schema 3 is supported; older catalogs must first be opened normally in their owning module. Trash is excluded. Existing media files and eligible supporting attachments provide availability. Physical-only and fileless records are excluded from new suggestions and manual target search. Existing links retain descriptive snapshots when records/catalogs/files become unavailable.

Back up MediaLinks.sqlite alongside Hub/profile settings, the source catalogs and media files while applications are closed. Catalog JSON exports and reports retain their existing scope; they are not relationship-store backups. Playlists are generated under `app_data/RelatedPlaylists` and are disposable.

## Matching, availability and UI

`related_ui.py` installs one Related books/movies/music button in Book, Movie and Music. Opening the dialog reads the current profile's configured catalogs in a worker. File availability checks are performed there and cached for rendering. Refresh explicitly rereads catalogs and checks file availability; selection changes in the main catalog do not trigger matching.

Suggestions compare normalized titles, including soundtrack/score suffix removal and conservative title similarity. They are labelled suggestions, include descriptive metadata where available and are never saved automatically. The user can search local catalogs by title/descriptive fields and manually link a book, series, movie, album or song. Confirmation, typed relationships and explicit direction are required before saving. Users can edit or remove an existing link from either side, including an inherited series link (which affects all members).

Related results are grouped by Books, Movies and Music. A source selector permits choosing the current album or one of its exact tracks, or the current book or its entire series. Track Display opens the owning album and a read-only track list with the exact track highlighted. Series Display offers its members in catalog series order; unavailable members are labelled.

An album qualifies with at least one accessible track; missing files or an incomplete file count relative to its edition track list produce Incomplete. Playback uses available tracks in the chosen copy, in disc/track order. A series qualifies with at least one accessible member. Previously saved targets with no accessible files remain visible as Unavailable, with Play/Read disabled. Physical copies remain future scope.

## Cross-process navigation and playback

The source module sends a related_navigate event to the Hub. The Hub validates the profile/module/action, opens or focuses the destination through the existing ModuleProcesses coordinator, and queues the navigation command until its host is ready. The destination validates the snapshot and profile, resolves the endpoint against its own configured catalog, rereads availability and respects editor/import/loading guards. No media paths or executable commands are accepted from the navigation payload.

Display clears destination filters to reveal the record, selects it and does not launch a reader/player. Read/Play selects the record, asks for a copy/format when ambiguous, then uses the existing reader/player integration. Audio-only Book-inator items use the music player; links do not duplicate records across catalogs. Eligible supporting ebook attachments use the desktop opener as existing attachment workflows do. Drive/file availability is rechecked before launch. Closing a window during catalog lookup is blocked until the worker finishes, preserving the normal save/close flow.

## Verification and limits

See [test evidence](test_data/2026-11-03_media_links/README.md). Coverage includes reciprocal relationships, confirmation/cancellation, many-to-many links, catalog/profile isolation, series membership/order, digital eligibility, incomplete albums, unavailable links, exact-song playback/display, copy/format selection, ebook/audiobook actions, read-only catalog access, editor guards and real module sockets/closed-module routing.

Matching provides candidates, not authoritative adaptation or soundtrack metadata; manual search/linking remains available for differently named works. A track deleted and recreated by an edition-track-list replacement gets a new ID; an old relationship remains unavailable until corrected manually. Series deletion/merging or catalog replacement likewise requires reviewing stale links. Physical-only support is recorded in the roadmap. Owner desktop acceptance and installation into an Everyday package are not claimed by automated source tests.
