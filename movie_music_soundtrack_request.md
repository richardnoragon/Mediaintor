# Movie/Music soundtrack connections — request 2026-11-02

Status: implemented in development source; automated validation recorded separately; not installed/promoted. Reference: SOUNDTRACK-01.

## Confirmed requirements — 2026-11-03

- Cover whole soundtrack albums, individual songs/tracks and film-score albums.
- Provide both automatic match suggestions and manual linking. Saving any suggested link always requires user confirmation.
- Present related items behind the shared **Related books/movies/music** button agreed in MEDIA-LINKS-02 (originally named Related movies/soundtracks). Run automatic matching only when the user opens it, not on selection changes.
- Only entries with available playable files count as present for new matches; physical-only entries and catalog entries without available playable files do not qualify. An album qualifies if at least one track is playable, and must be labelled **Incomplete** when track files are missing.
- Retain saved relationships if files become inaccessible, including a disconnected drive. Keep those linked items visible as **Unavailable**, with Play disabled; do not silently delete or hide the links.
- Selecting a related item opens a dialog asking whether to **Display** or **Play** it. Display navigates to the related record; Play requests playback. Album playback includes all tracks; when multiple copies exist, the user chooses which copy to play.
- Allow users to add, correct and remove multiple soundtrack connections for a single movie from either module. One album or song can also connect to several movies: relationships are many-to-many.
- When nothing matches, show **No match** and ask whether the user would like to search the database. Search only the local Movie/Music catalogs; online discovery is outside this requested search.
- Lookup must work when the other module is closed, using the current profile's configured catalogs.
- Links have a soundtrack, score or song type. Display for a song highlights the exact track in its album.

Clarification preceded implementation as requested. The implementation is described in [technical design](technical_design_media_links.md); validation is recorded in [test evidence](test_data/2026-11-03_media_links/README.md).

## Resolved roadmap decision

**SOUNDTRACK-01-D1 — Library availability semantics: resolved.** Only entries with available playable files qualify. The earlier deferral and first-version prerequisite are superseded by the user's answer. See [Media-inator roadmap](ROADMAP.md#soundtrack-01-deferred-items).

## Clarification status

The requested user-facing scope is clarified and implemented in development source. Technical decisions are recorded in [implementation design](technical_design_media_links.md).

## Confirmed playback and display details

Album playback targets all tracks in the chosen copy. For an incomplete copy, play its available tracks and clearly label the album **Incomplete**; missing files must not cause the album to be treated as complete. If several copies exist, the user selects the copy. Song links identify individual tracks, and Display highlights the exact track within its album. New matches require at least one available playable file (the linked track itself for a song). Previously saved links remain visible as **Unavailable** with Play disabled when no relevant files can be accessed, including disconnected drives.

The distinction between an incomplete album and an unavailable saved link is explicit: at least one playable track qualifies an album as present but incomplete; zero playable tracks leaves an existing link visible as unavailable rather than qualifying it as a new playable match. Recheck availability before playback so a disconnected drive cannot leave Play incorrectly enabled.

## Technical design reference

Storage, stable identities, matching, navigation, availability, backup boundaries and known limits are recorded in [implementation design](technical_design_media_links.md). Online discovery is outside scope.

## Verification

Verify movie-to-music and music-to-movie display/navigation, confirmed and rejected suggestions, manual link editing, multiple matches, same-title remakes and unrelated albums, no matches, exclusion of physical-only/catalog-only entries, incomplete albums with at least one playable track, unavailable saved links with Play disabled, drive disconnection/reconnection, on-demand matching, closed/unavailable destination modules, profile/catalog isolation, stale/trashed records, unsaved edits and restart persistence. Extend coverage for export/report/backup only if included in the agreed scope. Automated results are recorded in [test evidence](test_data/2026-11-03_media_links/README.md).


## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).
