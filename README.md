# Dying Light 2 Workshop

A free, experimental **Mac and Windows desktop editor for PS4 Dying Light 2 saves**, including the PS4 game played on a PS5. It opens individual decrypted character files or a complete decrypted PS4 save package, and offers an optional GarlicSaves workflow for decryption and encryption.

**Current preview: 0.2.0.** Broom flight with the base Paraglider unlock has been confirmed in a console test. Stat, jump, proficiency and inhibitor options are experiments awaiting console validation. This project does not edit native PS5 save files.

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
| Per-value restoration | Saves and reloads numerical restoration records | File-level round trips checked; cannot reset trophy state |
| GarlicSaves | Decrypts DATA pair; encrypts the complete package; checks ownership and content with a fresh decrypt | Mocked integration checks; live DL2 API round trip remains untested |

Opening/exporting saves creates append-only checksum-verified backups. Every edited save/package export also stores its numerical restoration record automatically beside its backup. Renamed standalone decrypted `.sav` exports are accepted; complete package slot filenames remain strict. Source files are not changed by opening or previewing. A complete package keeps the other character, `sce_sys` metadata and unedited files. Version 0.1 prepares an encrypted USB ZIP; copying it to USB is manual, with an external backup first.

## Externally decrypted files — no GarlicSaves key required

Use **Open decrypted file / ZIP** for compatible raw exports from Save Wizard or another decryption tool/service. Local opening, inspection, editing and raw export never require GarlicSaves authentication or job permission. Renamed files, extensionless decrypted data and ZIPs without `sce_sys` can be used for local editing. Re-import the edited raw file through your external tool. A ZIP must contain a recognized decrypted character file; an encrypted DATA pair is not a decrypted export.

Complete `sce_sys` metadata is required only for the integrated encryption route. The app does not manufacture that metadata or assume that all third-party formats are compatible.

## Quick start

1. Back up the **entire** USB `PS4/SAVEDATA/account/CUSA12584` folder. One DATA pair can contain both characters.
2. Open a decrypted `save_main_N.sav`, or use **GarlicSaves → Choose DATA + DATA.bin**.
3. Select the intended character. For a new broom, open your own decrypted donor of the same format.
4. Choose only the edits you want. **High stamina** is independent of high health, jump and progression.
5. Click **Preview & validate edits**, then export an edited `.sav` for Save Wizard, or encrypt a complete package through GarlicSaves.
6. **Save the restoration record** alongside your edited file. Test in the game on a copy.

Writing is intentionally restricted to the researched **`EVersion::Patch30_v141`** format. Earlier compatible saves may be inspected. GarlicSaves container processing is initially restricted to the researched title **CUSA12584**. Do not rename a different region to bypass that restriction.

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

For backend/UI development without a native shell: `python server.py`. Run `python -m unittest -v test_workshop.py test_updater.py`. UI checks use `npm install --ignore-scripts` followed by `npm test`. Build on the target OS using `python build.py`.

See [DEVELOPMENT.md](DEVELOPMENT.md) for format constraints and validation, [CHANGELOG.md](CHANGELOG.md) for changes and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for dependencies. Every shipped change must update the README, User Guide and changelog. Public tests use synthetic saves; personal research saves are never published.

## HTTPS connection troubleshooting

Version 0.1.3 bundles the public CA certificate roots used for HTTPS verification, so Mac/Windows releases do not depend on a Python certificate path from the build computer. Certificate verification remains enabled. Connection errors now distinguish certificate/TLS, DNS, timeout and network failures from an actual 401/403 key or permission response. A saved-key message means a key exists locally; only a successful connection test confirms authentication.

Release smoke checks exercise the bundled executable against the HTTPS API endpoint without credentials or saves. This proves HTTPS connectivity from the build runner, not your Mac’s network, API-job permission or a successful save round trip.
