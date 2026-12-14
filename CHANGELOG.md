# Changes

## 0.3.3

- Fix native file export throwing a JavaScript exception after successful disk writes because the redesigned page no longer has a `status` element. Return structured success/errors to the frontend instead of updating DOM from Python.
- Display success and cancellation separately from export errors; retain unsaved selections after cancellation/failure and restoration-only exports.
- Add synthetic regression checks for real export writes, destination backups, failed replacements, cancellation and the frontend result messages.

## 0.3.2

- Fix the desktop content policy blocking pywebview native bridge replies on Mac; permit required dynamic bridge code only in the desktop shell, preserving host/origin/token checks and external-content restrictions.

- Restrict the native bridge to intended actions, drain pending replies before closing, and avoid reverse DNS lookup when starting the local server.

- Fix native quitting deadlock: no JavaScript, modal dialogs or update copying inside the synchronous close callback; repeated quit requests share one worker.
- Preserve active-job and unsaved-edit guards, update install/reopen behavior, and close the local server cleanly.
- Add packaged GUI tests for native window close, Mac application quit and Command-Q bridge behavior, with bounded timeouts.
- Defer Keychain reads until the first GarlicSaves action; cache the key per session. Read only the secret when loading and only the item reference when updating/deleting, avoiding unnecessary authorization requests.
- Explain Allow versus Always Allow and possible reauthorization after ad-hoc signed app updates. Preserve key-free local editing.

## 0.3.1

- Distinguish an explicitly closed free queue from key/permission errors and general server errors.
- Explain HTTP 500 without claiming that the key was accepted or that a job was created.
- Offer the key-free external-file route directly from the problem screen.

## 0.3.0

- Replace the technical service page with a guided USB → character → edit → save-back workflow.
- Discover Dying Light 2 saves on connected drives; reuse local profile display names where available.
- Keep saved-key setup in Settings and technical/manual file controls inside Advanced sections.
- Show character cards with useful inventory/stat clues and automatically use a broom source from another character in the same save.
- Save verified edits back to the original USB location after a fresh named backup; block changed-source conflicts and preserve retryable results after disconnection.
- Retain key-free external-file editing/export, restoration and the in-app updater.
- Add guided UI, USB discovery, same-save preservation, disconnect/retry and write-rollback regression tests.

## 0.2.0

- Implement Help → Check for Updates inside the app, with startup/15-minute checks and automatic private downloads.
- Add Updates page, persistent ready-to-install banner, automatic-update setting and Quit & Install Update with restart.
- Install queued updates only after the editor exits; preserve Applications location, user backups and credentials.
- Validate checksums, platform/version metadata, safe ZIP links and Mac signatures; roll back app/development folder swaps on failure.
- Add updater regression tests and real packaged update installation checks on Mac and Windows.
- Add a Mac bootstrap command that installs without using Downloads.
- Document the one-time 0.1.x bootstrap; future updates avoid Downloads entirely.

## 0.1.3

- Bundle and explicitly load public HTTPS CA certificates, avoiding build-computer certificate-path dependencies.
- Keep certificate/hostname verification enabled; distinguish TLS, DNS, timeout and connection failures from HTTP authentication errors.
- Smoke-test actual bundled executables against the HTTPS endpoint without keys or saves.
- Clarify saved-key versus authenticated-key status in the README and User Guide.

## 0.1.2

- Make the key-free external workflow prominent on the opening screen.
- Open compatible extensionless/renamed raw files and decrypted-data ZIPs without sce_sys metadata.
- Add regression coverage showing local open/edit/export works without a worker key or service calls.

## 0.1.1

- Automatically retain numerical restoration records with edited exports, and accept renamed standalone decrypted save exports.
- Point update/download links to the preview releases page and improve Mac close/quit shortcuts.
- Require README, both guide formats and changelog updates when source changes in CI.

## 0.1.0

- Created the Mac and Windows Dying Light 2 Workshop desktop preview and platform-native release builds.
- Added bounded schema inspection, inventory search, per-character selection and conservative Patch30_v141 edits.
- Reproduced the console-confirmed broom plus base-Paraglider test byte-for-byte from local private research inputs.
- Added optional high health/stamina, current immunity, jump, proficiency and carried-inhibitor experiments; new behavior awaits console tests.
- Added per-value numerical restoration records and append-only input/export backups.
- Added opt-in GarlicSaves decrypt/encrypt with secure local key reuse and actual result ownership/content verification.
- Added README, in-app User Guide, developer notes, synthetic tests, privacy-aware packaging and documented trophy limits.

Open the installed Mac app from Applications. Packaged Mac lifecycle checks launch through the normal macOS application launcher and record test-only quit diagnostics on failure.
