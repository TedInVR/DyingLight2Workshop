# Dying Light 2 Workshop — User Guide

Version 0.2.0 · Experimental Mac and Windows preview

## What this app edits

Workshop edits decrypted **PS4** Dying Light 2 character saves. Playing that PS4 game on a PS5 is supported by the intended workflow. This is not a native PS5 save editor or a PS4-to-PS5 conversion tool.

The console may show one save entry while the game offers two characters. That entry is an encrypted DATA container and matching DATA.bin key file. Inside it, `save_main_0.sav`, `save_main_1.sav` and other package files can coexist. Workshop lists the character filenames so you can choose one; do not infer which character you want from the filename alone. Check its health, skills and inventory.

Version 0.1 enables writes for `Patch30_v141` only. GarlicSaves container processing supports CUSA12584 initially. An unrecognized build or region is a reason to stop and investigate, not rename files.

## Install and launch

Download the latest release ZIP for Windows, Apple Silicon Mac, or Intel Mac. Extract the complete archive.

- **Mac:** run `Install-Mac.command`. The app and separate Development folder go in Applications. If you install manually, drag both folders there. Quit the running app before replacing it. These builds require macOS 15 or later, are ad-hoc signed and are not Apple notarized.
- **Windows:** run `Install-Windows.cmd`. This installs the complete app folder in your per-user Programs folder and creates a desktop shortcut. Keep its `_internal` runtime files with the executable. Microsoft Edge WebView2 Runtime is required; a separate Python installation is not.

The first launch explains experimental-save risks and optional online processing. Acceptance is stored locally, so returning users are not repeatedly interrupted. Help contains the guide, an update link and About. Starting with 0.2.0, Check for Updates checks and downloads inside the app. See Automatic updates below. Reinstalling preserves the per-user backup folder and OS credential entry.

## Automatic updates

Use **Help → Check for Updates**, or select **Updates** in the sidebar. Workshop checks GitHub, chooses the package for your computer, downloads it privately and verifies its SHA-256 checksum and application identity. Mac packages also undergo signature verification. No GitHub login or GarlicSaves key is used for updates.

**Automatically check and download updates** is on by default. Checks run at launch and every 15 minutes while Workshop is open. A downloaded, verified update is queued until you quit; the running app is not overwritten. With automatic updates enabled, ordinary quitting installs the queued update and leaves the app closed. **Quit & Install Update** installs and then reopens Workshop. If you have unexported edits, you must choose whether to discard them before quitting. Active GarlicSaves jobs prevent quitting for an update.

To keep a queued update from installing on ordinary quit, turn automatic updates off. You can still use Check for Updates, Download Update and Quit & Install Update manually. Update errors appear on the Updates page. An installation failure attempts to restore both the previous app and its Development folder.

On Mac, the app remains `/Applications/Dying Light 2 Workshop.app` and its Development folder remains beside it in Applications. Updates download to `~/Library/Application Support/Dying Light 2 Workshop/Updates`, not Downloads. Windows update storage is `%LOCALAPPDATA%/Dying Light 2 Workshop/Updates`, and the installed app stays in its per-user Programs folder. Your saves, backups, saved key and first-use agreement are outside the app and are not replaced by updates.

Versions 0.1.x do not contain this updater. **One last manual installation of 0.2.0 is necessary** to add it; their old Check for Updates menu cannot install the missing code. Download the built release ZIP for your Mac/PC, not the green Code → Download ZIP source archive. Quit the old version, extract the release and run its installer. After this bootstrap, use the in-app update controls. This one-time archive may be deleted after successful installation.

To avoid Downloads even for this bootstrap, quit Workshop and run this in Terminal:

```sh
curl -fsSL https://raw.githubusercontent.com/TedInVR/DyingLight2Workshop/main/Bootstrap-Mac.command | /bin/bash
```

This runs the installer from this project’s public GitHub repository. It chooses Apple Silicon or Intel, downloads the built app and checksum to private application support storage, verifies the archive, installs the app/Development folder into Applications and removes the temporary files. It does not require Python or your GarlicSaves key.

The updater checks complete public experimental releases as well as normal releases, and requires Mac Apple Silicon, Mac Intel and Windows ZIPs to be present before offering a version. It checks file integrity and app identity; that does not certify gameplay edits or trophy compatibility. The updater does not run checks while Workshop is completely closed; it installs an already downloaded update when you quit.

## Back up before testing

Copy the entire original `PS4/SAVEDATA/account/CUSA12584` folder to a safe location. Include DATA and DATA.bin. That backup protects both characters.

Workshop additionally snapshots every opened/exported save, and the complete encrypted pair before an API decryption request. Backups are append-only and checksum verified. They live under:

- Mac: `~/Library/Application Support/Dying Light 2 Workshop/Backups`
- Windows: `%LOCALAPPDATA%/Dying Light 2 Workshop/Backups`

Use **File → Backups** to open that folder. Do not delete the original console-format backup after obtaining a decrypted `.sav`; it serves a different purpose. Restoring the entire old DATA pair also restores both characters to that backup's point in time.

## Open a save

Use **Open save → Open decrypted file / ZIP**. This local route requires no GarlicSaves account, key or API-job permission. You may select multiple decrypted character `.sav` files (including renamed standalone exports), or a single ZIP containing one complete decrypted package including `sce_sys/param.sfo`.

A compatible raw export from Save Wizard or another tool/service can be opened even if renamed or extensionless. A ZIP containing only decrypted character data also opens without `sce_sys`; these packages stay in the external re-import workflow. Encrypted DATA containers must be decrypted first. The format is validated rather than inferred from the service that supplied it.

The app validates the serialization and makes an automatic backup before opening. Choose the character in the dropdown. Changing characters clears the staged preview. The package label indicates whether you have a complete package for GarlicSaves or a standalone file for the external Save Wizard workflow.

An individual Save Wizard export lacks the container metadata required for fresh encryption. Do not invent or borrow `sce_sys` from a different save. For the integrated workflow, decrypt the original complete DATA pair or open a complete decrypted ZIP.

## Broom and Paraglider

The flight test established that inserting the broom alone is insufficient on the early character. Adding the **base Paraglider skill and buff** made it fly.

1. Open your target character.
2. Choose **Open broom donor**, selecting your own decrypted character that already has the working broom. It must have the same serialization version.
3. Select **Add broom from donor** and **Unlock base Paraglider**. If the target already has a broom, only the unlock may be necessary.
4. Preview, export/encrypt, load the game and equip the broom yourself.

The transplant copies the broom's linked item records into the carried equipment container, keeps existing items and does not copy donor missions, account identity or the rest of its inventory. The inventory inspector is read-only. The app does not bundle another player's save or a personal donor template.

The broom consumes stamina. **High stamina** is a separate option; its new values still need console testing. Test flight from a suitable height as you normally do, and keep a backup. Workshop does not claim infinite flight, no fall damage or an invulnerability feature.

## Health, stamina, immunity and jump

All edit options start unchecked. Selecting **High health** or **High stamina** sets the respective skill level and buff stack to **1169**, matching the researched modded save. It does not increase those stacks beyond that donor. These are internal upgrade counts, not literal health/stamina points. The old character displayed roughly 23,560 maximum health/stamina; the new character may differ because other bonuses are not copied. Current health is not automatically refilled.

**High current immunity** writes the donor's stored current value, approximately **71.45**. The game presents immunity with its own scale. This first implementation does not establish that the maximum capacity or timer will remain elevated after recalculation or reload.

**Super jump candidate** sets `height_jump_skill` to stack **255**, compared with 1 in the early save. It leaves the ordinary jump skill level alone. This matches the donor's buff but has not yet been confirmed to reproduce continuous upward movement while holding R1. It is an experiment, not a verified recreation of that exact behavior.

Apply each feature separately when diagnosing behavior. After loading, check values, movement, stamina consumption, then save/reload to test persistence. Report the exact observed behavior and game build.

## Combat points, parkour points and inhibitors

This preview exposes **additional combat/parkour proficiency levels** as an experimental route toward more available skill points. It adds the chosen level count to the existing bucket, up to 25. It does not directly unlock every skill or modify earned XP.

There is not yet a separately verified “add N unspent skill points” field. The game may reconcile the proficiency level against XP or recalculate available points. Do not assume one added level produces one spendable point until a console test establishes that. Start with one level and inspect available points, earn some XP, save, then reload.

**Set carried inhibitor amount** changes the inventory amount only, within 0–126. It does not rewrite collected-inhibitor progression counters, grant every health/stamina upgrade or claim that inhibitor spending will behave normally. This option also needs testing. Leave it unchecked unless testing it specifically.

## Trophies: what we know and what we do not

Relevant requirements include:

| Trophy | Relevant normal-game action | Why an edit may matter |
| --- | --- | --- |
| Combat Master | Reach maximum combat proficiency | Writing a completed value may bypass the earned-level event. |
| Parkour Master | Reach maximum parkour proficiency | Same concern for parkour. |
| Fit as a Fiddle | Reach maximum health | Artificial upgrade levels may bypass the normal inhibitor-upgrade trigger. |
| Ironheart | Reach maximum stamina | Same concern for stamina. |
| First Shot | Use an inhibitor for the first time | Editing inventory or upgrade state is not the same as performing that action. |

These are **possible trigger risks**, not demonstrated permanent lockouts caused by Workshop. The app does not edit platform trophy records and cannot guarantee a trophy will unlock after restoring values. There is no blanket claim that every save edit disables trophies.

The publisher's [achievement listing on Steam](https://steamcommunity.com/stats/534380/achievements) documents the proficiency and first-inhibitor requirements; the [PlayStation trophy guide](https://www.powerpyx.com/dying-light-2-trophy-guide-roadmap/) describes the PS4/PS5 health and stamina requirements. Platform behavior and game patches can differ. Keep a clean pre-edit backup if trophies matter, and prefer earning the relevant milestones normally before experimenting.

## Preview, export and restoration

Choose **Preview & validate edits**. Review the list and output checksum. Validation verifies known record boundaries and length wrappers and proves that original unrelated records survived unchanged. It does not run the game or prove trophy behavior.

Until you export, unchecking an option and previewing again returns that feature to the opened file's value. Every preview is rebuilt from that baseline. An unchecked option preserves a cheat that was already present in the opened file; unchecked does not mean “remove all prior cheats.”

Every edited save or package export also saves a numerical restoration JSON automatically beside its backup. Use File → Backups to retrieve that record if you did not download a separate copy.

After previewing:

- **Export edited .sav:** for importing into the correct internal file through Save Wizard.
- **Save restoration record:** stores the earlier numerical values changed by this edit in a small JSON file. Save this alongside the edited file before testing.
- **Export decrypted package:** produces a complete ZIP with only the selected character replaced, if metadata is available.
- **Encrypt with GarlicSaves:** submits that complete package and verifies the returned encrypted container.

To undo individual numerical edits **after playing further**, open your latest decrypted character, go to **Restore values**, load the saved record, check the fields you want to restore, and preview. Current story and unrelated inventory remain intact. Review carefully: restored earlier values can remove legitimate numerical gains made since that record was created.

Restoration records cover modified existing stat, buff, skill-level, proficiency and inhibitor fields. They do not remove newly created broom/Paraglider records. A full pre-edit backup is required to reverse that whole insertion experiment. They do not reset or repair trophies. Never use another character's restoration record without understanding the earlier values it contains.

## External decryption and re-import workflow

You can use Save Wizard or a compatible external decryption service without configuring GarlicSaves. Obtain the actual decrypted character file(s), open them locally, edit and export. Return the edited file to the same compatible tool/service for encryption and any required signing. Its service policies and import procedures are separate from Workshop. Do not send the JSON restoration record in place of the edited game-data file.

### Save Wizard

1. Open the encrypted save's **Advanced Mode** and select the correct internal character file in **Current file**.
2. Export that decrypted file, open it in Workshop, preview and export the edited copy.
3. Back in Advanced Mode, select the same internal filename and use **Import File**.
4. Use **Apply** to commit/re-encrypt, then copy the save container back to the console.

In the tested Save Wizard installation, Import File did not enable Apply by itself. Retyping the selected first hexadecimal `F` **with the same `F` value** enabled Apply, after which Import File and Apply worked. Do not change an arbitrary byte to a different value. If anything is unclear, stop and use the backed-up copy.

In that installation, exporting again before Apply returned the original data, even after importing a changed file. That was not proof that the import failed. The in-game broom test succeeded after Apply. Avoid repeating a misleading re-export loop. A renamed experimental export is not automatically evidence of an import error.

## Integrated GarlicSaves workflow

### Set up a key

Workshop attempts to read its saved worker key and, if none exists, reuse the **Dead Island 2 Workshop** worker key from the same computer's Keychain/Credential Manager. The operating system may request credential access. A key saved on your Mac is not automatically available on your Windows PC.

You may also enter the key in **GarlicSaves → Save key securely**. It is saved in the OS secure credential store, not a settings file, repository or app download. Setup opens [GarlicSaves Contribute](https://garlicsaves.com/contribute) in your browser. The app does not include Ted's personal key.

**Test connection** checks authentication and sends no save. Per the service's [API documentation](https://github.com/earthonion/HTOS-web/blob/main/API.md), general save-job API access may need administrator enablement for each key. Authentication success is not proof that decryption/encryption jobs are permitted. Workshop cannot bypass the service's access policy or guarantee an old key remains eligible.

### Decrypt

In **GarlicSaves**, choose DATA and DATA.bin together from the same PS4 save folder. The app validates the pair, backs it up locally, uploads it and requests decrypted metadata too. Queue status shows elapsed time, not an estimate of completion. Keep the app open.

When complete, Workshop opens the package and lists its character files. Select the right one and make your edits. All other package files remain available for encryption. The full decrypted download is retained in `ServiceResults` next to Backups.

### Encrypt and transfer

Preview edits, then choose **Encrypt with GarlicSaves**. Workshop uploads the complete package with its original account identity, downloads the result, then performs a **fresh decryption** to compare the actual account, title, all game-data files and keystone. If a known account-byte-order reversal is observed, it retries that specific correction once. A mismatch stops the operation; diagnostic results are retained.

Only after those checks does **Save verified USB ZIP** become available. Extract that ZIP; its PS4 folder belongs at the root of your USB drive, not inside another enclosing folder. Back up the USB's existing folder before copying. Version 0.1 does not overwrite USB files automatically. Copy the save into the console's PS4 saved-data storage and launch the PS4 game version.

A matching container does not guarantee that an experimental gameplay edit works. The integrated DL2 workflow is implemented and covered by mocked service tests; a live service-to-console round trip for this app is still pending.

### Errors and recovery

**“A worker key is available in secure storage” means only that Workshop found a saved key.** Leave the empty replacement-key field alone and use Test connection to check authentication. A connection error is not automatically a rejected key.

Version 0.2.0 includes its own public HTTPS root certificates. Earlier bundled builds could rely on a certificate path present on the build computer but absent on your Mac. If 0.1.2 shows only “Could not reach GarlicSaves,” install the current release and retry Test connection; your saved key and backups remain in their existing locations. The earlier generic message does not identify the exact cause on your computer.

- **TLS_CA_BUNDLE:** reinstall the current release; its bundled certificate data could not be loaded.
- **TLS_CERTIFICATE / TLS_HANDSHAKE:** secure connection verification or negotiation failed; authentication has not been confirmed. Do not disable certificate verification. If current-version errors persist, investigate HTTPS interception by VPN/proxy/security software.
- **DNS_LOOKUP:** the app could not resolve the service hostname; check DNS/network/VPN.
- **NETWORK_TIMEOUT / NETWORK_CONNECTION / NETWORK_UNREACHABLE:** connectivity failed before authentication was confirmed; check service/network availability. Browser access and app API access can fail differently.


- **401:** the key was rejected; verify it privately.
- **403:** authentication or job permission was denied. If the key is valid, ask GarlicSaves administrators about general save-job access.
- **Queued:** a remote worker has not started; elapsed time is not progress percentage.
- **Timeout or interrupted wait:** the remote job may still finish. Check the job on GarlicSaves before submitting duplicates.
- **Wrong account / content mismatch:** do not copy a diagnostic attempt ZIP to USB. Only use the verified-result download.
- **Console error:** photograph the exact code and state whether it happened during copying or loading. Restore the untouched whole DATA pair for recovery.

No networking occurs during normal local parsing or editing. Only explicit service actions send saves to GarlicSaves; opening the update/setup page uses your browser.
