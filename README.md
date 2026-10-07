# Media-inator

## Local main verification — 2026-10-07

**518 test executions in 55 isolated test files passed**, plus real Sample Lab import/edit/undo/report scenarios across all thirteen modules. All 215 original lab files remained unchanged. See the [integration evidence](test_data/2026-10-07_integration/README.md) for fixes, commands and remaining acceptance limits. Local `main` is the consolidated further-testing baseline; remote branches and release gates are unchanged.

Media-inator is a Python/PyQt6 desktop Hub for Ubuntu/KDE that organizes media, documents, collections and collectible paper money. Modules share preferences, five-star ratings, activity/recovery tools and saved workspaces.

Available modules: **Book-, Movie-, Music-, Paper-, Game-, Document-, Stamp-, Coin-, Recipe-, Video-, Picture-, Currency- and Organize-inator**. Video covers home/online videos separately from movies; Currency catalogs collectible banknotes and paper money, alongside Coin-inator for coins.

Storage: **Hub.db** centralizes local user/profile administration and preferences. Each module owns its content database; Book-inator keeps ratings/progress in **Bookinator.db** alongside the authoritative Calibre library. See the [storage and migration guide](USER_GUIDE.md#central-user-administration-and-separate-databases).

Development version: **0.1.0a1** (`0.1.0-alpha.1`). Source features, packaged candidates and accepted Everyday installations have separate status; see [Roadmap](ROADMAP.md) and [Changelog](CHANGELOG.md).

Book, Coin, Movie, Music, Paper and Stamp editors offer metadata downloads with **Keep / Overwrite / Merge** review and explicit Save. See [metadata workflows and provider requirements](USER_GUIDE.md).
All modules offer selectable HTML reports, printing, and five named report preferences per user/module, including a default. See [Reports](USER_GUIDE.md#reports-in-every-module).

## Run

From this checkout with the required Python/PyQt6 runtime installed:

```sh
python3 -m mediainator
```

Choose a module button on the Hub. Each module opens in its own process and window; selecting a running module focuses it. Right-click a module button for close and restart controls. Book-inator opens an existing Calibre library; protected library operations require the verified Calibre/runtime combination. Dependency declarations are in [pyproject.toml](pyproject.toml); verified prerequisites and per-user installation instructions are in [packaging/INSTALL.md](packaging/INSTALL.md).

For a read-only sample preview:

```sh
python3 -m mediainator --sample
```

To try writable new-module catalogs with disposable data:

```sh
python3 -m mediainator --sample --collection-library /tmp/mediainator-collections
```

These commands run the source checkout. Installed packages have their own launcher and version.

## Documentation

Start with the [documentation index](TOC.md) or [user guide](USER_GUIDE.md). Detailed information formerly in this README now lives in:

- [Architecture](ARCHITECTURE.md) and [decisions](DECISIONS.md).
- [Roadmap and milestone history](ROADMAP.md) and [changelog](CHANGELOG.md).
- [Testing](TESTING.md) and [contributing](CONTRIBUTING.md).
- [Security and data protection](SECURITY.md) and [license status](LICENSE.md).

The project redistribution license has not yet been established. See [LICENSE.md](LICENSE.md) and the existing package notices before considering public distribution.

**Organize-inator** analyzes local folders, previews document/video/music destinations, keeps matching companions together and records confirmed copy/move/link operations for undo. See the [user guide](USER_GUIDE.md#organize-inator).
