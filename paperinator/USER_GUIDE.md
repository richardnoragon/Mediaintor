# Paper-inator user guide

Organize research papers as Knowledge Items, with versions, documents, notes, connections and projects. Choose the paper library and preferred reader in Settings.

## Using Paper-inator

Import PDFs or a folder through Tools. Edit bibliographic details such as title, authors, year, venue, DOI, URL, abstract and keywords. Download metadata searches Crossref by DOI or title/author; review Keep, Overwrite or Merge before saving. Manage versions and supporting documents without confusing them with separate works. Use logical Trash and Restore to retain research data and files. Refresh is in Actions.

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

The Library thumbnail uses the first page of the preferred PDF version (falling back to another available document PDF). Rendering runs in the background using Poppler. In the metadata editor, Choose thumbnail selects a saved custom image; Use automatic restores first-page rendering. Save commits the choice; discarding edits keeps the previous choice. Missing, encrypted or unreadable PDFs show an initial placeholder. Image downloads and decoding run in the background. Unavailable artwork shows an initial placeholder. Automatic thumbnails are cached locally; no source documents or attached images are changed. Remote artwork requires connectivity on first use. A user-chosen thumbnail copy is kept beside the module database, so include thumbnail-overrides when backing it up.

## Online metadata after adding files

After a successful import or attachment, the metadata review window lists the affected items once each. Failed or skipped files do not initiate lookup. Choose **Consent / websites…** to save Ask, Allow or Do not look up metadata online, together with the provider. These choices are per user/profile and module.

With Allow saved, lookup begins for the first item. Select the matching result, review **Keep current / Overwrite downloaded fields / Merge**, then Save in the item editor. Closing that editor continues with the next item. Closing the review window keeps unreviewed items unchanged. Provider errors and no matches leave local metadata intact; failed lookup never rolls back a successful file import.

**Settings → Online metadata…** changes consent and websites later. The Hub exposes the same settings under its Modules settings. The dialog identifies the service and explains that titles/identifiers (which may originate from filenames), or a source-page URL, are sent; local files and private collection notes are not uploaded. Artwork destinations are also disclosed. New artwork downloads require Allow; existing cached thumbnails remain available offline.

Provider for this module: Crossref, using a DOI when available or a bibliographic title search.

Additional HTTPS websites are saved as **manual lookup links**, opened only on request. Adding an address does not create an API connector or start crawling it. Source-page lookup requires a supplied URL and readable structured metadata; it cannot discover the authoritative source of an arbitrary local file. Each new source-page website requires approval, saved for this module. Use Forget source-website approvals to revoke those saved approvals. Redirected source pages require entering and approving the final address.

Provider credentials are retained only in the module process's session memory, never in the preference database. Saved consent does not automatically approve metadata changes: every result still requires Keep/Overwrite/Merge review and editor Save. No matching record is chosen automatically. If Book's library is still loading, finish loading or refresh and retry the queued item.

### Test metadata connections

In Settings → Online metadata, enter an API credential when required and choose **Test provider URL / credentials**. Credentials are masked and retained only for this application session. The test uses a fixed public search and reports whether the API accepted the request; it does not test artwork or every API operation. For an added website, put the cursor on its HTTPS address and choose **Test website on current line**. No API credentials are sent to added websites. Source-page modules also report the number of compatible metadata records found.

Each test is a one-time online request, including when automatic lookup is disabled. It does not save consent or change catalog records. Save settings separately. Network failures, denied access and quota limits can prevent testing; a reachable manual website does not imply an automatic connector is available.

## Bibliographies and LibreOffice Writer

Open **Tools → Bibliographies and LibreOffice…**. Check sources in the Library’s title column, or choose a project in the bibliography window. Preview the selected style and review missing metadata before exporting HTML or using Writer. Formatting uses citeproc-js by Frank Bennett and the Citation Style Language project’s styles: APA 7, Cite Them Right Harvard, Chicago 18 author–date, Chicago 18 notes and bibliography, and IEEE. Node.js must be installed for formatting; all styles and English locales are bundled for offline use.

**Import reference file…** accepts UTF-8 BibTeX, RIS, and CSL JSON. Review the records and check which to import. Possible duplicates (DOI or title) start unchecked; imports create new items rather than merging existing metadata. Invalid files are rejected before importing. If a later database operation fails, the window reports how many records were imported. Imported contributor names, dates, publication details and source types are retained for citation formatting; missing metadata is flagged for review. BibTeX import requires `bibtexparser>=1.4,<2` in the application’s Python environment, declared in `pyproject.toml`.

**Link Bookinator books…** selects books from a local Bookinator/Calibre library. The links refer to stable book UUIDs; Bookinator retains ownership. Writer Refresh reads their current metadata from a consistent read-only database snapshot. Keep the source library at its linked location, and edit book metadata in Bookinator. Links can join Paperinator projects just like other items.

### Connect Writer

1. In Paperinator’s bibliography window, choose **Save Writer connection…**. This saves the profile/library identity and the currently checked papers. Save it again and reconnect if you change the checked selection.
2. Choose **Build LibreOffice extension…**, then install the resulting `.oxt` through LibreOffice **Tools → Extensions**. Restart LibreOffice. The extension uses LibreOffice’s Python UNO bridge; a separate Python macro provider is unnecessary. It is built for the current application installation: rebuild and reinstall it after moving the checkout or changing the Python environment.
3. Open a Writer document and save it as **OpenDocument Text (.odt)**. Choose **Paperinator → Connect library…** and select the connection JSON file.
4. Choose **Insert or edit citation…**. Select one or more sources (Ctrl-click) and optionally enter page numbers. The page value applies to every source in that citation. Place the cursor inside an existing managed citation to edit it. For Chicago notes, Paperinator creates footnotes; other styles use inline citations.
5. Choose **Insert or update bibliography…** and select cited sources only, the checked papers saved with the connection, or a project. The bibliography always includes cited sources. Project membership is read again on Refresh.
6. Use **Citation style…** to change the whole document’s style, or **Refresh citations and bibliography** after editing library metadata or document citations. Refresh updates numbering, author/date disambiguation, subsequent notes and bibliography ordering. Bibliography italics, hanging indents and spacing follow the selected CSL style. Changes are grouped into a Writer Undo action, including the document’s embedded reference data.

References and citation links are embedded in the ODT, so they survive saving and reopening. A missing or different library identity stops Refresh without changing the document. **Disconnect library (use embedded references)** permits offline formatting using embedded records; reconnect to obtain current metadata. A source removed from the connected library retains its embedded reference with a warning. A missing linked Bookinator library must be restored or disconnected before refreshing.

Managed citations and the bibliography use Writer bookmarks. Edit citations through the Paperinator menu: manual text edits inside those ranges will be replaced on Refresh. Deleting an entire inline citation removes it from the next bibliography refresh. Copying citation text alone to another document does not create a linked citation there; insert it through Paperinator in the destination. Keep working documents in ODT; export a separate copy when another format is required. This release targets Linux and a local LibreOffice installation with Python UNO support.


## Help, tours and isolated practice

The shared **Help** menu includes Getting Started, Feature Tour, Guided Tasks, User guide, Search Help, Troubleshooting, Learning center, Keyboard Shortcuts, Command palette, Occasional tips, Release Notes and Report Problem. Essential help works offline in English. Search Help searches across the installed module guides and assistance articles; Back/Forward lets you revisit topics.

Onboarding appears once for the Hub and once for each module, per profile. Skip or close dismisses automatic prompts without claiming a task was completed; replay it with Getting Started. Feature Tour offers explanatory Next/Back instructions and an interactive mode that highlights real controls and observes your actions. **Show control** reveals menu actions. Guidance never confirms a save, import, move or repair on your behalf. Stop guidance at any time; editors retain normal Save/Discard/Cancel behavior.

Guided Tasks requires a data-mode choice. **Isolated practice** opens a fresh, clearly labeled synthetic profile in a separate application with independent catalogs and preferences. Sample files are listed in the practice task chooser and in its PRACTICE.txt file. Book practice requires the verified Calibre runtime. **My collection** explicitly uses the currently configured catalog, including a synthetic catalog when you are already inside practice. Each task ends with a result you must verify; opening an editor or preview alone does not establish a successful write.

Press **F1** for context help, **Ctrl+Shift+H** for Search Help, **Ctrl+Shift+P** for commands and **Ctrl+F** for the current collection search. Greyed-out commands remain unavailable in the palette; configure the catalog, select the required item and check active operations/runtime prerequisites. Empty-state guidance distinguishes no records, filters with no matches, empty Trash and an unavailable catalog.

Tips are nonmodal, can be turned off under Occasional tips, and appear at most once per seven days for a module/profile. Troubleshooting provides symptom-based checks and explicit links to existing tools; it does not run repairs automatically. Report Problem offers editable Copy/Save reports and an optional GitHub draft. Review the text, then explicitly choose to open the external draft and submit it yourself. No logs, paths, library content or credentials are collected by default.
