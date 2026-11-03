# Export settings verification — 2026-10-09

546 tests across 62 isolated files were exercised. The initial suite passed 60 files; two files expected the previous menu layout/direct export flow. After updating those assertions, all 12 collection UI tests and all 4 Book/menu tests passed on isolated reruns. Original logs and suite.json retain the initial results; the two *-rerun.log files record the final passes. The two new catalog export tests also passed again after final label changes.

Coverage includes configuration-first behavior, five-slot limits, default loading, report/export separation, user/module isolation, selected fields/scope, omitted personal notes and stripped paths, and menus across all modules. Native desktop visual acceptance remains manual.
