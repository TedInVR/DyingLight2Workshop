# Dying Light 2 Workshop

A free, experimental **Mac and Windows desktop editor for PS4 Dying Light 2 saves**, including the PS4 game played on a PS5. It opens individual decrypted character files or a complete decrypted PS4 save package, and offers an optional GarlicSaves workflow for decryption and encryption.

**Current preview: 0.3.3.** Fixes local file export reporting as well as the earlier Mac quit and Keychain issues. Broom flight with the base Paraglider unlock has been confirmed in a console test. Stat, jump, proficiency and inhibitor options are experiments awaiting console validation. This project does not edit native PS5 save files.

## Start with your USB save

1. Plug in your USB drive and open Workshop.
2. Choose your save and click **Open this save**. The saved GarlicSaves key is used in the background.
3. Choose the character you want to edit.
4. Select your changes and click **Save changes to USB**.
5. Review the plain-language list and confirm. Workshop encrypts/checks the result, backs up the existing USB save and writes it back. Copy that updated save into your PlayStation’s PS4 saved-data storage.

Connection setup lives in **Settings**, not in the editing workflow. The main screen does not ask users to navigate DATA files, choose encryption operations or handle ZIPs. A key-free **I already have a decrypted file** route remains on the opening screen for Save Wizard and other tools. Technical file controls are folded into Advanced options.

## In-app updates and Applications

From version 0.2.0, **Help → Check for Updates** checks and downloads inside Workshop. Automatic checks run at launch and every 15 minutes while the app is open. Downloads stay in private application support storage, never Downloads. A verified update installs when you quit, or **Quit & Install Update** installs immediately after quitting and reopens the app. Saves, backups, agreement state and OS-stored worker keys are preserved. The automatic-update setting can be changed on the Updates page.

On Mac, the app and Development folder stay in **Applications**. Existing versions 0.1.x need one final manual installation of 0.2.0 because their Check for Updates command only opened a web page. Once installed, future updates use the in-app process. For the one-time Mac bootstrap without anything in Downloads, quit Workshop and run `curl -fsSL https://raw.githubusercontent.com/TedInVR/DyingLight2Workshop/main/Bootstrap-Mac.command | /bin/bash` in Terminal. The bootstrap downloads and checksum-verifies the built app in private update storage, installs it in Applications and removes its temporary files. Checks include experimental releases only after all three platform packages are uploaded.

## Downloads and installation

Download the appropriate ZIP from [Releases](https://github.com/TedInVR/DyingLight2Workshop/releases). Each platform is built and smoke-tested on its own operating system before publication. If a build is still running, see [Actions](https://github.com/TedInVR/DyingLight2Workshop/actions).

| Computer | Download | Install |
| --- | --- | --- |
| Mac with Apple Silicon | `Mac-AppleSilicon.zip` | Extract; run `Install-Mac.command`, or drag the app to Applications. |
| Intel Mac | `Mac-Intel.zip` | Extract; run `Install-Mac.command`, or drag the app to Applications. |
| Windows 10/11, 64-bit | `Windows-x64.zip` | Extract the entire ZIP; run `Install-Windows.cmd`. |

The Mac installer places the app and a separate **Dying Light 2 Workshop Development** folder in `/Applications`. Windows installs under `%LOCALAPPDATA%/Programs` and adds a desktop shortcut. Builds include Python; a separate Python installation is unnecessary. Windows requires Microsoft Edge WebView2 Runtime. Mac builds target macOS 15 or later. The Mac app is ad-hoc signed, not Apple notarized; review your Mac's security prompt when opening this downloaded app. Windows is not commercially code-signed.

Read the included [User Guide](USER_GUIDE.md), also available under **Help → User Guide** in the app.

## Features

| Feature | Behavior | Validation status |
| --- | --- | --- |
| Character selection | Lists each `save_main_N.sav` in a complete package; edits one character | File-level preservation checked |
| Inventory inspection | Searchable carried/stored item identifiers and counts | Read-only schema decoding |
| Broom transplant | Copies the donor broom and linked records, retaining existing equipment | In-game success with base Paraglider |
| Base Paraglider unlock | Adds the skill and matching buff, without upgrades | Broom flight confirmed in-game |
| High health / stamina | Sets corresponding skill and buff stacks to 1169, as in the research donor | Experimental; exact displayed maximum depends on other bonuses |
| High current immunity | Sets stored current immunity to 71.45 | Experimental; not verified as a persistent capacity increase |
| Super jump candidate | Sets the height-jump buff stack to 255 | Experimental; continuous hold-R1 ascent unverified |
| Proficiency / point experiment | Adds selected combat/parkour proficiency levels, capped at 25 | Not a verified independent skill-point editor; XP reconciliation and point availability need testing |
| Carried inhibitors | Sets the inventory amount, independently of collected counters | Experimental; not a trophy-safe claim |
| Guided USB save-back | Verified result replaces the same USB save after backup; disconnected drives can retry without re-uploading | Synthetic workflow/write/rollback tests; live USB-to-console test pending |
| Per-value restoration | Saves and reloads numerical restoration records | File-level round trips checked; cannot reset trophy state |
| GarlicSaves | Decrypts DATA pair; encrypts the complete package; checks ownership and content with a fresh decrypt | Mocked integration checks; live DL2 API round trip remains untested |

Opening/exporting saves creates append-only checksum-verified backups. Every edited save/package export also stores its numerical restoration record automatically beside its backup. Renamed standalone decrypted `.sav` exports are accepted; complete package slot filenames remain strict. Source files are not changed by opening or previewing. A complete package keeps the other character, `sce_sys` metadata and unedited files. The guided USB route writes the verified result back automatically after a named backup. It refuses to overwrite a USB save that changed while the character was being edited. Advanced encrypted-ZIP export remains available for manual workflows.

## Externally decrypted files — no GarlicSaves key required

Use **Open decrypted file / ZIP** for compatible raw exports from Save Wizard or another decryption tool/service. Local opening, inspection, editing and raw export never require GarlicSaves authentication or job permission. Renamed files, extensionless decrypted data and ZIPs without `sce_sys` can be used for local editing. Re-import the edited raw file through your external tool. A ZIP must contain a recognized decrypted character file; an encrypted DATA pair is not a decrypted export.

Complete `sce_sys` metadata is required only for the integrated encryption route. The app does not manufacture that metadata or assume that all third-party formats are compatible.

## Opening externally decrypted files

On the opening screen, expand **I already have a decrypted file from Save Wizard or another tool**, then choose your file. Select a character and edit it. The main button becomes **Export edited file**; re-import that output through your external tool. This route has no GarlicSaves account/key requirement and does not put a raw decrypted file onto USB as if it were a console-ready save.

## Trophy and restoration limits

Health/stamina and proficiency edits can bypass normal progression events associated with trophies. This is a risk assessment, not a proven list of cheats that disable trophies. No feature promises trophy compatibility or automatic trophy repair.

Unchecking an option before export restores the opened baseline for that option. A saved restoration record can later restore selected earlier numerical values in a newer save without replacing its story or inventory. That can also remove legitimate stat gains since the record was made. Added broom/Paraglider records are not removable through the first version's numerical restoration tool; use a full pre-edit backup to reverse that entire experiment.

## GarlicSaves key and access

The app attempts to reuse the worker key from **Dead Island 2 Workshop on the same computer**, using macOS Keychain or Windows Credential Manager. Otherwise enter the key in the app. Keys are never included in this repository, screenshots, release archives, settings JSON or diagnostics. Reuse cannot transfer a key between computers automatically.

GarlicSaves controls API access. Its [API documentation](https://github.com/earthonion/HTOS-web/blob/main/API.md) states that general save-job access may need administrator enablement even for an authenticated key. A connection test sends no save and does not establish job-creation permission. Workshop cannot override service policy or promise that a previously working key remains eligible.

## Development

The parser, writer and loopback backend use the Python standard library. Optional HTTPS processing also uses the bundled certifi certificate roots. For the desktop shell/build dependencies:

```sh
python3 -m venv .venv
# Activate .venv for your shell, then:
python -m pip install -r requirements-desktop.txt
python desktop.py
```

For backend/UI development without a native shell: `python server.py`. Run `python -m unittest -v test_workshop.py test_updater.py test_guided.py`. UI checks use `npm install --ignore-scripts` followed by `npm test`. Build on the target OS using `python build.py`.

See [DEVELOPMENT.md](DEVELOPMENT.md) for format constraints and validation, [CHANGELOG.md](CHANGELOG.md) for changes and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for dependencies. Every shipped change must update the README, User Guide and changelog. Public tests use synthetic saves; personal research saves are never published.

## HTTPS connection troubleshooting

Version 0.1.3 bundles the public CA certificate roots used for HTTPS verification, so Mac/Windows releases do not depend on a Python certificate path from the build computer. Certificate verification remains enabled. Connection errors now distinguish certificate/TLS, DNS, timeout and network failures from an actual 401/403 key or permission response. A saved-key message means a key exists locally; only a successful connection test confirms authentication.

Release smoke checks exercise the bundled executable against the HTTPS API endpoint without credentials or saves. This proves HTTPS connectivity from the build runner, not your Mac’s network, API-job permission or a successful save round trip.

GarlicSaves may temporarily close its free queue. Workshop distinguishes an explicit free-queue-closed service response from a rejected key or a general server error. An HTTP 500 response alone does not prove queue closure, key validity or job creation. The key-free Save Wizard/external-file route remains available; Workshop cannot bypass the service’s queue policy.

### Quitting and Mac Keychain permissions

Command-Q, the red close button and Quit & Install Update share an asynchronous close flow. Save jobs still block quitting and unsaved selections still require confirmation. The native close callback no longer waits for JavaScript, dialogs or update copying. Packaged GUI tests exercise actual close/quit events before releases.

Launching Workshop and local-file editing do not read Keychain. The first GarlicSaves action loads the saved key once for that session; reads no longer request a second item reference, and saving does not first read the old secret. Choose **Always Allow** in a genuine macOS prompt for Workshop to remember permission for that build. **Allow** permits only that request. These experimental Mac builds are ad-hoc signed, so a changed build can require authorization again; this release does not bypass Keychain protection or promise permission will survive every update.

If an older version freezes while quitting, Force Quit it when no save operation is running, then use the bootstrap command above once. It installs the fixed app in Applications without using Downloads.

Startup fixes restrict the native bridge to intended actions and avoid reverse DNS for the loopback server. The asynchronous quit worker drains pending bridge replies before disposing the browser view.

Open the installed Mac app from Applications. Packaged Mac lifecycle checks launch through the normal macOS application launcher and record test-only quit diagnostics on failure.

The desktop-only page policy permits the dynamic code required by pywebview’s native bridge. The browser-only policy does not. External scripts, connections and embedded objects remain blocked; the loopback server still requires host, origin and session-token checks.

### Local export confirmation

Version 0.3.3 removes the obsolete native status-element update that could report a JavaScript error after a file had already been written. Export results now appear as a plain success/cancellation message; actual failures remain in the error area. Canceling or a failed write preserves unsaved selections, and exporting a restoration record does not mark the edited save as saved. Existing destination files are still backed up before replacement.
