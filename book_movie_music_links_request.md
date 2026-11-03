# Book/Movie/Music relationships — request 2026-11-03

Reference: MEDIA-LINKS-02. Status: implemented in development source; automated validation recorded separately; not installed/promoted.

## Confirmed scope

Extend the [Movie/Music relationship behavior](movie_music_soundtrack_request.md) to reciprocal Book-inator ↔ Movie-inator links and direct Book-inator ↔ Music-inator links. A book can relate to music without any film relationship. Do not infer a movie or create transitive links merely because a book and music are connected.

By analogy with SOUNDTRACK-01, carry forward: many-to-many relationships editable from either endpoint; manual linking plus automatic suggestions requiring confirmation before saving; matching on opening the related-items button; local catalog search after No match; current-profile configured catalogs even when modules are closed; a display/open action choice and user selection between available copies; retention of unavailable saved links with the open/play action disabled. Music albums with at least one playable track qualify and show Incomplete if tracks are missing. Books qualify with an accessible ebook or audiobook file, including audio-only books. Ebooks offer Display / Read; audiobooks offer Display / Play.

## Confirmed extension decisions

- Book/Movie types: film adaptation, novelization, inspired by and generically related, with relationship direction preserved.
- Book/Music types: inspired by, music mentioned in the book, reading playlist and generically related. Audiobooks qualify through their existing Book-inator or Music-inator catalog record; linking does not create a duplicate. An audiobook does not require a companion ebook file.
- Exclude physical-only books from the first version. Possible physical-book support is explicitly deferred to the roadmap. Physical-only movies/music remain excluded under SOUNDTRACK-01; the user is considering possible future support for these too, without approving it for the first version.
- All three modules use one **Related books/movies/music** button, with results grouped by Books, Movies and Music.
- Support links to an entire book series as well as individual books. Series are not deferred.

## Confirmed series navigation and reading/playback

- A series-level relationship appears on every member book. Display from a linked movie/music item opens the series and lets the user choose a book.
- A series qualifies if at least one member has an accessible ebook/audiobook file. Clearly identify unavailable members; do not enable Read/Play for unavailable files.
- Ebooks offer **Display / Read**, with a format chooser when multiple readable formats exist.
- Audiobooks offer **Display / Play**, with a copy chooser when multiple copies exist.
- Use the existing Book-inator or Music-inator audiobook record without creating another record. Audio-only books qualify without an ebook file.

## Clarification status

The user confirmed all series, availability, ebook and audiobook behavior above. Implementation is present in the development source; see [technical design](technical_design_media_links.md) and [test evidence](test_data/2026-11-03_media_links/README.md).

## Technical design and verification

Use stable catalog-scoped identities without modifying Calibre metadata merely to store relationships; relationships are stored separately in MediaLinks.sqlite. Respect unsaved edits and existing reader/player workflows. Test all three reciprocal module pairs, direct book/music links without movies, many-to-many relationship types/direction, availability, file-format/copy choice, local-only suggestions/search, confirmation, closed-module navigation, profile/catalog separation and persisted unavailable links, series-link visibility on every member, series navigation and book choice, partially available series, ebook format choice, audiobook copy choice and audio-only books without duplicate records. Feature code and automated coverage are implemented; see the linked test evidence.

## Deferred items

- **MEDIA-LINKS-02-D1 — Physical-only books:** excluded from the first version; consider future relationship discovery/display for physical books without accessible digital files. User explicitly requested roadmap tracking.
- **MEDIA-LINKS-02-D2 — Physical-only movies/music:** possible future support under user consideration; current digital-file eligibility remains unchanged. No implementation commitment or date.

Both items are tracked in the [Media-inator roadmap](ROADMAP.md#physical-media-relationship-support--future-consideration). Series support is confirmed first-version scope, not a deferred item.
