# Development and validation

## Architecture

`save_reader.py` reads embedded SGDd definitions and SGDs object records. Unknown encodings remain opaque. `save_editor.py` patches only known fields and length wrappers and retains all unrelated records verbatim. Writes are gated to the researched Patch30_v141 build. `server.py` owns a single local session, previews from the unchanged baseline and preserves other files in complete packages. `desktop.py` supplies native dialogs, menus and export handling through pywebview. The loopback backend requires a random session token and exact host/origin; no remote web assets are loaded.

`garlic_client.py`, credential storage, backup helpers and Windows runtime diagnostics originate from the owner's Dead Island 2 Workshop project. The DL2 adapter handles multiple character files, DATA naming and local key migration. API encryption verification compares every non-sce_sys file plus keystone and actual account/title. API keys and save data are never logged. Uploads are explicit user actions. No credential is provided by CI.

## Binary constraints

Object references are scoped to each SGDD component, not globally unique. Broom transfer traverses and clones every known pointer dependency, remaps identifiers and checks source/target schema equality. New base skill/buff records use matching target definitions. Variable-length edits update the SGDS stream, inner wrappers, outer component length and root PH length. Post-edit parsing validates stream boundaries and proves all original unrelated records remain byte-identical.

The inventory snapshot/cache is preserved, as in the successful console test. That is not proof of a generalized cache-generation algorithm. Code 2 is a byte, code 8 is a signed 64-bit integer for the observed schemas; unfamiliar field encodings stop decoding. Do not guess fields simply because their values look plausible.

Health/stamina enhancement updates both skill level and buff stack. Exact displayed maxima are not inferred solely from these stacks. Immunity edits the current HealthState field, not a verified permanent maximum. Proficiency levels are an experiment; the separate independent unspent-point field has not been established. Never label these as console-tested.

## Run and test

- Core tests: `python -m unittest -v test_workshop.py` (standard library only).
- DOM interaction tests: `npm install --ignore-scripts`, then `npm test`.
- Browser UI/backend: `python server.py`.
- Native shell: install `requirements-desktop.txt`, then `python desktop.py`.
- Build on the target operating system: `python build.py`.

The release workflow runs tests on Windows x64, Intel macOS and Apple Silicon macOS, builds bundled apps and smoke-tests the actual executables. Only if all platforms succeed does a separate job publish the release assets. Frozen self-tests verify resources/runtime, not a live console or an interactive visual session. Mac signatures are ad-hoc, not notarized.

Keep private fixture tests outside the repository. Public tests must synthesize their record definitions and payloads. Existing local integration verified exact reproduction of the earlier broom+glider candidate, changes limited to intended records, restoration of all six numerical high-stat/jump fields and preservation of unrelated records. Never add local research hashes, save contents or inspection JSON to a public commit merely to demonstrate those checks.

## Documentation and maintenance

For every release, update README.md, USER_GUIDE.md, User-Guide.html and CHANGELOG.md together, then bump `server.VERSION`. `render_guide.py` generates the offline guide from Markdown. Keep documentation truthful about current build outputs and pending game tests. Keep installers/source packaging in sync when adding modules. CI checks source changes for corresponding README, guide and changelog updates. Public release archives must never recursively copy a developer's working directory.

## Not implemented in 0.1

Removal of inserted skill/item records, arbitrary story reset, native PS5 saves, a verified independent skill-point editor, trophy repair, exact continuous hold-R1 jump confirmation and a live DL2 GarlicSaves round trip. Keep these limits visible rather than silently treating an experiment as a finished implementation.

## Bundled HTTPS regression

`garlic_client.tls_context()` explicitly loads certifi public roots and optionally adds default configured roots; hostname checking and CERT_REQUIRED stay enabled. certifi is imported lazily so offline parsing does not require networking setup. PyInstaller collects the bundle explicitly. Self-tests assert nonempty trusted roots, and every packaged executable runs `--network-smoke` against the fixed API endpoint with no key, account or save. HTTP status only proves a TLS response, not successful authentication or job permission. Connection messages use fixed reason codes, never raw exception text that could expose proxy credentials or request details.

## Updates (0.2.0)

`updater.py` checks the fixed public GitHub repository without credentials, including complete preview releases. Asset digests come from authenticated HTTPS GitHub API metadata. Downloads are bounded, streamed and hashed; the chosen archive must have the exact expected repository/tag/filename URL. A redirect handler permits only trusted GitHub HTTPS asset hosts. ZIP extraction rejects traversal, duplicate paths, special files, outside/broken/cyclic links and entries beneath symlinks, while preserving legitimate PyInstaller Mac framework links and executable modes. Version/platform/app-ID metadata and Mac codesign checks validate the application.

The desktop controller checks in the background at startup and every 900 seconds. Main-app lifecycle and update-download file locks serialize launch/install and network work. The old frozen app is copied into private update storage as a detached helper, avoiding loaded Windows executable/DLL locks. That helper waits for the parent process to exit, takes the lifecycle lock, rechecks the archive and application, and swaps the app plus Development folder with rollback. Explicit Quit & Install reopens; normal automatic-update quitting stays closed. Source launches cannot replace an installed app. Updates do not read GarlicSaves credentials or user save files.

`test_updater.py` uses synthetic payloads. `test_update_install.py` extracts and installs the real platform build into an isolated temporary Applications directory, validates it and runs the new executable. It does not replace the CI runner's actual Applications folder. Documentation checks and both guide formats must accompany every shipped source change.

## Guided USB workflow (0.3.0)

`usb_saves.Registry` scans bounded PS4/SAVEDATA/account/CUSA12584 locations and exposes opaque entry IDs to the browser. Native folder selection can add a drive root; arbitrary browser paths are never accepted as USB destinations. Discovery is read-only. Opening captures a full encrypted-pair named backup, decrypts with the saved key, validates the actual account/title and records source-pair fingerprints. The UI then requests explicit character selection and shows plain-language edit controls. Broom source selection can use another character in the same complete package; unselected files remain unchanged.

Save changes to USB is one explicit confirmation of encryption, verification and USB replacement. The service still performs its independent decrypt/account/content check. A fresh USB read must match the opening fingerprints before `ps4_backups.install` captures the destination backup and writes both files with verification/rollback. Removal of the drive leaves the verified result retryable without another service request. Changed source progress is never silently replaced. Native/API methods serialize operations through the existing app lock.

The primary UI does not show worker-key setup, hashes, internal filenames, job IDs or separate encrypt/decrypt choices. Settings and Advanced details retain diagnostics and the external file route. Queue status remains visible in human language with elapsed time. `test_guided.py` and `test_ui.cjs` cover this flow with synthetic files and mocked service responses. File/ownership/write verification is distinct from a live console test.
