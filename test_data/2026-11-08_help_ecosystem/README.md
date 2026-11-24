# Help ecosystem validation — 2026-11-08

Implemented in development source; not committed/pushed or included in a rebuilt Docker/USB release in this work item. Owner scope and decisions: [decision record](../../help_ecosystem_decisions.md).

## Full regression suite

Command:

```sh
MEDIAINATOR_DISABLE_ONBOARDING=1 PYTHONPATH=/tmp/mediainator-help-validation-deps python3 scripts/run_isolated_tests.py --output test_data/2026-11-08_help_ecosystem
```

**655 tests across 75 test modules passed**, including 13 new assistance tests and one real independent-process practice test. `suite.json` and per-module logs contain the results. The system test interpreter lacked bibtexparser; its cached declared 1.4.4 dependency was installed into the temporary PYTHONPATH directory, without changing system Python. Process/socket tests ran outside the sandbox.

Most unrelated tests disable automatic first-use prompts to stay deterministic. The dedicated onboarding test explicitly enables prompts and verifies Hub-then-module ordering, Skip, Finish, Replay, persisted profile/module state and no immediate tip after dismissal. Manual help remains available when the environment variable suppresses automatic prompts.

## Final focused reruns

After module-specific task, synthetic fixture, help-selector and release-note-source refinements:

- Assistance, legacy help and package tests: **25 passed**, in `final_focused.log`.
- Independent-process practice test: **1 passed**, in `final_process.log`.
- Book practice: a disposable Calibre library with a synthetic EPUB was created successfully using the real compatibility guard and an isolated Calibre configuration. The initial in-sandbox version probe failed; the outside-sandbox run passed without bypassing any guard.
- Python compilation and `git diff --check` passed.

## Verified behavior

- The Hub and all registered modules expose the assistance entries, real-control bindings, appropriate guides and guided tasks.
- Help searches installed topics and every module guide, understands common add/create and singular/plural variants, and supports history and revisiting guides. Opening/searching help does not inspect catalogs or probe runtime compatibility.
- First-use state and opt-out seven-day tips are isolated per module/profile; invalid assistance preferences do not break manual help.
- F1 in child dialogs opens context help; controls retain explicit module tooltips and receive additional explanations where appropriate.
- Interactive guidance observes actual signals, uses a click-through spotlight and never simulates an action. Final task completion requires an explicit result check. Explanatory Next/Back mode is available.
- Guided Tasks requires an explicit data-mode choice. Practice creates separate settings/catalogs, strips the original Sample Lab registration, isolates Calibre configuration and uses fresh synthetic fixtures. Real-data commands retain their normal guards and confirmations.
- Palette entries preserve disabled-action behavior and existing operation handlers.
- Empty-state actions distinguish no records, filters with no matches, Trash and unavailable catalogs. Troubleshooting guides checks without writing/repairing data automatically.
- Problem reports contain no automatically collected paths, IDs, catalog contents, credentials or logs. Copy does not open a browser; a GitHub draft requires explicit confirmation and manual submission.
- Bundle inventory includes all assistance modules, shared help assets, release notes and every module guide. Package installation smoke checks pass.

## Visual review

Qt offscreen renders were inspected for onboarding, searchable help, the click-through spotlight, readable tour instructions, task/data-mode choice and Document-inator’s actionable empty state. Images are stored beside this file. Manual desktop acceptance under the owner’s preferred scaling/theme and longer real-data workflows remains an owner/tester step; the images establish layout checks, not a completed owner acceptance gate.
