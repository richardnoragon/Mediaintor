# Game-inator user guide

Video and tabletop games, platforms and owned editions

## Using Game-inator

Choose the database in Settings. Until one is selected, the module displays “No database selected. Please select a database to continue”. Settings shows its path and details. Use Actions → Add to create a game, Edit to update it, and Attach Files to keep supporting material. Move to Trash retains the record and files; use the Trash view and Restore to recover it.

Record fields include: Game type, Platform / system, Developer / designer, Publisher, Release year, Genre, Edition, Sort title, Alternate titles, Series / franchise, Release date, Description / synopsis, Subgenres, Region, Version, Digital / physical, Store source, ESRB rating, PEGI rating, Themes, Multiplayer / co-op support, Included DLC / expansions, Cover image URL, Screenshot references (one per line), Ownership status, Acquisition date, Purchase price, Purchase currency, Condition, Barcode, Players, Playing time (minutes), Store / reference URL, Shelf / digital library.

Available statuses: Backlog, Playing, Completed, On hold, Wishlist, Abandoned. Tools provides File importer, Catalog exporter and Report generator. Import supports .pdf, .txt, .md, .rtf, .doc, .docx, .odt, .xls, .xlsx, .ods, .ppt, .pptx, .odp, .jpg, .jpeg, .png, .webp, .gif, .bmp, .tif, .tiff, .zip, .iso. Choose Copy, Move (default) or Link according to whether originals should be retained, relocated or referenced.

Tools → Metadata editor opens the dedicated fields for this collection. Save to commit changes; cancel to discard the draft.

## Reports

Open Tools → Report generator. Choose the information to include and the record scope. Preview the report, then Save as RTF, Save as HTML, Copy to Clipboard or Print. Save up to five report preferences for this module per user, and choose your default. Review the selected scope before exporting personal notes or attachment paths.

## Closing and troubleshooting

Close is the leftmost menu command and follows the same save/review path as the window’s × button. Review unsaved changes; wait for active operations to finish. If a file cannot be opened, check its existence and the application associated with that file type. Back up this module’s database together with its managed files before moving the collection.

## Application coordination

[Hub user guide](../mediaintor%20hub/USER_GUIDE.md)

## Saved export and report configurations

Tools → Catalog exporter opens **Catalog export settings** first. Select information fields and a scope: selected/checked items, filtered results, or the entire loaded catalog. Additional research collection/note scopes are available where applicable. Choose sorting and whether full file paths should be included. Click Export catalog only when ready; then choose the JSON destination.

Choose one of five slots, enter a name, and use Settings → Save preference. Load or delete a saved preference from the same menu. Use as default loads those choices when you next open settings. Configurations are per user and module. Report generator likewise opens Report settings first and provides five independent report slots with fields and scope, followed by preview and HTML/RTF saving, clipboard copying or printing.

Saved scopes are rules, not fixed record lists: filtered and selected scopes use the current results/selection on each opening. Settings → Choose export items (or Choose report items) allows an explicit selection for the current export or report. Only saved catalog data is exported; unsaved editor drafts are excluded.

JSON exports use schema 2 and contain the selected fields; attachments are references, not copied file contents. They are not complete backups or guaranteed re-import packages. Keep database/file backups separately. Full paths are omitted unless requested.

## Thumbnails

Thumbnails use the primary metadata image first (front/obverse, game cover, stamp image, recipe photo or video thumbnail, as applicable), then an attached image. In Actions → Edit, Choose thumbnail creates a custom image copy that takes priority; Use automatic restores metadata/attachment selection. Save commits the choice; discarding edits retains the previous choice. Currency includes front/back image URL fields, and Video includes a thumbnail image URL field. Image downloads and decoding run in the background. Unavailable artwork shows an initial placeholder. Automatic thumbnails are cached locally; no source documents or attached images are changed. Remote artwork requires connectivity on first use. A user-chosen thumbnail copy is kept beside the module database, so include thumbnail-overrides when backing it up.

## Online metadata after adding files

After a successful import or attachment, the metadata review window lists the affected items once each. Failed or skipped files do not initiate lookup. Choose **Consent / websites…** to save Ask, Allow or Do not look up metadata online, together with the provider. These choices are per user/profile and module.

With Allow saved, lookup begins for the first item. Select the matching result, review **Keep current / Overwrite downloaded fields / Merge**, then Save in the item editor. Closing that editor continues with the next item. Closing the review window keeps unreviewed items unchanged. Provider errors and no matches leave local metadata intact; failed lookup never rolls back a successful file import.

**Settings → Online metadata…** changes consent and websites later. The Hub exposes the same settings under its Modules settings. The dialog identifies the service and explains that titles/identifiers (which may originate from filenames), or a source-page URL, are sent; local files and private collection notes are not uploaded. Artwork destinations are also disclosed. New artwork downloads require Allow; existing cached thumbnails remain available offline.

Provider for this module: An approved publisher/source-page URL containing Schema.org Game or VideoGame JSON-LD. This is a source-page reader, not an IGDB/Steam search connector.

Additional HTTPS websites are saved as **manual lookup links**, opened only on request. Adding an address does not create an API connector or start crawling it. Source-page lookup requires a supplied URL and readable structured metadata; it cannot discover the authoritative source of an arbitrary local file. Each new source-page website requires approval, saved for this module. Use Forget source-website approvals to revoke those saved approvals. Redirected source pages require entering and approving the final address.

Provider credentials are retained only in the module process's session memory, never in the preference database. Saved consent does not automatically approve metadata changes: every result still requires Keep/Overwrite/Merge review and editor Save. No matching record is chosen automatically. If Book's library is still loading, finish loading or refresh and retry the queued item.

Structured format reference: [Schema.org VideoGame](https://schema.org/VideoGame). JavaScript-only pages, authenticated pages, unstructured pages and unsupported fields are not scraped.

### Test metadata connections

In Settings → Online metadata, enter an API credential when required and choose **Test provider URL / credentials**. Credentials are masked and retained only for this application session. The test uses a fixed public search and reports whether the API accepted the request; it does not test artwork or every API operation. For an added website, put the cursor on its HTTPS address and choose **Test website on current line**. No API credentials are sent to added websites. Source-page modules also report the number of compatible metadata records found.

Each test is a one-time online request, including when automatic lookup is disabled. It does not save consent or change catalog records. Save settings separately. Network failures, denied access and quota limits can prevent testing; a reachable manual website does not imply an automatic connector is available.


## Help, tours and isolated practice

The shared **Help** menu includes Getting Started, Feature Tour, Guided Tasks, User guide, Search Help, Troubleshooting, Learning center, Keyboard Shortcuts, Command palette, Occasional tips, Release Notes and Report Problem. Essential help works offline in English. Search Help searches across the installed module guides and assistance articles; Back/Forward lets you revisit topics.

Onboarding appears once for the Hub and once for each module, per profile. Skip or close dismisses automatic prompts without claiming a task was completed; replay it with Getting Started. Feature Tour offers explanatory Next/Back instructions and an interactive mode that highlights real controls and observes your actions. **Show control** reveals menu actions. Guidance never confirms a save, import, move or repair on your behalf. Stop guidance at any time; editors retain normal Save/Discard/Cancel behavior.

Guided Tasks requires a data-mode choice. **Isolated practice** opens a fresh, clearly labeled synthetic profile in a separate application with independent catalogs and preferences. Sample files are listed in the practice task chooser and in its PRACTICE.txt file. Book practice requires the verified Calibre runtime. **My collection** explicitly uses the currently configured catalog, including a synthetic catalog when you are already inside practice. Each task ends with a result you must verify; opening an editor or preview alone does not establish a successful write.

Press **F1** for context help, **Ctrl+Shift+H** for Search Help, **Ctrl+Shift+P** for commands and **Ctrl+F** for the current collection search. Greyed-out commands remain unavailable in the palette; configure the catalog, select the required item and check active operations/runtime prerequisites. Empty-state guidance distinguishes no records, filters with no matches, empty Trash and an unavailable catalog.

Tips are nonmodal, can be turned off under Occasional tips, and appear at most once per seven days for a module/profile. Troubleshooting provides symptom-based checks and explicit links to existing tools; it does not run repairs automatically. Report Problem offers editable Copy/Save reports and an optional GitHub draft. Review the text, then explicitly choose to open the external draft and submit it yourself. No logs, paths, library content or credentials are collected by default.
