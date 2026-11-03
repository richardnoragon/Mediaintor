
You said:
Music-inator Metadata:
which metadata would you suggest that the Music-inator could download and add to library
Copilot said:
For Music-inator, I would separate metadata into four tiers:

Tier 1: Core Metadata (M18)
This is the metadata I would definitely support first.

Album
Album title
Album artist
Release year
Original release date
Genre
Album type
Album
EP
Single
Compilation
Live Album
Soundtrack
Track
Track title
Track number
Disc number
Duration
Explicit flag
Featured artists
Composer
Lyricist
Artwork
Album cover
Artist image (optional)
Tier 2: Collection Metadata
These fields make the library much more useful for browsing and filtering.

Artist
Country
Active years
Artist biography
Website links
Album
Label
Catalog number
Barcode
Recording year
Release country
Technical Audio
Codec (MP3, FLAC, AAC...)
Bitrate
Sample rate
Bit depth
Channels
File size
As a collector, I consider the technical metadata nearly as important as the music metadata.

Tier 3: Discovery Metadata
This is where Music-inator becomes more interesting than a basic player.

Genres
Instead of one genre:

Rock
Alternative Rock
Progressive Rock
Art Rock
Mood
Examples:

Energetic
Melancholic
Relaxing
Aggressive
Uplifting
Themes
Love
Space
Fantasy
Politics
Nature
Similar Artists
Pink Floyd
→ Porcupine Tree
→ Steven Wilson
→ Riverside
Influences
Useful when exploring new music.

Tier 4: Collector Metadata
These fit very well with your existing Media-inator philosophy.

Ownership
Owned
Wishlist
Borrowed
Lost
Source
CD Rip
Vinyl Rip
Purchased Download
Streaming Import
Promotional Copy
Personal Fields
Rating (1-10)
Favourite
Date Added
Last Played
Play Count
Personal Notes
I would absolutely include these because M18 already has profiles and ratings.

Metadata I would download automatically
If you later add online lookups, I would prioritize:

MusicBrainz
Artist metadata
Album metadata
Release metadata
Genre
Relationships
Cover Art Archive
Front cover
Back cover
CD/disc scans
Discogs
Label information
Catalog numbers
Release variants
Country releases
Last.fm
Similar artists
Tags
Popularity
Wikidata
Artist biography
Country
Formation dates
My Recommended M18 Scope
If I were defining M18 for your project, I would stop at:

✅ Tags from audio files

✅ Technical file metadata

✅ Album artwork

✅ Personal ratings/favourites

✅ Date added

✅ Play count

✅ Notes

❌ Online artist biographies

❌ Similar artists

❌ Discographies

❌ Lyrics

❌ MusicBrainz synchronization

Those online enrichment features are excellent candidates for M20-M22, after the library, scanning, playback, and profile systems have proven stable.

For the long-term vision of Media-inator, I would eventually make Music-inator's metadata model parallel the Movie-inator model:




Plain Text
Artist
 └─ Album
     └─ Edition
         └─ Copy
             └─ Tracks
This gives you consistency across modules:




Plain Text
Book-inator:
Author → Book → Edition → Copy

Movie-inator:
Movie → Edition → Copy

Music-inator:
Artist → Album → Edition → Copy → Tracks

Paper-inator:
Knowledge Item → Version → Attachment
That consistency will make your M16 Hub integration and future cross-module search much easier to maintain.


## Movie/Music soundtrack connections — requested 2026-11-02

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](../USER_GUIDE.md#related-books-movies-and-music), [technical design](../technical_design_media_links.md) and [validation](../test_data/2026-11-03_media_links/README.md).

## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](../USER_GUIDE.md#related-books-movies-and-music), [technical design](../technical_design_media_links.md) and [validation](../test_data/2026-11-03_media_links/README.md).
