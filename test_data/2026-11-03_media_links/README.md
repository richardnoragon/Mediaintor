# Shared media links — source verification 2026-11-03

Implemented SOUNDTRACK-01 and MEDIA-LINKS-02 in the development checkout. No live libraries were modified, no package was installed, and no release/Everyday promotion occurred. All fixtures use disposable temporary catalogs and dummy media; player/reader launches are mocked in feature tests.

## Feature verification

- [Final feature log](feature-final.log): **28 tests passed** across `tests.test_related_media` and `tests.test_related_processes`, including real local sockets and real module subprocesses. Run outside the restricted sandbox, which blocks local socket listeners.
- [Confirmation follow-up](confirmation-final.log): explicit reverse-direction saving and cancellation verified after the final dialog wording change; one additional unique feature test (29 unique feature checks in total).
- A separate 45-test run covering feature tests, existing ProcessHub/ModuleProcesses integration and Document toolbox tests passed outside the sandbox. In particular, the actual LibreOffice conversion checks passed there.
- Existing citations suite: **15 passed** using the already installed project dependency at `.venv/lib/python3.14/site-packages`; the system Python alone lacks bibtexparser. No dependency was downloaded or installed.
- `git diff --check` and Python compilation passed.
- [Dialog screenshot](related-dialog.png) was rendered with the offscreen Qt platform and visually inspected. It shows grouped results, unsaved suggestions and a confirmed Incomplete soundtrack.

Coverage: reciprocal many-to-many relationships, manual and suggested confirmation/cancellation, direction/edit/remove, current-profile isolation, catalog replacement, read-only catalog access and Trash exclusion, stable book/series/track identities, member inheritance, series order and unavailable-member labels, direct Book/Music relationships, audio-only books without duplication, partial album playback, individual-song playback, copy choice, ebook Read, exact-track Display, editor cancellation, close guards, local catalog errors, malformed navigation, actual local-socket receiving, Hub routing to closed destinations and window reuse.

Commands:

```sh
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_related_media tests.test_related_processes -v
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_related_media tests.test_process_hub tests.test_module_processes tests.test_document_toolbox -v
QT_QPA_PLATFORM=offscreen PYTHONPATH=.venv/lib/python3.14/site-packages /usr/bin/python3 -m unittest tests.test_citations -v
```

## Broad regression run and remaining baseline issue

The initial full isolated run is preserved in [suite.json](suite.json) and per-file logs. It ran in the restricted sandbox. Module process/socket tests failed or timed out because local sockets were blocked; Document conversion hit a read-only runtime directory; citations lacked bibtexparser in system Python. Those affected areas passed on the reruns described above. The early feature log also includes the corrected integration-test cleanup race: the test now waits for asynchronous navigation to finish before closing the destination.

**One unrelated baseline assertion remains:** `test_book_menus.BookMenuTests.test_other_module_menus_and_library_status` expects Paper's old Tools menu without “Bibliographies and LibreOffice…”, while the pre-existing source includes that action. This change does not alter Paper's menu or the existing citation implementation, and the stale assertion was not rewritten as part of media links. The complete regression suite is therefore not claimed green.

Owner KDE desktop acceptance, real-file decoding/player behavior and installed-package verification are not claimed by these source/offscreen tests. Relationship backups require MediaLinks.sqlite as described in the [technical design](../../technical_design_media_links.md).
