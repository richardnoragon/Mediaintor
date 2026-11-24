# Developer Docker handoff — 2026-11-24

Built from the current development source, including the shared assistance
ecosystem. Image: `mediainator:developer-20261124`, Linux amd64.

Image identity:
`sha256:69a6fd61111ad90b378a58a96b4c3e716e160587522d4664994473292738a2b7`.

## Validation

- Full isolated regression suite passed; `suite.json` and the per-module logs
  beside this file contain the results.
- Focused assistance, legacy help, package installation, and Docker launcher
  tests: 28 passed. Independent-process assistance test: 1 passed.
- Image `verify` passed with no network, a read-only root filesystem, dropped
  capabilities, no-new-privileges, and disposable home/tmp mounts. Runtime
  compatibility, Calibre, bibliography rendering, PDF/BibTeX dependencies, and
  package GUI imports passed without bypassing compatibility guards.
- A temporary container using the launcher's restricted runtime arguments
  became healthy, served `/vnc.html` with HTTP 200 on localhost port 6087, and
  retained a running Hub process. Synthetic Paperinator data and the Writer
  extension initialized successfully. The temporary container was then stopped
  and removed.
- Python compilation and `git diff --check` passed.

Full regression command (the existing virtual environment supplies the declared
BibTeX dependency to system Python):

```sh
MEDIAINATOR_DISABLE_ONBOARDING=1 PYTHONPATH="$PWD/.venv/lib/python3.14/site-packages" /usr/bin/python3 scripts/run_isolated_tests.py --output dist/developer-validation-20261124
```

## Handoff

Build/export command:

```sh
python3 packaging/docker/build_testing_kit.py --output dist/mediainator-developer-kit-20261124 --image mediainator:developer-20261124
```

The local `dist/mediainator-developer-kit-20261124.tar` contains the compressed
image, source snapshot, exact image/source identities, checksums, Python host
launcher, and tester/developer instructions. Build artifacts and disposable
profiles are excluded from GitHub. The kit is intended for Linux Intel/AMD
developer machines with Docker Engine, Python 3, and a browser. Browser audio,
GPU acceleration, native host desktop integration, and complete manual desktop
acceptance are outside these checks.

The November 8 validation record describes the earlier source-only milestone;
this handoff provides a rebuilt Docker image containing that implementation.
