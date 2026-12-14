# Dying Light 2 Workshop — User Guide

Version 0.3.3 · Mac and Windows · Experimental

## Your save is on a USB drive: start here

You do not need to understand the save’s internal files or set up the connection again every time.

1. **Plug in your USB drive** and open Workshop.
2. On **Open save**, choose your Dying Light 2 save and click **Open this save**. If nothing appears, click **Find my USB save** or **Choose USB drive…** and choose the drive itself.
3. Wait while Workshop backs up the save and opens it using GarlicSaves. Keep the app open.
4. **Choose your character**, then click **Edit this character**. The cards show health, coins, weapon count, and whether a character has a broom to help you recognize it.
5. Select the changes you want. Click **Save changes to USB**, review the list, then confirm.
6. Keep the drive connected while Workshop checks and writes the updated save. Wait for **Saved to your USB drive**.
7. Eject the USB drive, connect it to your PlayStation, and copy the updated save into the console’s **PS4 saved-data storage**. Launch the PS4 version of Dying Light 2 and test your changes.

The main workflow handles opening, encryption, checking and USB copying for you. It does not require selecting DATA files or moving ZIPs around. A saved GarlicSaves connection key is used in the background.

**Only the character you choose is edited.** A single PlayStation save can contain both characters. Workshop keeps the other character’s file unchanged.

## What happens to the original save?

Opening your USB save makes a backup but does not replace anything on the drive. Clicking the final confirmation for **Save changes to USB** authorizes the replacement after encryption and verification.

Immediately before writing, Workshop checks that the USB save still matches the one you opened. If newer progress was copied onto the drive while you were editing, it stops instead of overwriting it. It also creates a fresh named backup of the existing USB save before replacing it.

The result is checked after writing. If a file write fails, Workshop attempts to restore the previous save. Backups remain available. Keep a separate untouched copy of your original save too; no software can guarantee recovery from physical drive failure or power loss.

If you disconnect the drive while the changed save is being prepared, the checked result is kept. Reconnect the same drive and use **Try saving to USB again**. Workshop does not need to upload the save again for that retry. If the save on the drive changed, reopen it instead.

## Choosing character changes

Everything is optional. An unchecked option preserves the value in the save you opened; it does not automatically remove cheats that were already there.

- **Enable broom flight:** adds a broom if needed and enables the ability required to fly. If your other character in the same save has a broom, Workshop can use it automatically. If not, choose another decrypted save containing a broom when asked. The source character is not modified.
- **Fly longer / high stamina:** applies the researched high-stamina preset. This is intended to extend broom flights, but this preset’s behavior in the early character still needs an in-game test.
- **High health:** applies the high-health preset. Current health is not automatically refilled; you may need to heal in the game.
- **High current immunity:** raises the stored immunity value. Whether it remains high after the game recalculates it still needs testing.
- **Super jump — experimental:** applies the researched jump setting. Continuous upward movement while holding R1 is not yet confirmed.

The earlier broom-plus-flight-ability test successfully flew in the game. That does not establish that every new stat or jump option works. Test one change at a time if you are investigating behavior, and check again after saving/reloading the game.

**More character options — experimental** contains combat progression, parkour progression and carried inhibitors. Progression changes may provide more skill points, but an independent “add N points” field has not been verified. They do not directly unlock all skills. Carried inhibitors are separate from the count you have earned by collecting them.

Use **Undo selections** to clear edits before saving. It returns to the opened baseline, not necessarily a clean-game default.

## Trophies

Progression edits can skip the normal events that award trophies. Relevant examples include Combat Master, Parkour Master, Fit as a Fiddle, Ironheart and First Shot. This is a possible trigger risk, not a proven statement that every cheat disables trophies.

Workshop does not edit PlayStation trophy records and cannot guarantee that restoring a value will make a missed trophy appear. If trophies matter, keep an untouched backup and earn the relevant milestones normally before experimenting.

The publisher’s [achievement listing](https://steamcommunity.com/stats/534380/achievements) documents proficiency and first-inhibitor requirements; the [PlayStation trophy guide](https://www.powerpyx.com/dying-light-2-trophy-guide-roadmap/) covers health/stamina requirements. Platform and patch behavior can differ.

## Already decrypted with Save Wizard or another tool?

This remains a separate, key-free route:

1. On **Open save**, expand **I already have a decrypted file from Save Wizard or another tool**.
2. Choose the decrypted file or ZIP. Renamed and extensionless compatible raw files are accepted too.
3. Choose a character and edit it.
4. Click **Export edited file** and save the output. A successful export displays **Saved** with the filename. Canceling keeps your edits available; a failed write shows an error.
5. Use the same external tool/service to re-import and encrypt the edited file for your PlayStation.

No GarlicSaves key is required for local opening, editing or export. A raw decrypted file cannot simply be copied onto USB as a console-ready save. The main button says **Export edited file** for this route so it does not pretend that it has prepared an encrypted USB save.

For Save Wizard, use Advanced Mode, select the correct internal character file, choose **Import File**, then **Apply**. In the tested installation, retyping the selected first hexadecimal F **with the same F value** enabled Apply when importing alone did not. Do not change an arbitrary byte. Exporting again before Apply returned the original data in that installation, even though importing and applying later worked.

## Connection settings — only when needed

Open **Settings → GarlicSaves connection** if the app says its connection needs attention. Connection setup is not a normal editing step.

If the app found a saved key, leave it alone. It can reuse the key from Dead Island 2 Workshop on the same computer through Keychain/Credential Manager. A key on your Mac is not automatically copied to your Windows PC.

For a new connection, expand **Set up the GarlicSaves connection**. Use **Open GarlicSaves setup** to visit its Contribute page, obtain your worker key, paste it into Workshop and choose **Save connection key**. A saved key is kept in the operating system’s secure store, not the app download or a plain settings file.

**Test connection** is available for troubleshooting. You do not have to click it before every save. A successful test confirms authentication but does not prove that GarlicSaves allows save jobs. Its administrators may need to enable general app/API save-job access for the key. Workshop cannot bypass that policy.

Opening a USB save sends it to GarlicSaves for decryption. Saving changes sends the complete edited save for encryption and a fresh checking/decryption pass. The saved key is sent only to that service over HTTPS. Local file editing does not upload saves.

If automatic USB detection cannot be used, Settings also has **Advanced: open the two USB save files manually**. This is a fallback, not the recommended starting point.

## Status and errors

The main progress screen says whether Workshop is opening or saving and shows elapsed time. Queue waiting is not an estimate of completion. Keep the app open while a service job is running. **Technical details** retains the exact service message if troubleshooting requires it.

- **Connection key rejected:** check the key in Settings. Do not post it in screenshots or chat.
- **Free queue closed:** GarlicSaves explicitly reported that its free submissions are closed. Wait, or choose Open a Save Wizard file instead. Do not replace the key just because the queue is closed.
- **Server error / HTTP 500:** the app reached the server, but the request failed there. That alone does not prove queue closure, authentication or job creation. Check the job on the website before retrying a submitted save.
- **App access denied:** ask GarlicSaves administrators about general save-job access for that key.
- **Secure connection failed:** install the current Workshop version and inspect Error details. Versions since 0.1.3 include their own HTTPS root certificates. Do not disable certificate verification.
- **USB disconnected:** reconnect the same drive and retry writing the already checked result.
- **USB save changed while editing:** reopen the current save so newer progress is retained.
- **Console error:** photograph the exact error and say whether it happened while copying or while loading the game. A structurally valid save is not proof of working gameplay edits.

A timeout may leave a remote job running. Check GarlicSaves before starting duplicate jobs. Diagnostic results are retained locally; only a successfully checked result is offered for USB writing.

## Backups and restoring earlier values

Use **File → Backups** or **Show backups** after saving. Mac backups are in `~/Library/Application Support/Dying Light 2 Workshop/Backups`; Windows backups are in `%LOCALAPPDATA%/Dying Light 2 Workshop/Backups`. Named whole-save backups are in `NamedBackups` beside that folder.

Each edited export also keeps a numerical restoration record beside its backup. To restore selected earlier values after playing further:

1. Open your latest save.
2. Select **Restore changes**.
3. Open the relevant restoration JSON record from the backup folder.
4. Select only the values you want to restore and click **Review selected restores**.
5. Confirm USB saving, or export through the external tool route you used.

Restoring old numbers can remove legitimate gains made since the record was created. It preserves unrelated story and inventory. Numerical restoration does not remove an inserted broom or newly added flight ability; reversing that whole experiment requires the untouched full-save backup. It does not repair trophy records.

## Updates and installation

The Mac app and its Development folder belong in **Applications**. Use **Help → Check for Updates** or the **Updates** page. Automatic checking/downloading is on by default, checks at launch/every 15 minutes while open, and keeps downloads in private application support storage rather than Downloads.

A checked update installs when you quit with automatic updates enabled. **Quit & Install Update** installs and reopens Workshop. Active save jobs prevent quitting, and unexported selections trigger a discard confirmation. Update failure attempts to restore the previous app and Development folder. Saves, backups, agreement state and secure keys are outside those folders and are preserved.

If you already have version 0.2.0 or later, update in the app. Older versions need a one-time bootstrap to gain the updater. The project’s README explains installation without using Downloads. On Windows, install the complete release folder using Install-Windows.cmd; do not separate the executable from its runtime files.

## Advanced file options and limits

The editor’s **Advanced file options** retains manual preview, raw file export, restoration export, decrypted ZIP export and checked encrypted ZIP export. A complete package with its original PlayStation metadata is necessary for integrated encryption. Workshop does not invent missing metadata or borrow it from a different save.

Writing is currently restricted to the researched Patch30_v141 format and the integrated USB route to CUSA12584. Other compatible saves may be inspectable. Do not rename a different region to bypass the restriction. This app edits **PS4** saves, including the PS4 game played on a PS5; it is not a native PS5 save editor.

Verification checks structure, the selected account, unedited package files and USB writes. New stat/jump/progression options and this app’s live service-to-console round trip still require in-game validation. Keep those limits separate from automated test success.

## If Workshop will not quit, or Mac asks for passwords

Version 0.3.2 fixes a native close-handler deadlock affecting Command-Q, the close button and quitting to install an update. Confirmation and update preparation now run separately from the native close event. If a save operation is running, wait for it to finish before quitting. Unsaved edits still require a discard confirmation.

The app no longer reads your saved GarlicSaves key at startup. Opening a decrypted file does not need Keychain access. When you first open a USB save or test GarlicSaves, macOS may ask for your **login Keychain password**. This is your Mac's credential prompt, not a request to send your computer password to GarlicSaves. Choose **Always Allow** to remember permission for that app build; **Allow** can prompt again. No password or key is stored in ordinary settings. A new experimental app build can prompt again because these Mac releases are ad-hoc signed.

If the installed older app is frozen, and no save operation is running, use Apple menu → Force Quit. Then run the one-time bootstrap command in the installation instructions. The replacement stays in Applications, preserves your backups and credentials, and does not leave downloads in your Downloads folder.

Startup and keyboard responsiveness are improved in this release as well.

Open the installed Mac app from Applications. Packaged Mac lifecycle checks launch through the normal macOS application launcher and record test-only quit diagnostics on failure.

This release also fixes Mac button replies being blocked by the embedded window, affecting update controls and other native actions.

## Export reports a “status” or “null is not an object” error

Earlier versions could write the file successfully and then fail while displaying the success message. Version 0.3.3 fixes this. That old error alone does not establish that the exported file was damaged or missing. Update Workshop for clear export confirmations. To inspect an earlier export, reopen that exported file in Workshop and check the displayed values. If repeating edits, start from your untouched original backup so progression increments are not applied twice. Import the result into the tool that decrypted it, then apply/re-encrypt before returning it to the console.
