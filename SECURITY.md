# Security and data protection

Media-inator is an unpublished personal-use desktop project. There is no declared public supported-release matrix, dedicated security email address or response-time commitment. Runtime compatibility and recorded milestone acceptance are documented in [Testing](TESTING.md) and [Roadmap](ROADMAP.md).

## Reporting a concern

Use an established private channel to the project owner for sensitive findings. A public intake channel has not been designated. Include the affected build/runtime, reproduction steps on disposable data, and expected versus observed behavior. Do not post library databases, financial statements, private paths, book/document contents, recovery drafts or raw logs in public reports. Prefer the application's explicit redacted diagnostics preview/export when it is relevant.

## Protected operations and external applications

Protected Calibre access is validated against Calibre 9.2.1 and the verified Ubuntu/KDE runtime. There is no compatibility override; upgrading Calibre requires revalidation. Browsing uses coherent private snapshots; writes use Calibre's APIs and access locks. These checks do not protect against arbitrary external tools that bypass locks or modify files concurrently.

Readers open the library's actual files. Close Calibre and other readers before protected refresh/read/write operations. Only verified Hub-owned reader processes are managed; unrelated external applications are not adopted or force-killed. Private snapshots require space and reject detected source changes and unregistered symbolic links. Registered ebook import links depend on the original file remaining available.

## Stored data and imports

Settings use versioned, atomic saving and an instance lock. Damaged or newer settings stop startup without being overwritten; failed preference saves can block exit. Catalogs, history, ratings and recovery data are separate from managed program releases; [Architecture](ARCHITECTURE.md#storage-and-relationships) describes their locations.

Copy retains the original. Move removes the source only after verified storage and catalog saving. Link leaves external storage responsible for availability. Metadata saves may make Calibre rename its own paths. Normal removal in the new collection modules uses recoverable Trash and retains attachment files. Paper's permanent deletion has its own preview and managed-file rules.

Financial data stays in the profile-owned Currency catalog and attached statement files. The current implementation has no bank connection or online rate fetching. Opening an HTTP(S) source/video link explicitly hands it to the browser. Opening attachments uses the associated desktop application.

## Backups and recovery

Keep copies of the original Calibre library and module application data before upgrades or data-format migrations. Preserve profile identity/settings, history, ratings, recovery folders and managed attachments together. Back up externally linked sources separately. A JSON/CSV catalog export is not a complete library/file backup. Close writers/readers before copying SQLite-backed data; do not assume a partial database-file copy is coherent.

Do not delete settings or recovery folders to repair a failed operation. Successful partial writes remain committed. Emergency preservation protects outstanding Book-inator edits only after the documented failed-save/retry path; it is not automatic draft backup against power loss. On restart, inspect and explicitly confirm recovery. See [User guide](USER_GUIDE.md#emergency-preservation-and-closing) and [Troubleshooting](packaging/TROUBLESHOOTING.md).

## Packages and publication

Per-user install/uninstall retains user data and does not install system prerequisites. Checksums verify bundle contents; they do not establish publisher trust. Project redistribution licensing remains unresolved ([LICENSE](LICENSE.md)); personal packaging and acceptance are not public-publication approval. Installation details: [packaging/INSTALL.md](packaging/INSTALL.md).
