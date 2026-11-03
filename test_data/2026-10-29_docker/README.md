# Kubuntu sharing kit validation — 2026-10-29

Built `mediainator:kubuntu-test-20261029` for linux/amd64 using Ubuntu 26.04. The final `dist/kubuntu-testing-kit.tar` contains only the compressed Docker image, release metadata, checksum manifest, host launcher and tester README. No testing home or developer data is included in the outer archive.

Passed checks:

- 18 focused citation/launcher tests (including the regression for epoch-timestamped packaged extension files).
- Container runtime/Calibre compatibility, citation rendering and packaged GUI import smoke tests.
- Actual desktop launch with a read-only image, dropped capabilities, unprivileged user and scoped persistent mounts.
- Browser authentication through noVNC; Writer is visible with its Paperinator menu (`browser-desktop.jpg`).
- Synthetic references and a connection JSON generated in the separate test profile; Writer extension registration succeeds.
- Healthy startup under both UID/GID 1000 and UID/GID 12345.
- Every distributed file passes SHA256SUMS validation.
- Docker reloads the exported compressed image successfully.
- The distributed `tester.py start --no-browser --port 16081 --data-dir /tmp/mediainator-kubuntu-launcher-validation` starts a healthy desktop.

Container validation used disposable profiles under `/tmp`, never personal libraries. Temporary validation containers were stopped/removed after checking. Testing occurred on this machine, not on separate physical Kubuntu releases. The browser desktop avoids host display-server dependencies; host GPU/audio/default-application integration is outside this kit.

Image identity and the compressed image's checksum are recorded in `dist/kubuntu-testing-kit/release.json`. Reproduce with `python3 packaging/docker/build_testing_kit.py`; launcher unit tests are `python3 -m unittest tests.test_docker_testing`.
