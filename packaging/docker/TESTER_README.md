# Media-inator / Paperinator — Kubuntu testing kit

This is a testing preview for **64-bit Intel/AMD Kubuntu machines** with Docker Engine running and accessible to the normal desktop user. It provides the application and LibreOffice in a browser desktop. Both Wayland and X11 host sessions are supported through the browser; no host Qt, Calibre, Python packages, LibreOffice extension or display-socket setup is needed. The host needs Python 3 and a current Firefox/Chromium browser. ARM machines are not supported by this image.

## Start

Extract the complete testing kit into a writable folder. Open a terminal there:

```sh
python3 tester.py start
```

The launcher checks and loads the included image on first use, starts the container, opens the browser, and prints the VNC password. Enter that password when the browser asks. Allow up to a minute for the first start. If necessary open the printed localhost URL manually. A new password is generated each time the container is started.

If Docker is unavailable, ask your machine administrator to install/configure Docker Engine and grant Docker access to your normal account; log out/in if group membership changes. Docker access grants substantial control of the machine. Run the launcher as your normal account, without `sudo`, so test documents remain owned by you. No Docker socket or host desktop socket is passed into the application container.

If port 6080 is occupied:

```sh
python3 tester.py start --port 6081
```

## What to test

The browser desktop starts the Media-inator Hub and LibreOffice Writer. Open Paper-inator from the Hub. Two clearly labeled **synthetic** reference records and a project are created on the first start. Existing test data is retained on later starts.

1. In Paperinator, check papers and open **Tools → Bibliographies and LibreOffice…**.
2. Preview APA 7, Cite Them Right Harvard, Chicago 18 author–date and notes/bibliography, and IEEE. Test project selection and BibTeX/RIS/CSL JSON imports.
3. In the container's Writer, use **Paperinator → Connect library…** and choose `/data/paperinator-connection.json`. The extension is already installed in the container's profile.
4. Insert citations, page numbers and a bibliography. Change styles, try Chicago footnotes and Undo/Redo, edit source metadata in Paperinator, then Refresh in Writer.
5. Save documents in `/data` as ODT. Close and reopen them to test persisted citation links.

Right-click an empty area of the container desktop to reopen the Hub or Writer. The browser desktop uses a lightweight window manager rather than KDE. It tests application behavior in an Ubuntu 26.04 user space; it does not establish native integration with every Kubuntu version. Browser audio forwarding, GPU acceleration, host default applications and host Writer integration are not provided.

## Files and persistent data

Inside the kit, `test-data/shared/` is mounted as `/data`. Put sample PDFs, BibTeX/RIS/JSON reference files there to import them, and save exports/ODTs there to retrieve them on the host. `test-data/home/` holds the container's preferences, databases, managed documents and LibreOffice profile. Do not open a database simultaneously in host applications. Keep the testing data separate from your real libraries.

The image includes no developer profiles, personal libraries, credentials or API keys. Online metadata lookup still uses the application's consent/review controls. The container can access the network for those features; only its browser port is published, on `127.0.0.1`. Keep this testing service local.

To keep data outside the extracted kit, use `--data-dir /absolute/path/to/test-data`. Stop the container before backing up or moving that entire directory. Copying the image alone does not back up test data.

## Stop, logs and feedback

Save documents and close their windows before stopping:

```sh
python3 tester.py stop
python3 tester.py status
python3 tester.py logs
```

Closing the browser tab leaves the container running. After stopping, run `start` again to resume the same test data. To start a separate fresh profile, stop first and choose a different `--data-dir`; existing data is not deleted automatically.

For a bug report, include `release.json`, the steps to reproduce, expected/actual behavior, your Kubuntu version and the relevant launcher logs. Review logs for personal filenames or document content before sharing. Screenshots can be taken in the host browser.

## Distribution contents

- `mediainator-image.tar.gz`: Docker image, loaded locally without a registry.
- `release.json`: image identity and archive SHA-256.
- `SHA256SUMS`: checksums for the distribution files.
- `tester.py`: host launcher (Python standard library only).
- `README.md`: these instructions.

Uninstalling this preview does not affect your host applications: save/export anything needed, stop the container, and remove the testing kit and its test data when no longer wanted. The stopped container and loaded image remain in Docker until removed using Docker's normal tools. This is a personal testing build, not a production release or a grant of public redistribution rights; bundled third-party notices are retained inside the image.
