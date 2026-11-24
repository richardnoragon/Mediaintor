# Document-inator user guide

Document-inator is a PDF and Office document-processing toolbox. Its main window is a file workspace with a processing queue, output files and persistent job history. It does not create a new document catalog. Native document, spreadsheet and presentation editing is provided through LibreOffice working copies.

## Prepare the workspace

1. Choose **Actions → Add input files** or **Add files**. Inputs are references: adding them never moves or copies the originals. Remove selected inputs or clear the list when starting a different task.
2. Drag the inputs into the required order for merging. Processing uses every listed input, not just the highlighted rows.
3. Choose an operation and an output folder. Review the page range, rotation or insertion settings where applicable.
4. Choose **Process files**, review the confirmation and start. A merge is one job using all inputs; other operations create one job per input.

Each job writes into a new `document-job-<id>` subfolder. Originals and existing outputs are never overwritten. The workspace list, operation, output destination and metadata choices are saved on normal close and restored on reopening.

## PDF page tools

- **Merge PDFs:** combine all listed PDFs in their displayed order.
- **Split PDF:** create a separate PDF for each selected page.
- **Rotate pages:** rotate selected pages clockwise by 90, 180 or 270 degrees.
- **Reorder pages:** enter every page exactly once, for example `3,1,2`.
- **Insert pages:** choose another PDF and a position. `0` inserts before the first page; `2` inserts after page 2. The entire inserted PDF is used for every input job.
- **Delete pages:** specify the pages to remove. Removing every page is refused.
- **Extract pages:** create a PDF containing only the requested pages, in the specified order.

Page numbers start at 1. Use comma-separated numbers and ranges such as `1,3-5,2`. A blank range means all pages except for Delete, which requires an explicit range. Invalid or out-of-range input fails that job without changing the source. Encrypted PDFs require an unlocked input copy.

## Conversion

**Office to PDF** supports DOC/DOCX/ODT/RTF, XLS/XLSX/ODS and PPT/PPTX/ODP through the installed LibreOffice. Fonts and source formatting can affect results; inspect the output.

The reverse operations deliberately identify their limits:

- **PDF to DOCX (text only):** reconstructs editable extracted text without the original layout or images.
- **PDF to XLSX (text rows):** reconstructs text rows and spacing-separated cells. It does not recover formulas, data types or the original workbook.
- **PDF to PPTX (text slides):** creates text slides from PDF pages. It does not recover original presentation objects, themes, images or animations.

These are useful reconstructions, not full-fidelity round trips. For image-only PDFs, run OCR first, then use its searchable PDF as the conversion input. Higher-fidelity reverse conversion remains future work; OCR does not reconstruct original Office formatting.

## Extraction and metadata

**Extract text** saves layout-oriented text. **Extract images** saves embedded images; it does not render each whole page as a picture. **Extract tables (text layout)** produces CSV from rows with spacing-separated columns. This is a heuristic for practical text-based tables: review every result, especially multi-column pages. Scanned and complex tables are not reliably supported.

Use **Tools → PDF metadata settings** to enter Title, Author, Subject and Keywords. This selects **Edit PDF metadata** as the operation. Processing creates modified copies; originals retain their metadata. Metadata editing for native Office documents is deferred.

## Queue, history and failures

The history table shows queued/running/successful/failed jobs, output paths and error details. Work runs in a separate worker process in the background. A failed job does not stop later jobs. On completion the status shows the batch success/failure counts.

Select a successful job and choose **Open selected output**. If it has several outputs, choose a file. Output files open in the desktop-associated application.

**Actions → Retry failed jobs** retries selected failed/interrupted jobs; with no history selection it retries all failures. Retry uses the saved original inputs and operation settings and creates new job IDs/output folders. To change settings instead, start a new job from the workspace. Fix missing inputs or unavailable tools before retrying.

**Tools → View / save error log** shows failed/interrupted job details, with HTML/RTF saving, clipboard copying and printing. Queued/running jobs left after an abnormal shutdown become Interrupted on the next opening. Inspect any existing output folder before retrying; an interruption can occur after output creation but before the final database update.

Normal Close or × waits for processing to finish and saves the workspace. External processing has time limits; a timed-out job is recorded as failed. A forced application termination is not a substitute for normal closure.

## Job reports, exports and settings

Tools provides **Job history report** and **Export job history**. Each opens settings first and has five independent named configurations per user, with information fields, scope, sorting and path inclusion. A saved scope uses current job selections/history, rather than remembering a fixed list of IDs. Reports support HTML/RTF, clipboard and printing; exports are selected-field JSON. These export history, not the input/output file contents.

Settings shows the `DocumentJobs.sqlite` location. Each profile has its own document-job database. A previous `catalog.sqlite` is preserved beside it and is not automatically migrated, deleted or displayed as a document catalog. Back up job history and files separately.

Required tools: Python `pypdf` 6.20–6.x, LibreOffice for Office conversion/editing, Poppler `pdftotext` / `pdfimages` / `pdftoppm`, and Tesseract with English/German language data for OCR. Missing tools produce a failed job with a message; install the missing dependency and retry. AI processing, embedded Office editors, high-fidelity PDF-to-Office reconstruction and catalog/library features remain deferred.

## OCR for scans and images

Choose **OCR to searchable PDF and text**. Add PDF, PNG, JPEG, TIFF or BMP inputs, choose **English**, **German**, or **English and German**, then Process files. The combined language setting is the default for new workspaces. OCR produces a new searchable PDF plus a UTF-8 text file for each input. Recognition is local; this operation does not upload files.

PDF pages are rendered at 200 dpi before recognition. The searchable PDF preserves their rendered appearance with an OCR text layer; it does not retain the original PDF's interactive forms or vector structure. Originals remain unchanged. Check spelling, numbers, punctuation and page orientation, particularly for poor scans or handwriting. Jobs with no recognized text fail with a clear message. Large documents may hit the existing 240-second job limit; split them and OCR smaller batches.

English and German models are installed for this machine in `~/.local/share/mediainator-ocr/tessdata`. A different machine requires its own language data. Missing models are reported as failed jobs and can be retried after installation. OCR and text-only Office conversion are separate steps: use the searchable OCR PDF as the input to PDF-to-Office conversion.

## Native Office editing with working copies

Add existing Word-processing, spreadsheet or presentation files and choose an output folder. Select **Actions → Edit Office working copies** or the **Edit Office working copy** operation, then confirm. Document-inator verifies a new editable copy in each job output folder and opens it in LibreOffice Writer, Calc or Impress as appropriate. The original is not opened for editing.

Edit and **Save in LibreOffice**. Use **Edit output in LibreOffice** to reopen the selected job's Office output later, including DOCX/XLSX/PPTX produced by conversion. Plain PDFs must be converted first. Working copies are always separate files; Save As can naturally save elsewhere if you explicitly choose another path in LibreOffice.

Job Success means the working copy was prepared successfully. It does not mean Office edits were saved or that the editor has closed. LibreOffice windows are independent: closing Document-inator does not close them, and their unsaved-change prompts belong to LibreOffice. If LibreOffice cannot start, the prepared file is retained for reopening. Working-copy preparation participates in the same batch failure/retry history as other document operations.

## Application coordination

[Hub user guide](../mediaintor%20hub/USER_GUIDE.md)

## Five-case Sample Lab

The expanded lab contains document-interactions with a Case 1–5 folder for each operation, input files and case.json describing the settings. DOCUMENT INTERACTIONS.md indexes the 120 prepared job examples. The initial workspace contains five scanned PDFs ready for OCR. Prepared history includes five real failures with now-repaired inputs so Retry can be tested. Open prepared Office outputs to test editing; generation did not open external editor windows. Reset restores these fixtures.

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
