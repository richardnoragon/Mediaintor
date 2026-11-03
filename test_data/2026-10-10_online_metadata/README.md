# Online metadata — 2026-10-10

582 tests / 66 isolated test modules passed (suite.json); final_targeted.log records 24 additional focused checks after the final error-handling refinements. Tests are local/mocked for online transports; no user files or private metadata were uploaded.

Consent is profile/module scoped. Imports and attachments enqueue successful item IDs. Every proposed update requires a matching-record selection, Keep/Overwrite/Merge review and explicit editor Save. Denial, cancellation, missing source URLs, no results and transport failures retain current metadata. Cached artwork remains available without permission for new downloads.

Sample Lab: 55 scenario documents, 20 offline JSON-LD pages, all 20 parsed successfully. Baseline verification: 2,865 files. Existing records/preferences were preserved. New labs generated with --all-interactions receive the fixtures too.

Provider references used for implementation:
- [Numista API documentation](https://fr.numista.com/api/doc/index.php): banknote category and type endpoints.
- [Recipe](https://schema.org/Recipe), [VideoGame](https://schema.org/VideoGame), [ImageObject](https://schema.org/ImageObject), [VideoObject](https://schema.org/VideoObject): supported source-page metadata vocabulary.

Limitations: Game/Picture/Recipe/Video require an approved source-page URL with supported JSON-LD; there is no arbitrary website search, JavaScript execution or visual file identification. Manual websites do not become automatic connectors. Numista/TMDb require the user's own credentials; live authenticated calls were not tested.
