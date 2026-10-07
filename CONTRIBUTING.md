# Contributing and development workflow

Media-inator currently follows an owner-led personal-use workflow. Start with [README](README.md), [Architecture](ARCHITECTURE.md), [Decisions](DECISIONS.md) and the relevant milestone specification. Templates and rough conversation scaffolds are suggestions; later explicit owner decisions determine scope. Current license/redistribution status is recorded in [LICENSE](LICENSE.md).

## Preparing a change

Use a focused feature/fix branch from local `main` and preserve unrelated working-tree changes. Local `main` is the consolidated further-testing baseline. Remote branches and public release status are unchanged; no mandatory commit prefix or public contribution intake is specified. Use descriptive commit messages explaining the concrete change; split unrelated work into separate changes.

Follow the surrounding Python/PyQt6 patterns. Keep domain validation/storage separate from UI work where practical, use the existing module registry and shared services, and keep long-running file work responsive. Preserve profile ownership, revision checks, preview/confirmation, rollback/source-retention behavior, settings persistence and combined close review. Do not turn automatic refresh or recovery discovery into implicit data writes.

## Tests and review notes

Run tests appropriate to the change using [TESTING.md](TESTING.md). Use disposable libraries/catalogs for import, mutation and fault tests. Document the trigger and resulting behavior, tests and process exit status, storage/schema effects, known limitations and any native desktop checks still required. A test process that crashes after reporting successful assertions must be reported as such.

For a pull request or local review, provide a focused title, the problem and resulting behavior, validation evidence, and screenshots when UI behavior changed. No remote repository URL or automated review requirement is invented here. Owner acceptance and package promotion remain separate from implementing a source change.

## Documentation

Keep [TOC](TOC.md) and document links current. README is the short front page; workflows belong in USER_GUIDE, implementation structure in ARCHITECTURE, accepted choices in DECISIONS, milestone status in ROADMAP, verification in TESTING and changes in CHANGELOG. Update relevant module designs/constitutions when an agreed rule changes. Label historical checkpoints and pending decisions clearly.

## Building and release handoff

The current package version is `0.1.0a1` in [pyproject.toml](pyproject.toml), also described as `0.1.0-alpha.1` in release notes. Source milestones do not automatically increment it or constitute published releases.

1. Define the candidate scope and acceptance criteria, then record the exact source/candidate being validated.
2. Complete regression, disposable-data/failure and relevant native Qt/KDE checks; record unresolved issues explicitly.
3. Build the deterministic personal-use bundle and retain its manifest/checksum:

   ```sh
   python3 tools/build_package.py --output dist
   ```

4. Verify installation, upgrade/repair/uninstall retention and installed-module behavior in an isolated user/Docker environment. Follow [installation](packaging/INSTALL.md) and [Docker instructions](packaging/docker/README.md).
5. Record owner acceptance before the relevant gate/personal Everyday promotion. Keep the prior accepted build and its data compatibility information. Public publication needs separate instruction and resolved licensing.

Future gates use explicit tests and pass/fail criteria, not a mandatory trial duration. M7's outstanding seven-day condition is preserved separately in [Roadmap](ROADMAP.md). The [Versioning reference folder](Versioning/) contains additional policy/templates; it does not by itself change the application's current version or release state.

The package builder includes an explicit payload and the documents under `packaging/`; the root project documents are the development-checkout guide. Reorganizing root documentation does not change installed help automatically.
