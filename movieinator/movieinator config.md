---
created: 2026-09-19T16:48:22 (UTC +02:00)
tags: []
source: https://www.movienizer.com/help/options-menu.htm
author: 
---

# Options Menu

> ## Excerpt
> Organize movies. Movie organizer. DVD Organizer, movie organizer, organize movies, movie catalog, movie collector, movie database

---
Movienizer is a powerful [movie organizer](https://www.movienizer.com/help/index.htm) that can download information about [movies](https://www.movienizer.com/help/download-information-about-movies.htm) and [people](https://www.movienizer.com/help/download-information-about-persons.htm), saving it into your local film database. Its default settings allow to [start using the program](https://www.movienizer.com/help/quick-start.htm) without looking into user manuals. However, many features in the program can be individually adjusted to fit your needs.

Press F10, or select "Tools" - "Options":

![Open the Options menu](https://www.movienizer.com/screenshots/tools-options.png "Open the Options menu")

This will open the "Options" menu of Movienizer:

![General Options](https://www.movienizer.com/screenshots/options-general.gif "General Options")

By default, the "General" tab is shown. There are several other tabs: Proxy, [User interface](https://www.movienizer.com/help/user-interface.htm), [Download options](https://www.movienizer.com/help/download-options.htm), [Scripts for movies](https://www.movienizer.com/help/download-information-about-movies.htm), [Scripts for persons](https://www.movienizer.com/help/download-information-about-persons.htm), [Custom fields](https://www.movienizer.com/help/custom-fields-and-lists.htm), [Title sort](https://www.movienizer.com/help/quick-filters.htm), [Play options](https://www.movienizer.com/help/external-video-player.htm). Click on the links to learn more about each tab.

The Proxy tab would be useful if you must connect to the internet through a proxy server. Do not enter anything there if you connect to the internet directly.

On the "General" tab, there are some options that we discuss below.

-   Number of symbols in the synopsis - limits the maximum number of characters in movie descriptions and biographies of persons to the specified value. This allows cutting too long descriptions to make other elements of the page visible. The full description can be read after clicking on the "Show more" link or switching to the "Description" tab. This option is also applied to [Reports](https://www.movienizer.com/help/reports-export-and-print-movie-info.htm).
-   Records per search page - limits the maximum number of records shown when you search for movies or people on the "[Search](https://www.movienizer.com/help/search-your-movie-collection.htm)" tab to the specified value. This reduces processing time and allows showing search results faster. This option is also applied to [Reports](https://www.movienizer.com/help/reports-export-and-print-movie-info.htm), if you create reports using search results. If you want to display all results on a single page, enter 0 here (however, if there are too many results, you may need to wait for the program to process results before showing them).
-   Number of frames to save - defines how many random movie shots should be saved to your database automatically when you click on the "[Several shots](https://www.movienizer.com/help/create-movie-snapshots.htm)" button in the built-in player.
-   Automatically add the movie to the collection when you download information - if you download information about some movie, the movie will automatically be assigned the "[In collection](https://www.movienizer.com/help/status-of-the-movie.htm)" status.
-   Automatically set return when changing location of the movie - if you select a different location on the "Editions" tab of the "Edit info" window for some movie and the movie is known to be loaned, Movienizer will automatically mark the movie as returned.
-   Auto filter when typing into the quick search - automatically selects matching entries from the list when you are typing into the "[Quick search](https://www.movienizer.com/help/quick-search.htm)" field. If you deactivate this option, the movie / persons list will be filtered only after you finish typing and click on the "OK" button next to the quick search field. You can consider deactivating this option if you are using an older machine.
-   Show shot's time in the picture window - shows the time in the movie for each shot in the picture viewer. This applies to shots taken with the [built-in player](https://www.movienizer.com/help/create-movie-snapshots.htm).
-   Show movie/person preview on mouse over - displays a hint containing some basic information about the movie or person if you put the mouse cursor over the corresponding link in the main area of the program.
-   Show nice preview - applies styles and formatting to the main list of movies / persons. If you disable this option, the list may be built faster, but no styles / fonts / formatting will be applied to the entries.
-   Show the list of not added movies - if you [add many films](https://www.movienizer.com/help/add-movie-titles.htm) at once and choose to [download information](https://www.movienizer.com/help/download-information-about-movies.htm) about them automatically (using the first search result), Movienizer will skip any movies that it finds no information about. At the end of the downloading process, the program will display a window showing all skipped movies.
-   Prompt to create a backup copy of the database every X days - this option makes sure that you have a recent [backup](https://www.movienizer.com/help/backup-and-restore-database.htm) of your movie database if something bad happens to your system (power outage, virus, HDD failure, etc.). You can change intervals between backups or disable automatic backup prompts at all (not recommended).
-   Refresh the collection when adding / removing - if you add or remove movies or persons, program can automatically update lists on the left to display up-to-date information. However, this requires some additional processing time, so you can consider disable this option on slower computers.
-   Resizing pictures - defines whether pictures in the built-in image viewer should be resized, and to what width.
-   Quick search by filename - enables searching for parts in filenames of your [videos](https://www.movienizer.com/help/add-movies-from-files-and-folders.htm), using the "[Quick search](https://www.movienizer.com/help/quick-search.htm)" feature.
-   Show movie page when going to the previous/ next movie in the edit info - when you open the "Edit info" information, the page of the movie is typically displayed behind it. If you use the "Previous" and "Next" button to navigate from movie to movie directly in the "Edit info" window, Movienizer can also update information in its main window to make it consistent with information displayed in the "Edit info" dialog. To make Movienizer work faster, you can disable this option.
-   Use buffer when reading technical parameters from files - if you add [movies from files](https://www.movienizer.com/help/add-movies-from-files-and-folders.htm), Movienizer reads technical details and saves them into its database, you can find them on the "Editions" tab of movies. This option allows using an alternative method of reading information from video files.

After making any changes, click "OK" to save them and close the window.


## Movie/Music soundtrack connections — requested 2026-11-02

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](../USER_GUIDE.md#related-books-movies-and-music), [technical design](../technical_design_media_links.md) and [validation](../test_data/2026-11-03_media_links/README.md).

## Book/Movie/Music links — requested 2026-11-03

Implemented in the development source: shared **Related books/movies/music** discovery and reciprocal, typed links between books/series, movies and music albums/tracks. Suggestions and manual links require confirmation before saving. Results support Display / Read / Play, format/copy choice, direct Book/Music relationships without films, incomplete albums and retained unavailable links. Matching and local database search run on demand; closed destination modules open through the Hub. Only accessible digital media qualify for new matches; physical-only support remains future consideration in the roadmap. No installed-package promotion is implied. See [workflow](../USER_GUIDE.md#related-books-movies-and-music), [technical design](../technical_design_media_links.md) and [validation](../test_data/2026-11-03_media_links/README.md).
