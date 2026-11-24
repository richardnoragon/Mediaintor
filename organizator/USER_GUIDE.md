# Organize-inator user guide

Intake, classification, tagging, collections and file management for unmanaged files and staging areas.

## Using Organize-inator

1. Open **Tools → Analyze / organize folders…**. Choose separate, non-overlapping source and destination folders.
2. Select **Analyze / preview**. Recursive analysis leaves files unchanged and shows exact destinations. Unsupported files, ambiguous companions and destination conflicts stay in place; a conflicting companion blocks its related group.
3. Review the list. **View analysis report…** opens the shared viewer with HTML/RTF saving, clipboard copying and printing.
4. Choose Copy, Move (default), or Link, then **Confirm and organize**. Execution checks source hashes again, never overwrites destination files and verifies copies before removing originals.
5. Use **Tools → Undo organization batch…** to select a persisted batch, including after restarting. Undo refuses to overwrite or remove changed files. An interrupted, incomplete copy requires manual review; the journal records its paths. Empty directories are retained.

Settings provides document hierarchy (by type, flat, or matching filename), companion matching (exact names or language suffixes), non-TV video placement (Movies, Home Videos or Uncategorized), and music hierarchy (preserve source folders or album folder only). `Show.S02E03` filenames route to TV Shows/Show/Season 2. Subtitle language variants and matching poster/NFO files follow their video. Shared album cover/folder artwork follows the music folder. Filesystem links are skipped during analysis.

Analyze, execute and undo run in the background. Closing the module during an operation is blocked until it finishes.  Settings includes database details; Tools provides history reports and export; Actions provides Refresh.

## File references, collections and search

Open **Tools → File references / collections…**, then **Scan staging folder…**. Scanning stores paths, sizes, SHA-256 hashes and extension-based classifications in this module’s database; it does not import or move files. Rescanning updates file facts while retaining tags, notes and memberships. Missing references remain until explicitly forgotten.

Create Collections, Projects or Topics with **New group…**. Select multiple rows to assign/remove memberships, edit tags and notes, or forget references. Editing tags/notes replaces those values on every selected reference. Forget removes only index entries. Search matches names, paths, classifications, tags, notes and group names; the group filter narrows results.

**Tools → Find exact duplicates…** rechecks existing indexed files using size and SHA-256. Review the report; nothing is automatically deleted. Results describe files at scan time.

## Rules and manual review

**Tools → Organization rules…** adds, edits, disables or deletes rules. Each rule has a filename/relative-path glob (for example `*.pdf` or `Invoices/*.pdf`), a relative destination folder, numeric priority and minimum modification age in days. Rules run only during requested analysis. Highest priority wins; conflicting equal-priority destinations block the related group.

In the preview, **Override selected destination…** chooses a relative destination for the selected file and its companions. Overrides take precedence and still undergo conflict checks. Separate documents are independent; video companions and album artwork remain grouped. Changing rules invalidates the preview. Review again before confirming Copy, Move or Link.

Moves update indexed reference paths, and Undo restores them. Copy/Link leave references pointing to the originals. Reports and catalog exports describe organization batch history; they do not export the reference index.

## Responsibility boundaries

Use Downloads, Inbox, Imports, Scans and other unmanaged staging folders. Known configured library/application roots and recognizable on-disk catalog folders are refused during scanning, preview, execution and undo. Unregistered managed files stored elsewhere cannot always be recognized: keep them out of staging selections.

Organize-inator may prepare files for import; after import the specialized collection module owns them. OCR, conversion, extraction, PDF manipulation and Office editing belong to Document-inator. Organize-inator does not process document contents or reorganize managed libraries. AI classification/tagging, semantic search, cross-library metadata lookup, scheduling and cloud integration remain deferred. Filename/folder grouping does not infer album or artist metadata.


Tools → Metadata editor is disabled while the module-specific metadata guide is awaiting user input. Existing editing workflows remain available.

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

This module does not display file thumbnails at this time.

## Online metadata

This module is excluded from online metadata lookup after adding files. Its existing processing/organization responsibilities remain unchanged.


## Help, tours and isolated practice

The shared **Help** menu includes Getting Started, Feature Tour, Guided Tasks, User guide, Search Help, Troubleshooting, Learning center, Keyboard Shortcuts, Command palette, Occasional tips, Release Notes and Report Problem. Essential help works offline in English. Search Help searches across the installed module guides and assistance articles; Back/Forward lets you revisit topics.

Onboarding appears once for the Hub and once for each module, per profile. Skip or close dismisses automatic prompts without claiming a task was completed; replay it with Getting Started. Feature Tour offers explanatory Next/Back instructions and an interactive mode that highlights real controls and observes your actions. **Show control** reveals menu actions. Guidance never confirms a save, import, move or repair on your behalf. Stop guidance at any time; editors retain normal Save/Discard/Cancel behavior.

Guided Tasks requires a data-mode choice. **Isolated practice** opens a fresh, clearly labeled synthetic profile in a separate application with independent catalogs and preferences. Sample files are listed in the practice task chooser and in its PRACTICE.txt file. Book practice requires the verified Calibre runtime. **My collection** explicitly uses the currently configured catalog, including a synthetic catalog when you are already inside practice. Each task ends with a result you must verify; opening an editor or preview alone does not establish a successful write.

Press **F1** for context help, **Ctrl+Shift+H** for Search Help, **Ctrl+Shift+P** for commands and **Ctrl+F** for the current collection search. Greyed-out commands remain unavailable in the palette; configure the catalog, select the required item and check active operations/runtime prerequisites. Empty-state guidance distinguishes no records, filters with no matches, empty Trash and an unavailable catalog.

Tips are nonmodal, can be turned off under Occasional tips, and appear at most once per seven days for a module/profile. Troubleshooting provides symptom-based checks and explicit links to existing tools; it does not run repairs automatically. Report Problem offers editable Copy/Save reports and an optional GitHub draft. Review the text, then explicitly choose to open the external draft and submit it yourself. No logs, paths, library content or credentials are collected by default.
