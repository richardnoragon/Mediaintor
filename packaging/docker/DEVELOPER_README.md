# Media-inator developer handoff

This kit contains a runnable Linux amd64 Docker image and the source snapshot
used for the handoff, including the shared offline help ecosystem. See README.md
for Docker prerequisites, startup, persistent data, and known desktop limitations.

## Run the application

From the extracted kit directory:

```sh
sha256sum -c SHA256SUMS
python3 tester.py start
```

Open the printed localhost URL and enter the generated password. Explore the
Hub and modules, including Help, onboarding, tours, guided practice, and command
search. Use the synthetic testing profile and put sample files in
`test-data/shared/` (available as `/data` inside the desktop).

After saving your work:

```sh
python3 tester.py stop
```

## Inspect and change the source

```sh
tar -xzf mediainator-source.tar.gz
cd mediainator-source
```

The snapshot contains application source, documentation, tests, and Docker build
tools. It excludes Git history and ignored local profiles, virtual environments,
and build artifacts. `release.json` records the base Git commit and whether the
snapshot included uncommitted changes. `source_dirty: true` means the archive,
rather than that base commit alone, describes the supplied application source.

For a working Git checkout with history:

```sh
git clone https://github.com/richardnoragon/Mediaintor.git
cd Mediaintor
```

Repository access is required if GitHub marks it private. The Docker image has
immutable application source; rebuild to test changes:

```sh
python3 packaging/docker/build_testing_kit.py --output dist/developer-kit --image mediainator:developer-local
```

The rebuild needs internet access for Ubuntu and Python dependencies. This
produces a new image archive, source snapshot, launcher, and checksum manifest.
Existing persistent test data is retained by the launcher; choose a different
`--data-dir` for a fresh profile. Runtime dependency guards remain enabled.

Validation guidance is in TESTING.md and
`test_data/2026-11-08_help_ecosystem/README.md`. Desktop acceptance and host audio,
GPU, and native desktop integration require separate testing. Report the image
ID from release.json and steps to reproduce when sharing a defect.
