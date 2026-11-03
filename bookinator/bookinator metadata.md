
You said:
Book-inator Metadata:
which metadata would you suggest that the bookinator could download and add to library
Copilot said:
For Book-inator, I would think about metadata in three layers:

1. Essential Metadata (Mature Library Basics)
This should be downloaded automatically whenever possible.

Identification
Title
Subtitle
Series name
Series number
ISBN-10
ISBN-13
ASIN (for Kindle books)
Edition number
Author Information
Primary author
Co-authors
Editors
Translators
Illustrators
Publication
Publisher
Publication date
Original publication date
Country
Language
Classification
Genre
Subgenre
Tags/keywords
Audience (Adult, YA, Children)
Fiction / Non-fiction
2. Discovery Metadata (What Helps Users Browse)
This makes the library feel much richer.

Book Description
Short summary
Full synopsis
Back-cover text
Series Information
Previous book
Next book
Complete series listing
Recognition
Awards won
Bestseller status
Notable recommendations
Reading Metrics
Page count
Estimated reading time
Word count (approximate)
3. Cover and Media
I would definitely support:

Images
Cover image
Alternate covers
Different edition covers
Extra Media (Later)
Author photo
Publisher logo
Maps included in fantasy books
Sample pages
Personal Library Metadata
This is arguably more valuable than downloaded metadata.

Ownership
Owned
Wishlist
Borrowed
Lent out
Acquisition
Purchase date
Purchase source
Purchase price
Storage
Shelf
Room
Box
Collection
Example:

Living Room
 └─ Bookshelf 2
     └─ Shelf 4
Reading Metadata
Book-inator should shine here.

Reading Status
Not started
Reading
Paused
Finished
Abandoned
Progress
Current page
Current chapter
Percentage complete
Dates
Date started
Date finished
Last opened
Ratings
Stars (1-5)
Personal score (1-10)
Review
Short review
Full review
Knowledge Management Metadata
Since you're building Paper-inator as well, I would prepare Book-inator for future knowledge-management features.

Notes
Notes
Highlights
Quotes
Links
Related books
Related papers
Related web links
Related knowledge items
Example:

Dune
 ├─ Related Book: Foundation
 ├─ Related Paper: Ecology of Deserts
 └─ Note: Political systems
Metadata I Would Download Automatically
My recommended metadata download set:

✅ Title
✅ Subtitle
✅ Authors
✅ Series
✅ Series number
✅ ISBN
✅ Publisher
✅ Publication date
✅ Language
✅ Genre
✅ Description
✅ Cover image
✅ Page count
✅ Tags/subjects

Everything else can be optional.

If I were designing M15 today
I would define a simple Metadata Provider Adapter:




Plain Text
Metadata Source
├─ Google Books
├─ Open Library
├─ ISBNdb
├─ Goodreads (if allowed)
└─ User-defined sources
Book-inator requests metadata from the adapter and stores a normalized internal format. This prevents being locked to a single provider and fits very well with your Hub-and-module architecture.

For your long-term Media-inator ecosystem, I'd also add two fields from day one because they become very hard to retrofit later:




Plain Text
External IDs
 ├─ ISBN
 ├─ OpenLibrary ID
 ├─ Google Books ID
 └─ Future provider IDs

Source Tracking
 ├─ Imported from
 ├─ Import date
 └─ Last metadata refresh
Those two decisions will make future metadata updates, syncing, and provider switching much easier.


## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](../USER_GUIDE.md#related-books-movies-and-music), [technical design](../technical_design_media_links.md) and [validation](../test_data/2026-11-03_media_links/README.md).
