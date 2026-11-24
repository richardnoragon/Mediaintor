# Media-inator Hub user guide

The Hub launches and coordinates separate module windows. Click a module button to start it; click a running module to focus its existing window. Each module has one process, so an unresponsive module does not block the Hub.

## Launch, close and recovery

Buttons are arranged alphabetically and show module state. Right-click a button for Close or Restart. Normal closure reviews unsaved work. Force close and Force restart require confirmation and can lose unsaved work. Closing the Hub requests normal closure of its module windows; resolve pending reviews to complete shutdown.

## Settings and workspaces

Settings → Preferences provides shared appearance and module configuration. The Hub stores user/profile identities, preferences and database connections centrally. Module content databases remain separate. Workspaces remembers open windows and their layout; named workspaces can be saved and restored. A cancelled or failed restore can leave completed window changes in place; review the result before retrying.

## Sample Lab

Reset Sample Lab is available only for a registered disposable lab. Confirmation restores its databases, files, settings and report preferences, clears test outputs and retains a dated backup. Running lab modules must close normally first; cancelling a close cancels the reset. The Hub then relaunches. This is not a reset command for ordinary collections.

## Help navigation

Guide links open within this help window. A link to a guide already accessed during this window’s session is blocked with a notice and a Contact developer option. Closing and reopening help starts a new navigation session. The contact option prepares a local report; nothing is sent automatically.

## Module guides

- [Book-inator](../bookinator/USER_GUIDE.md)
- [Movie-inator](../movieinator/USER_GUIDE.md)
- [Music-inator](../musicinator/USER_GUIDE.md)
- [Paper-inator](../paperinator/USER_GUIDE.md)
- [Coin-inator](../coininator/USER_GUIDE.md)
- [Currency-inator](../currencyinator/USER_GUIDE.md)
- [Game-inator](../gameinator/USER_GUIDE.md)
- [Document-inator](../dokumentinator/USER_GUIDE.md)
- [Picture-inator](../pictureinator/USER_GUIDE.md)
- [Recipe-inator](../recipeinator/USER_GUIDE.md)
- [Stamp-inator](../stampinator/USER_GUIDE.md)
- [Video-inator](../videoinator/USER_GUIDE.md)
- [Organize-inator](../organizator/USER_GUIDE.md)

## Online metadata settings

In Settings → Modules, select a module and choose **Online metadata consent / websites…**. The Hub provides access to its saved per-profile consent, provider and website choices even while that module is closed. Document and Organize are excluded. Consult the linked module guide for supported providers and the metadata review workflow.


## Movie/Music soundtrack connections — requested 2026-11-02

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](../USER_GUIDE.md#related-books-movies-and-music), [technical design](../technical_design_media_links.md) and [validation](../test_data/2026-11-03_media_links/README.md).

## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](../USER_GUIDE.md#related-books-movies-and-music), [technical design](../technical_design_media_links.md) and [validation](../test_data/2026-11-03_media_links/README.md).


## Help, tours and isolated practice

The shared **Help** menu includes Getting Started, Feature Tour, Guided Tasks, User guide, Search Help, Troubleshooting, Learning center, Keyboard Shortcuts, Command palette, Occasional tips, Release Notes and Report Problem. Essential help works offline in English. Search Help searches across the installed module guides and assistance articles; Back/Forward lets you revisit topics.

Onboarding appears once for the Hub and once for each module, per profile. Skip or close dismisses automatic prompts without claiming a task was completed; replay it with Getting Started. Feature Tour offers explanatory Next/Back instructions and an interactive mode that highlights real controls and observes your actions. **Show control** reveals menu actions. Guidance never confirms a save, import, move or repair on your behalf. Stop guidance at any time; editors retain normal Save/Discard/Cancel behavior.

Guided Tasks requires a data-mode choice. **Isolated practice** opens a fresh, clearly labeled synthetic profile in a separate application with independent catalogs and preferences. Sample files are listed in the practice task chooser and in its PRACTICE.txt file. Book practice requires the verified Calibre runtime. **My collection** explicitly uses the currently configured catalog, including a synthetic catalog when you are already inside practice. Each task ends with a result you must verify; opening an editor or preview alone does not establish a successful write.

Press **F1** for context help, **Ctrl+Shift+H** for Search Help, **Ctrl+Shift+P** for commands and **Ctrl+F** for the current collection search. Greyed-out commands remain unavailable in the palette; configure the catalog, select the required item and check active operations/runtime prerequisites. Empty-state guidance distinguishes no records, filters with no matches, empty Trash and an unavailable catalog.

Tips are nonmodal, can be turned off under Occasional tips, and appear at most once per seven days for a module/profile. Troubleshooting provides symptom-based checks and explicit links to existing tools; it does not run repairs automatically. Report Problem offers editable Copy/Save reports and an optional GitHub draft. Review the text, then explicitly choose to open the external draft and submit it yourself. No logs, paths, library content or credentials are collected by default.
