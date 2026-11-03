# Collectible discovery validation — 2026-11-03

Implemented in development source; not packaged, installed or promoted.

Confirmed behavior: filters start unselected; country and time work separately or together; exact year or inclusive From/To time frame; multiple categories and results; Owned records only, outside Trash; unavailable options remain visible and disabled; one Yes/No confirmation before viewing; selected results open in filtered destination collections, including closed modules. US/USA/United States aliases match, with historical countries kept separate. Specimen year takes precedence over a type range; otherwise date ranges match on overlap. Non-numeric dates are not automatically converted between calendars. Wishlist/other statuses are deferred in ROADMAP.md.

Validation:

- `QT_QPA_PLATFORM=offscreen python3 -m unittest tests.test_collectible_discovery tests.test_collection_ui tests.test_module_host tests.test_check_selection -v`: 20 tests passed.
- `QT_QPA_PLATFORM=offscreen python3 -m unittest tests.test_collectible_processes tests.test_related_processes -v`: 2 tests passed outside the sandbox (local socket process tests timed out inside the sandbox, including the existing related-media test).
- Four focused discovery tests passed again after the final selection and unavailable-catalog checks.
- Qt offscreen dialog rendered and visually inspected: multiple checked results, country selected, unavailable Stamps category greyed out, confirmation action accessible.
- Python compilation and `git diff --check` passed.

Coverage includes aliases, exact-year precedence, inclusive range overlap, unknown dates, strict Owned eligibility, Trash exclusion, independent/combined filters, dynamically disabled category/country/year choices, Yes/No behavior, multiple items in one module, multiple destination modules, clearing destination filters, stale selections, profile validation, closed-catalog discovery, closed-module launch, existing process reuse and cancellation for unsaved edits.
