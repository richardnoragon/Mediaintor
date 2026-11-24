# Project workflow reference

For end-user instructions, use the [Hub guide and module guide links](mediaintor%20hub/USER_GUIDE.md). Each module’s Help menu opens its own guide. This older combined reference is retained for existing documentation links.

This guide covers the current development source. [README](README.md) is the quick start; [TOC](TOC.md) indexes the documentation. Packaged builds carry their own [user guide](packaging/USER_GUIDE.md); consult the instructions shipped with the build you actually run.

## Hub and modules

Start the Hub and choose a module button. Open modules, window geometry, view preferences and selections are remembered. Use **Workspaces → Manage named workspaces…** to save or restore a layout. Restoring a workspace respects running imports and unsaved edits; it does not automatically replay unfinished work. The Hub uses shared appearance settings. Sample catalogs are read-only unless an explicit disposable catalog/library path enables writes.

Book-inator manages an existing Calibre library. Movie-inator catalogs movies, editions and owned copies. Music-inator catalogs albums, editions, discs/tracks and copies. Paper-inator organizes research Knowledge Items, versions, documents, notes, connections and projects. The other seven modules share collection workflows with their own fields.

## Hub settings and module launch buttons

The Hub provides one text-only launch button per registered module, labeled with its name (for example, **Book-inator**). Buttons are ordered alphabetically and reflow as the window resizes. Each module opens in a separate window and process. The Hub permits one instance of each module per settings profile. Clicking a running module focuses that window instead of opening another instance.

Status beneath each button shows **Installed** (ready to launch), **Starting**, **Running**, **Unresponsive**, or **Error**. Unavailable modules show **Not Installed**. A missing UI heartbeat for about six seconds marks a running module Unresponsive; a response restores Running. Startup has a longer timeout. An unresponsive module does not block the Hub or another module's UI.

Close a module with its window's close control, or right-click its Hub button and choose **Close**. **Restart** requests a normal close before launching a replacement. Both respect unsaved work, imports and owned readers. **Force close…** and **Force restart…** require confirmation because unsaved changes are lost and imports may need recovery. The replacement starts only after the old process exits. External readers and players are not force-killed.

Closing the Hub requests normal closure of its modules and keeps the Hub responsive while reviews are pending. A cancelled review keeps it open. If the Hub itself exits unexpectedly, surviving module windows retain their edits and instance locks; launching them from a replacement Hub reconnects to those windows. Activity and recovery are accessible from the Hub's **Activity and recovery** menu, selecting the relevant module.

Named workspaces retain their existing file format and selection identities. Restore now proceeds asynchronously across windows. Cancelling a review or a failed restore stops coordination; completed and in-flight window changes are not rolled back, and workspace autosave pauses until another restore or a workspace-list reload. Each module retains its own window geometry.

Open **Settings…** on the Hub:

- **General:** change the default Copy / Move / Link choice used by new import dialogs across all modules.
- **Appearance:** change the shared theme, accent, UI size and density.
- **Modules:** select any of the thirteen modules to change its applicable preferences, even while it is closed. Catalog modules expose Grid/List; Movie and Music expose external player commands; Paper exposes startup view and reader command; Currency exposes its catalog view. Book offers live Calibre library selection in normal mode.

Preferences save as controls change (text fields save when editing finishes). Failed saves retain the previous setting and show an error. Responsive module windows receive shared preference changes within about a second; settings for closed modules apply when they launch. Per-item metadata and search controls remain in their modules.

## Central user administration and separate databases

The Hub stores the current local user/profile, shared preferences, module settings and database/library connections in **Hub.db**. Each module keeps its own content database. Book-inator's **Bookinator.db** holds personal ratings and reading progress; **Calibre remains the main book catalog**. Multi-user accounts and Admin/Editor/Viewer permissions remain future work.

Before the first launch of this version, close the Hub and all module windows. The first launch migrates existing settings into Hub.db while retaining `settings.json`. Existing module catalogs stay in place. Book ratings and reading-progress JSON migrate when their data is first accessed, and those original files are retained too. After migration, SQLite is authoritative; editing an old JSON file does not change active data. Include Hub.db, each module database and managed files, and the Calibre library in backups. Activity, workspace and recovery files retain their existing locations and must also be retained.

In Book-inator's metadata editor, **Review metadata changes…** offers:

- **Keep existing metadata:** retain the existing values.
- **Overwrite with incoming metadata:** use the edited values for the supplied fields.
- **Merge metadata:** fill empty fields, combine authors/tags without duplicates, and explicitly choose between conflicting non-empty values.

Review updates the editor draft; **Save metadata** performs the protected Calibre save. The same choices appear if Calibre changes externally during editing. This does not change ebook duplicate detection, attachment-format protection or the separate Copy/Move/Link file-handling choices.

## Eight collection modules

**Game-inator, Document-inator, Stamp-inator, Coin-inator, Recipe-inator, Video-inator, Picture-inator and Currency-inator** are available from the Hub in the development source. They share searchable Grid/List catalogs, domain-specific editors with Save/Discard/Cancel, five-star ratings, status filters, tags and notes, file attachments, recoverable Trash, JSON export, and saved workspace/selection support. Catalogs belong to the current profile. Imports require a preview and confirmation and use the shared **Copy / Move / Link** preference (Move initially); identical contents, including files in Trash, are skipped. Missing linked attachments can be relocated after a content check.

| Module | Scope and fields |
| --- | --- |
| Game-inator | Video and tabletop games; platform/system, developer/designer, publisher, release year, genre, edition, players, play time, store URL and shelf/digital-library location. |
| Document-inator | General manuals, letters, forms and office files; author/organization, document date, reference number, version, language and collection. Paper-inator remains the research module. |
| Coin-inator | Collectible coins with catalog metadata, issue details, personal collection tracking, attachments and Numista downloads. |
| Stamp-inator | Physical stamp collections; country, issue year, series, catalogue number, denomination, condition, perforation, watermark, quantity, album location and acquisition details. |
| Recipe-inator | Recipes with servings, ingredients, method, cuisine/course, dietary labels, preparation/cooking times and source links. Imported files are attachments; recipe text is entered in the editor. |
| Video-inator | Home videos, recordings, tutorials and online videos such as YouTube; creator/channel, date, event, people, location and watch URL. Local video duration/resolution are proposed when ffprobe is available. Separate from Movie-inator. |
| Picture-inator | Photos, artwork, scans and screenshots; image thumbnails/dimensions, photographer/artist, album, date, location, people, camera and rights. |
| Currency-inator | Collectible banknotes and paper money: issuer, denomination, series, dates, serial numbers, catalog references, condition/grading, purchase details, storage and images/PDFs. |

Online video/source links open in the default browser; local attachments open in the associated desktop application. Video downloading and game launching are not included.

Live catalogs are stored under `Collections/<module id>/profiles/<profile id>/` in application data. Sample mode remains read-only unless an explicit disposable collection root is supplied:

```bash
python3 -m mediainator --sample --collection-library /tmp/mediainator-collections
```

Select the new tiles on the Hub. To use the normal profile data, run `python3 -m mediainator` without `--sample`. These are source changes; no installed package has been upgraded.

## Personal star ratings

Originally implemented for these four modules; the seven new modules follow the same guideline: **Book-inator, Movie-inator, Music-inator and Paper-inator**. Select an item, then click one of five rating positions to give it **1–5 whole stars**. **Clear rating** returns to **five dashes (`-----`)**. Unrated controls are grey but clickable, including newly imported, unread or unwatched items. Choosing a rating activates the stars immediately; reading, watched and favourite states stay independent. Ratings save immediately and survive restart, with save failures reported.

Storage, schema migration and rating granularity are documented in [Architecture](ARCHITECTURE.md#ratings-and-schema-migrations) and [Decisions](DECISIONS.md#adr-004--shared-personal-ratings).

## Run and browse books

```sh
python3 -m mediainator
```

Choose your Calibre library folder with **Settings → Choose library…**. Browse Grid/List, search title/author text, select a book and use its format buttons. Library location, view, selection, module state and geometry are remembered. Preferences save immediately.

Browsing and editor reads query private temporary copies. Readers open files in the selected library. Close Calibre and other readers before refreshing, reading metadata or saving. Only one hub-launched reader is allowed. External applications are not adopted or closed.

## Edit book metadata

Select a book, then **Tools → Edit metadata…**. M2 edits one book at a time: title, authors, tags, cover, series, series number and description. Draft changes show “Modified” and do not write to Calibre until **Save**. Successful writes are read back; title/author changes may make Calibre rename its folders and files. Catalog paths refresh afterwards. A renamed book can disappear from a search for its old title; clear or update the search to find it.

- Authors: Add/Remove/Up/Down preserve order. Commas in author names are allowed.
- Tags: Add/Remove; order does not matter. Commas are rejected because Calibre treats them as separators.
- Series: clearing hides the number. Any internally retained Calibre index is ignored, not a save error. A new series starts at 1 unless you edit it; zero and positive decimals are allowed.
- Description: paragraphs, bold, italic, bullet and numbered lists. Untouched HTML stays exactly as stored. No tables, images or HTML-source editor controls.
- Cover: choose a local image and preview it, or Remove cover. Save commits the change. Failed cover writes automatically attempt restoration from backup while retaining the proposed replacement for retry.

**Save / Discard / Cancel** review appears before leaving a modified record or requesting an explicit refresh. Cancel stops that action. Discard abandons only unsaved work; successful partial writes remain committed. If access is unavailable, fresh values reload when access returns. **Retry Failed Changes** rechecks current Calibre values for conflicts; **Keep Editing** leaves the draft available.

Conflicts show your value and Calibre's value per field, with Keep My Value / Use Calibre Value and global shortcuts. Cancel returns to the draft without writing. Failures distinguish saved fields, failed fields and unverified results. Cover recovery failures report the retained backup path.

**Temporary change (2026-10-08): Book-inator automatic library refresh is disabled.** Initial library loading still occurs, but timers, focus changes and edit/import callbacks do not reload it. Use **Actions → Refresh** after edits, imports or external changes. Dirty-editor, compatibility and reader-access protections still apply; if access is blocked, close other readers and request Refresh again. Re-enabling automatic refresh is a future follow-up after the redraw issue is resolved.

Book-inator’s **Tools** menu also contains **Duplicates…** and **Find / review…**. General preferences remain available under **Settings → Preferences…**.

## Import ebooks and choose file handling

Choose **Tools → File importer…**, select files/a recursive folder, or drop local EPUB/MOBI/PDF files onto the import window. Every batch requires a preview and **Confirm and import**. All module import dialogs offer **Copy files**, **Move files** (the default), or **Leave files in place and create a link**. Select **Use this as my preference for all modules** to save your choice. Move removes each source only after its library copy is verified and catalogued. Link retains the original location (a catalog reference for movies, music and papers; a symbolic link for ebooks), so keep that location available. Invalid/unsupported files and exact-content duplicates are reported; similar titles require an explicit action.

Choose **Create new book**, **Attach to existing book** or **Skip**. Attachments require an explicit destination and never overwrite an occupied format. If input files or relevant library state change after preview, use Retry to review the updated plan before confirming again.

Missing title/author use filename/Unknown fallbacks with warnings. **Show Needs Metadata Review only** finds imported books needing attention. The editor shows system-calculated **Metadata Completeness** separately from **Review Status**. Saving corrections does not clear review status; use **Mark Reviewed** explicitly after saving/discarding any draft.

**Stop after current item** verifies the active item before pausing. On restart, unfinished work is presented without automatic resumption. **Review / Retry / Discard Pending** preserve completed imports. Recovery finishes the file handling selected for each confirmed import; discarding pending work leaves its source files in place. Retry reconciles uncertain/partial imports, builds a fresh preview and still requires confirmation. Import journals and review markers persist under `imports` beside hub settings; corrupt/unsupported records are preserved and reported.

The same Copy / Move / Link preference applies to the eight collection modules. Their previews report duplicate contents, including files belonging to records in Trash. Currency-inator imports banknote scans as new records or attaches front/back images and PDFs to an existing banknote.

## Closing and recovery

Hub/module close reviews owned readers: **Close reader / Leave reader open / Cancel**. When unsaved metadata or a catalog refresh also needs review, one combined dialog includes those choices. Saving requires the reader to close first. Cancel stops the close. Metadata writes are not forcibly interrupted; wait for verification and retry closing.

Handled viewer close is limited to verified Calibre 9.2.1 process identity; no force-kill. Reader ownership persists across restarts. Catalog loading can be interrupted with confirmation. A reader's own close button closes only that reader.

Cover recovery JSON files are retained in `metadata-recovery` beside hub settings. They identify the library/book and hold original image bytes. Do not delete them while recovering a reported failure. A recovery error does not mean successful text changes were rolled back.

## Bulk book metadata editing

Use the checkboxes beside books, **Select all search results**, or **Clear selection**. The count includes selected books hidden by filtering. Selection survives sorting and view changes but clears when Book-inator closes. Open **Bulk edit / history…** to choose one operation: add/remove tags, set/clear series, or replace an exact author while preserving co-authors.

Set Series supports existing numbers (default 1 when absent), one fixed number, or a sequence with a non-negative start and positive increment. Drag or move books into order before **Build preview**. Uncheck books to exclude them; their numbers are not reassigned to other books. Review current/proposed values, then **Confirm changes**. Changing operation settings requires a fresh preview.

Conflicts are listed separately; unaffected books continue. Select a conflicting row and **Resolve selected conflict**, review the resulting preview and confirm. Close Calibre and readers before accessing the library. **Stop after current book** retains completed results and pending work. After restart, open history and choose **Review / Retry Pending** or **Discard Pending**; no batch resumes automatically.

Choose a history record and **Revert Batch** for a new preview restoring only its changed fields. Later edits trigger conflict review. History survives restart indefinitely until you delete it with confirmation; deletion removes the ability to revert that record. Review/discard pending work before deleting its recovery history.

## Activity and shared recovery actions

The Hub's collapsible Activity panel and Full History show attempts, outcomes and unresolved work. Dismissing an entry keeps its history and recovery data. The following detailed recovery semantics were introduced in M5; later UI labels identify the specific operation (for example, review pending imports or open a recovery draft).

Open **Hub → Activity → View selected details** (also available through Full History):

- **Review / Retry** opens the selected import/bulk review, or a preserved single-book draft with conflict review. Confirm the refreshed preview or choose Save to commit changes. Nothing resumes automatically. Refresh/reader/settings retries ask for explicit confirmation.
- **Dismiss** hides an operation from the action list without deleting its history or recovery data. Find it through Full History with Show dismissed.
- **Discard Pending** requires review of the current recovery revision, then a separate warning that pending work cannot be resumed. Committed results remain saved. Close a recovered editor before discarding its preserved copy; discarding local editor changes alone retains that copy.
- **Delete History** is unavailable until pending work is resolved or separately discarded. Confirmation warns that details/revert capability will be lost. Interrupted cleanup remains visible; choose Delete History again to explicitly retry it. Changed/corrupt files are retained for investigation. Metadata-review flags and separate revert batches are preserved.

## Emergency preservation and closing

After a failed **Save**, use **Retry**. If that save also fails, Book-inator preserves the remaining edits in Application Data / Recovery / Single Book Edits. Fields already saved remain committed. The message explicitly distinguishes an emergency copy from a successful library save.

- During ordinary editing, the editor stays open.
- If you already requested an editor/tab/Hub close and chose Save, successful preservation completes that request after the other close safeguards pass.
- If preservation fails, the editor stays open and offers **Preserve Elsewhere…**. The alternate copy must also be registered successfully. Cancel or Keep Editing abandons the close request.
- New edits invalidate protection of the older revision. Invalid input and cancelled conflict review do not trigger emergency preservation.
- At next startup, use Activity → Review Recovery to inspect the preserved draft. Nothing is applied automatically.

Cooperative desktop shutdown uses the same review when the desktop permits interaction; it is cancelled for outstanding work when interaction is unavailable. Forced termination and power loss before preservation are not protected by draft autosave.

## Troubleshooting

Use [packaged troubleshooting](packaging/TROUBLESHOOTING.md) for missing prerequisites, inaccessible libraries, failed saves and unavailable files. Check [Security and data protection](SECURITY.md) before sharing diagnostics or removing recovery data. Current limitations and outstanding acceptance are tracked in [Roadmap](ROADMAP.md).

## Downloading book metadata

Open a book's metadata editor and select **Download metadata…**. Choose **Open Library** or **Google Books**, enter an ISBN or title/author and select **Search**. Select a result and **Load selected edition**, then check its publication details. ISBN lookup is preferable when you know the exact edition. Searches are sent only when requested. Google Books can reject requests because of quota; use Open Library or enter your Google Books API key in the optional masked field. The key lasts only for that dialog and is not saved with metadata.

Select **Review Keep / Overwrite / Merge…**:

- **Keep** leaves your current editor draft unchanged.
- **Overwrite** replaces fields actually returned by the provider; missing fields and personal ratings/progress remain untouched.
- **Merge** combines author/tag lists, fills empty fields and asks you to choose between conflicting titles, descriptions, series and covers.

Accepting updates only the editor draft. Check it, correct any series number, and select **Save metadata** to use the existing verified Calibre save. Cancelling a search/review does not save anything. Cover failures retain the current cover and report the failure. Network operations run in a worker; closing a download dialog ignores its late results.

Available field mappings:

| Provider information | Library destination |
| --- | --- |
| Title and subtitle | Calibre title, joined with a colon |
| Authors | Calibre authors |
| Genres / subjects | Calibre tags (commas converted to semicolons) |
| Description | Calibre comments, treated as text |
| Series, when supplied by Open Library | Calibre series; number initially 1, requiring your review |
| Cover | Calibre cover, previewed before saving |
| Publisher, publication date, language, page count, ISBN and provider IDs | Optional labelled section in Calibre comments |
| Provider, source URL and download timestamp | Same optional comments section |

Uncheck **Include publisher, date, language, pages, IDs and source/date in the description** to omit that section. These facts are not yet separate searchable Calibre fields, and choosing to retain the existing description also retains its existing source information. No custom Calibre columns are created. Providers may omit any field; series position is not inferred from titles. Awards, related books, author photos, alternate-cover galleries, paid ISBNdb and Goodreads adapters are not implemented.

Adapter references: [Open Library search](https://openlibrary.org/dev/docs/api/search), [Open Library editions and ISBN lookup](https://openlibrary.org/dev/docs/api/books), [Google Books API](https://developers.google.com/books/docs/v1/using).

## Coin-inator metadata downloads

Launch **Coin-inator** from the Hub, add or edit a coin and select **Download metadata…**. Enter your Numista API key in the masked field. It is used only for this dialog, sent in an HTTPS header to Numista, and never stored in Hub preferences or the catalog. Obtain access through [Numista API](https://en.numista.com/api/index.php); availability, quota and charges depend on your provider plan.

Search by country, denomination or name, or enter an exact **N#12345** type ID. Select a result and **Download selected type**. Preview the catalog data and optionally select a specific issue. The default is type-only: it retains your existing year, mint mark and mintage rather than choosing a year from a range.

Choose **Review Keep / Overwrite / Merge…**. Keep retains the draft; Overwrite replaces only returned catalog fields; Merge fills blanks and asks for decisions on differences. Verify that the chosen type, year, mint mark and mintage match your coin. Fields missing from a provider response stay unchanged, so review any existing issue information when changing to a different type. Accepting only changes the draft; **Save** in the editor commits it. Cancel or discard leaves the saved record intact.

Downloads support country/issuer, denomination/currency, type year range, composition, weight (g), diameter/thickness (mm), shape, catalog references, obverse/reverse/edge descriptions, designers, mints, source ID/URL/timestamp, and available issue year/mint/mintage/comments. Numista may omit fields. Source details are editable fields identifying the downloaded catalog record; mixed merge decisions can retain local values.

Purchase details, grade, grading service, certificate, quantity, storage location, status, rating, tags and personal notes are never supplied by the downloader. Catalog obverse/reverse image **URLs** are retained; image bytes are not downloaded. Use **Attach files** for your obverse/reverse photos, slab pictures or certificates. Market valuation, spot prices, grading verification and additional provider adapters are not implemented.

Coin-inator has its own `Collections/coininator/profiles/<profile-id>/catalog.sqlite`, independent of Currency-inator. The Hub provides its launch/focus/close controls and Grid/List setting; imports use the shared Copy/Move/Link preference.

## Movie, Music, Paper and Stamp metadata downloads

Open **Add / Edit details** in Movie-inator, Music-inator or Paper-inator, or add/edit a stamp, and select **Download metadata…**. Search, select the exact work/release/issue, and **Load selected record**. Preview the fields and any primary artwork, then select **Review Keep / Overwrite / Merge…**. Accepting updates only the draft; use the editor's **Save** to commit. Cancelling or discarding does not update catalog records.

| Module | Provider and search | Downloaded information |
| --- | --- | --- |
| Movie-inator | TMDb; title search. Enter a **TMDb API read access token**, not a v3 API key, in the masked field. | Native title/original title, release year, runtime, directors, main cast, genres and plot. Catalog details retain TMDb/IMDb IDs, release date, tagline, languages, countries, collection, writers/producers/composers, keywords, poster/backdrop URLs and source/date. Primary poster download is optional. |
| Music-inator | MusicBrainz; album/artist search (MusicBrainz query syntax is supported). Select the correct country, date and release variant. No API key required. | Native album title, credited artists, original release year when supplied, and genres. Catalog details retain release/group IDs, original/release dates, country, album type, labels, catalog numbers, barcode, disc/track numbers, titles, durations and track artists. Optional front cover comes from Cover Art Archive. |
| Paper-inator | Crossref; DOI, DOI URL or title/author search. No API key required. | Native title, authors, year, venue, DOI, URL, abstract, keywords and ISBN/ISSN. Catalog details retain publication date, volume, issue, pages, publisher, language, author ORCIDs/affiliations, type and source/date. Missing provider information is left blank or retained locally. |
| Stamp-inator | Wikidata; name or Q-ID (for example **Q107701**, Penny Black). No API key required. | Available title, country, year, full issue date when known to day precision, series, catalog codes, denomination/currency unit, depicted subjects, designer, printing method, image and source/date. Records must be classified as a postage stamp or stamp edition; unrelated search results are rejected. |

**Keep** retains the current draft. **Overwrite** replaces only supplied, nonempty fields. **Merge** fills blanks, combines genres/keywords, and requires explicit decisions on other differences, including individual catalog-detail fields. Author/cast lists remain a choice when different, to avoid combining different works by accident. Missing fields do not erase existing information.

Personal notes, ratings, watched/favourite state, tags, reading/handling status, collection links, stamp condition, quantity, purchase details and storage locations are protected. Downloads do not change editions, owned copies, audio files or paper attachments. Music track listings are stored as catalog reference data; they do not replace edition tracks or retag audio files. File technical information continues to come from existing local scanners. Citation metrics, market values, licensed stamp valuations, artist biographies, similar artists, lyrics, regional movie certifications, trailer galleries and additional provider adapters are outside this implementation. Paper bibliographic details are retained structurally; this feature does not add a bibliography exporter.

Movie, Music and Paper editors show a read-only **catalog details** area below the download button. These details are stored separately from personal notes and are reviewed on subsequent downloads. Stamp metadata uses dedicated editor fields. Wikidata coverage varies substantially: many ordinary issues, catalog numbers and philatelic variants are missing. This is not a replacement for a licensed Michel/Scott/Stanley Gibbons catalog.

TMDb credentials last only for the dialog; they are not saved in preferences or catalog records. Requests run off the UI thread with response limits, timeouts and cancellation. Rate/access errors appear in the dialog; retry is explicit. Primary artwork downloads can be disabled. Artwork failures retain the existing image and do not prevent reviewing textual metadata. Downloaded primary images are held in the module catalog's `downloaded-artwork` directory with content-based filenames. Preview downloads can leave reusable image files there even if the draft is discarded; they are not library records. Backdrops and other secondary art are retained as URLs rather than downloaded. Keep this directory with the catalog when moving/backing up it.

Movie, Music and Paper catalogs automatically upgrade from schema 1/2 to schema 3 in a transaction, adding structured catalog details without altering existing records or personal fields (schema-1 personal-rating conversion still applies). Older application versions cannot open schema 3. Hub identity/settings and each module's database ownership remain unchanged.

Provider references: [TMDb](https://developer.themoviedb.org/reference/movie-details), [MusicBrainz API](https://musicbrainz.org/doc/MusicBrainz_API), [Cover Art Archive](https://musicbrainz.org/doc/Cover_Art_Archive/API), [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/), [Wikidata access](https://www.wikidata.org/wiki/Wikidata:Data_access).

## Reports in every module

Choose **Tools → Report generator…** in any module. You can also right-click an item and choose **Generate Report from Selected Item(s)…**. The dialog works in all thirteen modules. In Book-inator, checked bulk items take precedence over the current book. **Settings → Choose report items…** in the Report generator lets you select several records for a report even in modules whose normal view selects one item at a time.

Choose a scope:

- **Selected item(s):** the selected records or the subset chosen in the report dialog.
- **Current collection / filtered results:** every result in the current search, filter or artist view.
- **Entire loaded catalog:** every loaded record, including records outside the current filter. A collection module showing Trash reports its loaded Trash records rather than silently switching back to the active catalog.
- **Paper collection / project:** the selected collection/project's members. This is also available by right-clicking that collection/project. Child notes accompany their parent when Notes is enabled; separately included notes can appear as their own entries.
- **Selected Paper notes:** the notes selected in Paper's Notes view. Right-clicking those notes opens this scope directly.

Check the information to include. Downloaded catalog-detail fields are individually selectable; editions, attachments, transactions and notes are selectable sections. Omitted Notes are also omitted from nested edition/copy details. Attachments are listed, not embedded or copied into the HTML. Full file paths are off by default; enable **Include full attachment/file paths** if needed. This control hides structured file paths, not paths someone has typed inside free-text notes or descriptions.

Reports sort by **Title A–Z** by default. Choose **Current displayed order** to preserve the captured view order. Reports opened from a collection/search context action initially use that order. The dialog captures saved data when opened; close and reopen it after changing the catalog. Unsaved editor drafts are excluded. Book bibliographic details use read-only Calibre access and identity checks. Missing data stays omitted rather than being invented.

Select **Generate report** to open the report viewer. Use **Save as RTF…** for a rich-text document, **Save as HTML…** for a standalone UTF-8 HTML page, **Copy to Clipboard** for the entire report, or **Print…** to print (including a PDF printer where available). These controls are visible in every report viewer, with save/print actions also in the File menu. RTF preserves report text, basic bold/italic/underline formatting, paragraphs and list labels. Clipboard export includes HTML, RTF and plain text so the receiving application can choose its supported format. Ordinary Edit → Copy still copies selected text. The viewer supports text selection, Copy, Select All and Find. Saved HTML can be searched in a browser, attached to an email or posted elsewhere; the application does not send or publish it automatically. Reports contain escaped text and do not fetch remote resources.

### Five report preferences per user and module

Choose one of the five numbered slots, enter a name, select fields/scope/sort/path options and click **Save preference**. Replacing an occupied slot asks for confirmation. Check **Use as default** when saving to make that slot load automatically next time. The default occupies one of the five slots; it is not a sixth preference. **Load preference** restores a saved configuration, and **Delete preference** frees its slot. Selected item IDs are not stored in preferences; the saved scope operates on the next dialog's selection.

Preferences are stored centrally in `Reports.sqlite`, alongside `Hub.db`, keyed by the Hub user and module—not by catalog or device. Profiles belonging to the same Hub user share their report preferences. Other users and modules have separate slots. Legacy JSON/test installations, which have no user table, use their profile identity. No report records or settings are written into the module content databases.

## Module Tools and Settings menus

All module windows use the left-to-right menu order **Close, Actions, Tools, Settings, Help**. Clicking **Close** requests the same save-and-close workflow as the window’s × button, including unsaved-change prompts and active-work checks. Cancelling a prompt keeps the module open.

- **Hub:** Settings → Preferences opens the shared Settings window.
- **Every module:** Tools → Report generator opens report configuration. Its Settings menu contains Load preference, Save preference, Delete preference and Choose report items. The Generate report button still creates the report viewer.
- **Coin, Currency, Document, Game, Picture, Recipe, Stamp and Video:** Actions contains the module-specific Add action, Edit, Attach files, Move to Trash, Restore and Refresh. Tools contains File importer and Catalog exporter.
- **Book:** Tools contains Bulk edit / history and File importer. Refresh is under Actions.
- **Movie / Music / Paper:** Tools contains File importer; Actions contains Refresh. External player/reader selection remains under Settings.
- **Organize:** Refresh is under Actions. Analyze/organize, Undo and Catalog exporter remain under Tools.

Import dialogs are titled File importer (Book additionally displays its phase). Catalog-export save dialogs are titled Catalog exporter.

These eleven modules display the configured database filename above the catalog and in the module window's status bar. Without a configured database, they display **No database selected. Please select a database to continue**. An empty configured database still displays its name.

Open **Settings → Database details…** to view the database name, full path, SQLite format, profile, file size and last-modified time. These details are also available in the Hub's Settings under Modules, including while a module is closed. You can select and copy the text. Viewing details does not create a database.

Normal launches continue to use each module's automatically configured database for the active profile. This display does not change database locations or move existing data.

## Collecting paper money in Currency-inator

Choose **Add banknote** to record an individual note or a group of identical notes. Record country and issuer, denomination and monetary unit (including historical currencies), printed date, series, Pick or other catalog references, serial number, signatures, printer, material, watermark, dimensions and front/back descriptions. Serial numbers retain leading zeros. Track condition/grade, certification, quantity, purchase and estimated collector value, storage location, tags, notes and ratings. Statuses are Owned, Wanted, Duplicate, For trade and Sold.

Use **Tools** for File importer, Catalog exporter and Report generator. Refresh and Attach files are under **Actions**. Imports support Copy, Move and Link. Trash is recoverable. Reports use the same field selection and five saved preferences as other modules.

Banknotes use `Collections/currencyinator/profiles/<profile-id>/banknotes.sqlite`. Any previous financial `catalog.sqlite` and its attachments remain untouched; they are not converted into banknotes. **Settings → Database details…** shows the new database and the preserved former database path when present. Account, transaction, balance, transfer and exchange-rate controls have been removed.

## Organize-inator

Launch **Organize-inator** from the Hub. It runs in its own process and uses a profile-specific `Collections/organizeinator/profiles/<profile-id>/catalog.sqlite` database for batch history and a durable per-file operation journal.

1. Open **Tools → Analyze / organize folders…**. Choose separate, non-overlapping source and destination folders.
2. Select **Analyze / preview**. Recursive analysis leaves files unchanged and shows exact destinations. Unsupported files, ambiguous companions and destination conflicts stay in place; a conflicting companion blocks its related group.
3. Review the list. **View analysis report…** opens the shared viewer with HTML/RTF saving, clipboard copying and printing.
4. Choose Copy, Move (default), or Link, then **Confirm and organize**. Execution checks source hashes again, never overwrites destination files and verifies copies before removing originals.
5. Use **Tools → Undo organization batch…** to select a persisted batch, including after restarting. Undo refuses to overwrite or remove changed files. An interrupted, incomplete copy requires manual review; the journal records its paths. Empty directories are retained.

Settings provides document hierarchy (by type, flat, or matching filename), companion matching (exact names or language suffixes), non-TV video placement (Movies, Home Videos or Uncategorized), and music hierarchy (preserve source folders or album folder only). `Show.S02E03` filenames route to TV Shows/Show/Season 2. Subtitle language variants and matching poster/NFO files follow their video. Shared album cover/folder artwork follows the music folder. Filesystem links are skipped during analysis.

Analyze, execute and undo run in the background. Closing the module during an operation is blocked until it finishes. Other modules and the Hub stay independent. Settings includes database details; Tools provides history reports and export; Actions provides Refresh.

This implements the guide's initial local-file organization milestone. Metadata extraction, duplicate-content detection, OCR, AI classification, scheduling, cloud/network integrations, custom glob rules and cross-module organization requests remain future work. Matching is based on filenames and existing folders, not inferred artist metadata.

## Disposable sample lab

The **Media-inator — Sample Lab** Linux launcher opens a separate profile with sample databases for all thirteen modules. Its current files are under `~/Media-inator Sample Lab/2026-10-08-five-cases`; the earlier lab is retained. Read `START HERE.md` there for import/export, reports, Trash, linked-file relocation and organization/undo scenarios. Each module has its own imports, exports and reports folder. Example reports are provided in HTML, RTF and PDF. `original-imports.zip` contains clean inputs for repeat testing.

To generate a fresh dataset in a new location, run `QT_QPA_PLATFORM=offscreen /usr/bin/python3 scripts/create_sample_lab.py /absolute/path/to/new-lab` from the project. The generator requires PyQt6, Calibre and FFmpeg, creates an independent profile, and refuses to overwrite an existing destination. The installed Sample Lab launcher remains pointed at the dated lab; generating another dataset does not retarget that launcher.

## Metadata editors — 2026-10-08

Book, Coin, Movie, Music, Paper and Stamp expose **Tools → Metadata editor…** for the selected catalog item. Existing editing entry points use the same editor and save/conflict checks. Select an active item first; a database is required. Download metadata retains Keep / Overwrite / Merge review.

Movie, Music and Paper provide **Edit catalog fields…** inside the editor. Named fields include movie certification/IDs/credits/artwork, music release information/barcodes/labels/tracks, and paper publication details/author affiliations/ORCID. Apply changes only the draft; Save commits it to the module database. Cancel leaves the draft unchanged. Existing provider fields are preserved, source provenance is read-only, and personal notes/state are separate. These edits do not rewrite embedded file tags or change playback tracks.

Book uses its existing Calibre-backed title/authors/tags/series/description/cover editor. Additional downloaded publication facts remain in the optional bibliographic description block; this change does not add Calibre custom columns. Coin and Stamp use their existing domain-specific catalog and collector fields. The guides' future analytics, valuation services and advanced integrations are not introduced by this editor update.

**Awaiting user input:** Document-inator, Video-inator and Organize-inator. Their Tools menus display a disabled “Metadata editor… (awaiting your input)” action. Their existing workflows remain available. Organize also needs its editing target defined.

**Currency guide clarification:** the supplied Currency guide describes coins, conflicting with the previously confirmed banknote purpose. Tools → Metadata editor exposes the existing banknote fields; guide-specific adaptations await the user’s answer. Currency-inator has not been converted back to coins.

### Additional metadata guides — 2026-10-08

Game, Picture, Recipe and Currency now also expose Tools → Metadata editor. The new Game/Picture/Recipe fields save into their existing catalog records and use the existing Save/Close/conflict workflow. Existing records remain readable; blank optional fields do not require a migration.

- **Game:** franchise, alternate/sort titles, release date, synopsis, platform/region/version, ESRB/PEGI, artwork references, included DLC, ownership and acquisition fields; existing video and tabletop types remain supported.
- **Picture:** caption/description/event, image properties, camera/lens/exposure fields, capture time and location/GPS fields. Latitude/longitude ranges are validated. Values describe catalog metadata; this editor does not rewrite EXIF/IPTC/XMP in image files or introduce automatic extraction/geocoding.
- **Recipe:** source/publication details, summary, yield, total/active/passive times, difficulty/equipment, image/video references, occasion, last-cooked/count and personal modifications. Existing ingredient text remains one ingredient per line.
- **Currency:** existing banknote identification, serial numbers, signatures, material/security features, condition, acquisition and storage fields remain available while the guide discrepancy is clarified.

The guides also outline larger future capabilities. Structured recipe ingredient quantities/units, separate game edition/copy/DLC records, new online metadata providers, nutrition/pantry services and photo AI/extraction remain follow-up work. Shared five-star ratings are retained rather than changing the project's rating scale in this editor update.

## Expanded Sample Lab and reset — 2026-10-08

The Sample Lab launcher now uses `~/Media-inator Sample Lab/2026-10-08-five-cases`; the previous `2026-10-07` folder is retained. Every module has at least five active samples and five populated import case folders, five export/report folders with example files, and five report preferences. There are five saved workspaces; collection catalogs also contain five Trash records. Movie/Music editions and copies, Paper versions/files/notes, linked-image relocation and Organize undo batches provide further populated examples.

**Reset Sample Lab…** appears only on the registered Sample Lab Hub. After confirmation it closes modules using their normal review workflow, restores databases/files/settings/report preferences from a verified baseline, clears test-created content inside the lab, and relaunches. Cancelled module close cancels the reset; unresponsive modules must be closed before reset. A dated `before-reset` backup is retained beside the lab, so resets consume additional disk space. The sibling `.baseline` folder must be retained and left unchanged. External files and other profiles/installations are outside the reset scope.

`DIALOG TEST CASES.md` inventories 170 dialog classes and dialog-producing methods with five manual scenarios each (850 total). Shared dialogs and nested prompts are represented by their owning workflow; confirmation dialogs use scenarios rather than stored records. Online-provider results/credentials and native printer settings are not fabricated or automatically tested. Guide-dependent metadata commands remain marked awaiting input.

Reproduce fixtures with `QT_QPA_PLATFORM=offscreen /usr/bin/python3 scripts/create_sample_lab.py /absolute/path/to/new-lab --reset-baseline`. Audit counts with `scripts/audit_sample_cases.py`; test imports/reports/undo in scratch data with `scripts/verify_sample_lab.py`. A separate launcher must set `MEDIAINATOR_SAMPLE_LAB` to that registered root and use its profile paths to expose reset.

## Checkbox selection — 2026-10-08

Coin, Currency, Game, Movie, Music, Picture, Recipe and Stamp now support catalog checkboxes in both Grid and List views. The shared count shows all checked items, including those hidden by the current filter. Select all search results adds the visible results; Clear selection clears every check. Checks survive sorting/filtering and refresh while their records remain available, and are cleared when the module closes. Selected-item reports use checked records, falling back to the focused item when none are checked, matching Book-inator. Editing, playback and deletion still act on the focused item; checking records does not introduce batch mutations.

## Book, Movie and Music item actions

The Actions menu provides **Add, Edit, Attach Files, Move to Trash, Restore**, followed by Refresh. Checked items take priority over the focused item, including checked records hidden by a search. With no checks, commands use the current item. Add always creates one new record without requiring a media file; Book requires a title and creates its entry through Calibre.

Edit opens the module’s dedicated editor. For multiple checked items, an item chooser lets you open and save each record individually. Existing validation and unsaved-change prompts apply.

Attach Files attaches the chosen files to every selected item. Choose Copy, Move (the default) or Link and optionally remember your preference. Files can include ebooks, video/audio, images, subtitles, booklets, reviews and other supporting documents. Open attachment uses the system’s default application. These attachments are stored separately from Calibre formats and Movie/Music editions; attaching a media file does not replace or register a native format/edition. Existing import and edition workflows remain available for that purpose. Reports include these attachments.

Copy and Move keep a verified managed copy beside the module database; a file attached to several records shares that copy. Move removes the source only after the attachment records are committed. Link keeps the original file in place. Duplicate attachments are skipped and their source files retained.

Move to Trash hides the chosen records from the normal view without deleting catalog data, metadata or files. Use the **Trash** checkbox to view them, check records, then choose **Actions → Restore**. Restore is enabled only in Trash; Add, Edit and Attach Files are disabled there. Book-inator stores its trash markers separately, preserving the Calibre library and ebook files. Closing during an attachment or book-creation operation waits for that operation to finish; unsaved editor changes retain their normal review prompts.

Restart **Media-inator — Sample Lab** to load the updated application. Updating the launcher preserves existing sample data and the reset baseline.


## Movie/Music soundtrack connections — requested 2026-11-02

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).

## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](USER_GUIDE.md#related-books-movies-and-music), [technical design](technical_design_media_links.md) and [validation](test_data/2026-11-03_media_links/README.md).

## Related books, movies and music

Select an item in Book-, Movie- or Music-inator and choose **Related books/movies/music**. The dialog searches the current profile's configured local catalogs, including modules that are closed. Results are grouped by Books, Movies and Music. A selector at the top lets you link an individual song from the current album, or the entire series of the current book.

Suggested title matches are marked **Suggestion — not saved**. Verify the exact work/year/edition, choose Confirm suggestion, select its relationship type and direction, and confirm Save. **Search local database / Add link** finds differently named works. If there is no match, the app asks whether you want to search locally; it does not search online. Edit link changes its type/direction; Remove link removes it from both sides. Editing/removing an inherited series link affects the whole series.

Choose a result and **Display / Read / Play…**. Display opens or focuses the other module and reveals the selected record. A song displays its exact track within the album; a series offers a book chooser with unavailable members marked. Ebooks offer Read, audiobooks and media offer Play; items with ebook and audio formats offer Read / Play. Choose the file format or copy when several exist. Existing reader/player settings and unsaved-edit protections apply. Audio-only books use their existing record; links never duplicate records between catalogs.

New matches require accessible digital files. An album with at least one playable track qualifies and shows **Incomplete** when files are missing; playback uses the available tracks of the chosen copy. A series qualifies with at least one accessible ebook/audiobook member. Saved connections remain visible as **Unavailable** with Read/Play disabled when files or drives cannot be accessed. Reconnect the drive and choose Refresh to check again. Physical-only books, movies and music are excluded for now; possible future support is on the roadmap.

Keep the Hub open for navigation between separate module windows. Relationships are stored per profile in **MediaLinks.sqlite** under application data. Back it up with settings, source catalogs and media files while the app is closed; ordinary catalog exports/reports do not back up these relationships. Installed packages need a separate update before this source feature appears there.


## Help, tours and isolated practice

The shared **Help** menu includes Getting Started, Feature Tour, Guided Tasks, User guide, Search Help, Troubleshooting, Learning center, Keyboard Shortcuts, Command palette, Occasional tips, Release Notes and Report Problem. Essential help works offline in English. Search Help searches across the installed module guides and assistance articles; Back/Forward lets you revisit topics.

Onboarding appears once for the Hub and once for each module, per profile. Skip or close dismisses automatic prompts without claiming a task was completed; replay it with Getting Started. Feature Tour offers explanatory Next/Back instructions and an interactive mode that highlights real controls and observes your actions. **Show control** reveals menu actions. Guidance never confirms a save, import, move or repair on your behalf. Stop guidance at any time; editors retain normal Save/Discard/Cancel behavior.

Guided Tasks requires a data-mode choice. **Isolated practice** opens a fresh, clearly labeled synthetic profile in a separate application with independent catalogs and preferences. Sample files are listed in the practice task chooser and in its PRACTICE.txt file. Book practice requires the verified Calibre runtime. **My collection** explicitly uses the currently configured catalog, including a synthetic catalog when you are already inside practice. Each task ends with a result you must verify; opening an editor or preview alone does not establish a successful write.

Press **F1** for context help, **Ctrl+Shift+H** for Search Help, **Ctrl+Shift+P** for commands and **Ctrl+F** for the current collection search. Greyed-out commands remain unavailable in the palette; configure the catalog, select the required item and check active operations/runtime prerequisites. Empty-state guidance distinguishes no records, filters with no matches, empty Trash and an unavailable catalog.

Tips are nonmodal, can be turned off under Occasional tips, and appear at most once per seven days for a module/profile. Troubleshooting provides symptom-based checks and explicit links to existing tools; it does not run repairs automatically. Report Problem offers editable Copy/Save reports and an optional GitHub draft. Review the text, then explicitly choose to open the external draft and submit it yourself. No logs, paths, library content or credentials are collected by default.
