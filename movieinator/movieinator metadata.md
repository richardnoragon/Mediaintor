












You said:
Movie-inator Metadata:
which metadata would you suggest that the Movie-inator could download and add to library
Copilot said:
For Movie-inator, I would separate metadata into four tiers:

1. Core Metadata (MVP - I would definitely download this)
These are the fields users expect in every movie manager:

Identification
Title
Original title
Sort title
Release year
Release date
Runtime
Certification (PG, PG-13, FSK 12, etc.)
IMDb ID
TMDb ID
TVDb ID (optional)
Classification
Genres
Keywords / tags
Language(s)
Country of origin
Credits
Director(s)
Writer(s)
Producer(s)
Main cast
Composer
Cinematographer
Description
Plot summary
Short tagline
2. Artwork Metadata (Very valuable)
Media libraries feel much more complete with artwork.

Images
Poster
Fanart / backdrop
Logo (transparent PNG)
Banner
Thumbnail
Edition Artwork
Store separately per edition if desired:

DVD cover
Blu-ray cover
4K UHD cover
Steelbook cover
3. Collection & Organization Metadata
This is where Movie-inator can become stronger than many existing tools.

Franchise
Examples:

MCU
Star Wars
James Bond
Fields:

Collection name
Collection order
Series position
User Organization
Custom tags
Lists
Labels
Shelves
Examples:

Watch Soon
Family Movies
Christmas
Favorites
4. Technical Metadata (My strongest recommendation)
Since you like media organization and technical detail, this is where Movie-inator can shine.

Extract automatically via ffprobe/media libraries:

Video
Resolution
Width
Height
Aspect ratio
Codec
Bitrate
HDR type
Frame rate
Examples:

3840×2160
HEVC
HDR10
Dolby Vision
Audio
Audio codec
Channels
Sample rate
Language
Examples:

DTS-HD MA 7.1
Dolby Atmos
TrueHD
Subtitle Information
Language
Forced flag
SDH flag
File Information
File path
File size
Date added
Date scanned
Hash
Container
Examples:

MKV
MP4
AVI
5. Personal Metadata (Media-inator style)
I would keep this completely separate from downloaded metadata.

Per Profile
Rating (1-10)
Favorite
Watch status
Watch count
Last watched date
Notes
Progress
Started
Finished
Abandoned
Rewatch planned
This follows the pattern you already chose for Music-inator and Paper-inator.

6. Advanced Metadata (Future Milestone)
Not required initially, but useful later.

Awards
Oscars
BAFTA
Golden Globes
Financial
Budget
Revenue
External Ratings
IMDb score
Rotten Tomatoes
Metacritic
Links
Official website
Trailer URL
Wikipedia
My recommendation for M17/Movie-inator Alpha
If I were defining the Movie-inator metadata scope today, I would implement:

Downloaded
✅ Title
✅ Original title
✅ Year
✅ Runtime
✅ Genres
✅ Plot
✅ Tagline
✅ Directors
✅ Cast
✅ Poster
✅ Backdrop
✅ Collection/franchise
✅ IMDb/TMDb IDs

Extracted from file
✅ Resolution
✅ Codec
✅ Audio tracks
✅ Subtitles
✅ File size
✅ Container

User only
✅ Rating
✅ Favourite
✅ Watch count
✅ Last watched
✅ Notes
✅ Custom tags

This gives roughly 90% of the value for 20% of the implementation effort, which fits very well with your usual milestone philosophy for the -inator family: strong library core first, advanced metadata later.

Given your architecture, I would also store all external IDs from day one. Even if features such as trailers, actor pages, award lookups, or online syncing are deferred, those IDs become the stable key that future Movie-inator milestones can build on.


## Movie/Music soundtrack connections — requested 2026-11-02

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](../USER_GUIDE.md#related-books-movies-and-music), [technical design](../technical_design_media_links.md) and [validation](../test_data/2026-11-03_media_links/README.md).

## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](../USER_GUIDE.md#related-books-movies-and-music), [technical design](../technical_design_media_links.md) and [validation](../test_data/2026-11-03_media_links/README.md).
