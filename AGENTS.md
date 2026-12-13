# Dying Light 2 Workshop — continuing project instructions

The owner explicitly authorizes all requested GitHub updates, releases and fixes without repeated publication approval. Maintain **Mac and Windows** versions. Update README.md, USER_GUIDE.md, generated User-Guide.html and CHANGELOG.md with every shipped change. This standing authorization does not override tool-level approval controls.

Never publish personal saves, donor templates, account IDs, worker keys, private inspection output or credential values. Use synthetic fixtures in public tests. Release packaging uses an explicit source allowlist. Preserve the stable app ID `local.ted.dl2workshop`, user backups, local agreement state and secure credentials during updates.

Scope is PS4 Dying Light 2, including the PS4 version played on PS5. Do not assume a console-version mixup. The DATA container may hold both character files; preserve every unselected file and metadata during integrated encryption. Make append-only verified backups before mutations/exports. Never call an output USB-ready before the actual ownership/content verification finishes.

Separate confirmed console behavior from structural validation. Broom + base Paraglider flight is confirmed; numerical stats, proficiency points and hold-R1 jump still need testing. Unchecking preserves opened baseline, not necessarily a clean-game default. Restoration must not erase later story/inventory. Do not claim trophy compatibility or retroactive trophy repair. No story reset is implemented.

Reuse the previous app's worker key only via the same computer's OS credential store. Never bundle it. Authentication is not job permission; GarlicSaves controls API policy. Present queue status and elapsed time without an ETA.

Use readable compact panels, independent options, native file dialogs, stable title/icon, keyboard close/quit and fit controls. Prevent wheel changes on numeric/select controls. Keep the guide and known limitations accessible in Help. Do not silently discard unexported selections on quit.

Maintain the key-free local workflow for Save Wizard and compatible external decryptors. Accept supported raw decrypted files and data-only ZIPs without sce_sys metadata; only integrated encryption needs a complete package. Never make key setup a prerequisite for local editing.

Maintain the in-app updater introduced in 0.2.0: Help → Check for Updates must check/download within the app, not just open a browser. Default automatic checks at launch/every 15 minutes while open, private update-cache storage (never Downloads), install queued updates on quit and offer Quit & Install Update with reopen. Keep the Mac app and Development folder in Applications. Preserve user support storage and OS credentials. An older app without updater code requires a clearly explained one-time bootstrap.

The 0.3.0 interface must keep the primary workflow simple: choose a detected USB save → Open this save → choose character → edit → Save changes to USB. Reuse stored credentials without showing worker-key setup in the main flow. Put connection setup in Settings and technical filenames, hashes and export controls behind Advanced details. Preserve the explicit key-free external-file route. USB write-back requires a verified encrypted result, correct source account, unchanged source fingerprints, a fresh destination backup and rollback on failure. Never expose filesystem paths as writable browser-supplied USB targets.
