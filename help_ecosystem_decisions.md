# Media-inator help ecosystem — scope and decision record

Opened: 2026-11-07. Status: implemented in development source; owner scope confirmed 2026-11-08. Validation and delivery notes appear below.

## Request and authority

The user requested a help ecosystem for Media-inator, using the supplied help outline as a starting point rather than a limit, with clarification before coding and all decisions documented for later reference.

Reference supplied: `/home/sproket01/Projects/stitchinator/Project Documents Templates/help_outline.md`. The outline contains examples, recommendations and a prior conversation. Its suggested features, mandatory wording and example workflows are reference material, not approved requirements for this project. A matching-named local template is already present as an untracked file and is being preserved.

## Confirmed decisions

- **HELP-001 — Clarify before implementation.** Ask the owner to resolve scope and interaction choices before changing application code. Documentation and read-only discovery can proceed.
- **HELP-002 — Maintain a durable decision record.** Record owner answers, accepted scope, rationale, alternatives, deferrals and later amendments here. Distinguish proposals from accepted requirements. Add accepted architecture decisions to DECISIONS.md when the scope is settled.
- **HELP-003 — Project scope.** Design for Media-inator and its existing module ecosystem. The supplied cross-project outline informs the design but does not authorize edits to other projects.

## Existing implementation observed

- PyQt6 desktop application, with a Hub and independently hosted modules.
- Module-specific offline Markdown guides are registered through `mediainator/guide_paths.py` and packaged through `tools/build_package.py`.
- `mediainator/help_ui.py` provides guide/installation/troubleshooting topics, find-within-topic, restricted guide navigation, About information and a copyable contact report. It does not currently provide a complete onboarding/tour/help-search framework.
- Existing guides and tests are assets to reconcile rather than replace blindly. Help must describe implemented functionality; examples such as library creation, synchronization or repair need verification against each module.
- Existing Docker tester distribution also needs packaged help assets; building a replacement image or updating USB/GitHub is a separate delivery action unless requested.

## Pending clarification

1. Initial coverage: Hub and every current module, or selected modules first?
2. First-release breadth: onboarding, tours, contextual help, empty states, inline explanations, searchable guides, guided tasks, troubleshooting, shortcuts, release notes and problem reporting together, or staged delivery? Command palette, learning center, tips and AI assistance need explicit scope choices.
3. Onboarding trigger and persistence: first Hub launch and first launch of each module, with Skip/Replay and per-profile completion?
4. Guided interaction: highlight real controls and advance after the requested action, or explanatory Next/Back tours? Demo and real-data task behavior must be explicit; user confirmation and existing edit/import guards must be preserved.
5. Help delivery and language: offline local help, optional external links, English initially or additional languages?
6. Problem reporting: copy/save a report, prepare a GitHub issue for user review, or another destination? Nothing is sent automatically without authorization.

## Proposed implementation principles — not yet approved

- One shared assistance framework with module-specific content and supported-action registrations.
- Stable topic/control identifiers connect local guides, search, context help, tours and guided tasks.
- Guidance describes only available actions and explains prerequisites when an action is disabled.
- Search across installed topics rather than only within the current article.
- Separate beginner task help, conceptual learning and advanced reference.
- Replayable/dismissible guidance; completion stored per profile rather than forced repeatedly.
- Useful empty-state actions distinguish an empty catalog from filters returning no matches, Trash, and unavailable catalogs.
- Keyboard-accessible guidance with a readable alternative to visual highlighting.
- Reconcile packaged guides and help tests with the source content; verify source and packaged behavior.

## Decision log

| Date | Reference | Status | Decision / evidence |
| --- | --- | --- | --- |
| 2026-11-07 | HELP-001–003 | Confirmed | Original owner request in this chat; no application code changed. |
| 2026-11-07 | Scope questions | Pending | Owner clarification required before implementation. |

## Owner answers — accepted 2026-11-08

These answers resolve the pending scope questions above; the earlier pending list is retained as history.

- **HELP-004 — Full initial coverage:** Hub and every current module, using one assistance framework with module-specific content.
- **HELP-005 — Complete non-AI scope:** Onboarding, interactive tours, contextual help, useful empty states, tooltips, searchable help, guided tasks, troubleshooting, learning center, shortcuts, release notes, problem reporting, command palette and occasional tips are included. AI assistance is deferred, following the proposed recommendation accepted by the owner.
- **HELP-006 — First-use behavior:** Once per profile for the Hub and each module. Skip and Replay are available; dismissing onboarding suppresses repeated automatic prompts, without implying the task was completed.
- **HELP-007 — Two tour modes:** Interactive guidance highlights real controls and advances on user actions. Next/Back explanatory tours are also offered. Opening help or advancing a step does not trigger data-changing actions.
- **HELP-008 — Practice and real data:** Guided tasks offer isolated sample data and an explicit choice to use real collections. Practice must run with separate profiles, settings and catalog paths; switching practice modes never swaps the active real catalog silently.
- **HELP-009 — English and offline:** English initially; all essential help is installed locally and works offline. Optional GitHub submission remains an external action.
- **HELP-010 — Problem reporting:** Copy/save a report or prepare a GitHub issue for owner review and submission. Do not send reports automatically. The user previews editable report text; diagnostics must not include libraries, paths, document content or credentials by default.

## Implementation decisions — 2026-11-08

- **HELP-011:** Keep existing module guides as authoritative workflow documentation. Add shared, searchable assistance articles with stable topic IDs; link each module's onboarding, tasks and context help to its guide. Unsupported features from the outline are not presented as implemented.
- **HELP-012:** Store assistance preferences in separate profile-and-module-scoped files, avoiding shared-state overwrite races between module processes. Record onboarding dismissal/completion, tip preference and last tip time. Do not store collection content in assistance state.
- **HELP-013:** Command palette invokes existing enabled actions and module-launch controls, preserving their validation, confirmations and unsaved-edit guards. Disabled actions are displayed with prerequisites rather than bypassed.
- **HELP-014:** Tours have keyboard-operable text and Next/Back alternatives. Visual highlights pass clicks through; interactive steps observe signals and never simulate input. Cancellation leaves any already opened editor subject to its normal Save/Discard/Cancel behavior.
- **HELP-015:** Practice uses a fresh, explicitly labeled application process, independent configuration/data directories and synthetic fixtures. Existing runtime guards apply. Missing required practice dependencies are explained rather than overridden.
- **HELP-016:** Tips are opt-out, nonmodal and rate-limited to at most one per seven days per module/profile, after onboarding is dismissed; they do not interrupt modal tasks.
- **HELP-017:** Initial troubleshooting uses symptom/cause/check/solution branches and explicit user-operated navigation to existing tools. No background repairs, deletes or migrations are performed.
- **HELP-018:** Context Help/F1 is available in module screens and child dialogs. Common controls receive explanations; specific module tools retain their own context. Help navigation allows returning to previously read articles, with Back/Forward history.
- **HELP-019:** Packaging includes the shared assistance articles and release notes. Source validation and package checks do not themselves publish a release, rebuild Docker or overwrite the previous USB distribution.


## Final implementation amendments — 2026-11-08

- **HELP-020 — Task completion semantics:** Interactive steps observe the actual control signal. Opening an editor/importer is recorded as opening it, not as a successful write. The final task step explicitly requires the user to verify the stated outcome. This works across different module transaction models without asserting false success. Explanatory mode provides an alternative when an operation is unavailable or the user wants to learn without acting.
- **HELP-021 — Module-specific task coverage:** In addition to add/find/import/report/export/edit/attachments where supported, provide collectible discovery, book/movie/music relationships, research bibliography and version/file tasks, document input/operation/processing tasks, and organization reference/preview tasks. Unsupported task actions are not invented for modules with different models.
- **HELP-022 — Practice fixtures and lifetime:** Fresh practice folders retain synthetic records, image/PDF/reference/audio samples and their own settings. Book practice creates a disposable Calibre library only after runtime verification. Calibre configuration is isolated as well as XDG configuration/data/cache. A selected practice task is passed to its module window and begins in the synthetic context. The practice Hub is independent of the originating Hub; closing guidance does not terminate it. Practice cleanup is manual after its windows have closed.
- **HELP-023 — Tip timing and invalid preferences:** Dismissing onboarding starts the seven-day tip interval, avoiding an immediate follow-up tip. Invalid assistance preference files do not prevent manual help access and are not silently overwritten.
- **HELP-024 — Delivery boundary:** This request is implemented and validated locally. Committing/merging/pushing these new help changes, rebuilding Docker and replacing the previous USB tester kit have not been requested in this work item. The earlier distribution remains the pre-help build.

## Validation status

The full isolated regression run passed **655 tests across 75 test modules**, including 13 new assistance tests and a real independent-module practice test. After final task/content/fixture refinements, focused assistance, legacy help and packaging checks passed again (25 tests). The final independent-process rerun also passed, and real Book practice created its disposable Calibre library successfully outside the sandbox. Process verification, screenshots and commands are recorded in [validation evidence](test_data/2026-11-08_help_ecosystem/README.md). The test interpreter uses the declared bibtexparser dependency from a temporary test directory; no system Python installation was changed.

Manual desktop acceptance remains for the owner/tester, especially long task flows and visual behavior under their preferred KDE scaling and theme. Automated validation does not imply that acceptance or a new installed/Docker release.

- **HELP-025 — Release note source and completion history:** CHANGELOG.md is authoritative for release notes; source help reads it and the bundle builder places it in the installed help assets. Replaying and then skipping onboarding does not erase an earlier completed introduction.
