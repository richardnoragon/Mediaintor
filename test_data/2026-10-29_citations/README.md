# Paperinator bibliography and Writer validation — 2026-10-29

67 targeted tests passed across `test_citations`, `test_paper_core`, `test_m19_paperinator`, `test_helper_install_integrity`, and `test_install_transactions`. The 14 bibliography/UI tests were rerun after the final reference-import changes and passed.

```sh
PYTHONPATH=.venv/lib/python3.14/site-packages QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest tests.test_citations tests.test_paper_core tests.test_m19_paperinator tests.test_helper_install_integrity tests.test_install_transactions -q
```

This checkout's existing virtual environment contains the newly installed BibTeX parser; system Python supplies PyQt6. A normal source installation obtains the declared dependencies from `pyproject.toml`.

The real LibreOffice verification uses an isolated temporary user profile and leaves the normal profile unchanged:

```sh
/usr/bin/python3 scripts/verify_writer_citations.py --output test_data/2026-10-29_citations
```

`writer-verification.json` records the passing checks. `writer-citations.odt` is a synthetic document used to verify persisted citation links; its source records are examples, not actual research references. The check installs the generated extension into its temporary profile, resolves the actual Writer menu command, exercises citation insertion/editing and document order, renders APA/IEEE/Chicago output, converts footnotes in both directions, verifies metadata Undo/Redo, saves/reopens, deletes a citation, and verifies failed-edit rollback.

BibTeX/RIS/CSL JSON parsing, duplicate-review defaults, preferred versions, Unicode/corporate names, missing metadata, disambiguation, grouped citations, project membership refresh, Bookinator read-only links, library identity checks, retained deleted-source records and bundled asset hashes are covered by the targeted tests. Custom package assembly was separately checked for inclusion of the engine, styles and extension resources. No normal user documents or libraries were used for validation.
