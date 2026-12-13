Dying Light 2 Workshop 0.3.2 — quit and Keychain fixes.

- Fix the Mac close/quit deadlock, including Command-Q and quitting for updates.
- Keep save-job and unsaved-edit safeguards while moving dialogs and update preparation off the native close callback.
- Stop reading Keychain at startup. Only the first GarlicSaves action requests the saved key; local editing needs no password prompts.
- Avoid requesting both secret data and item access together. Choose Always Allow to remember Keychain permission for this build; ad-hoc signed updates can still require reauthorization.
- Test actual packaged GUI close/quit events, core behavior, user interface and packaged update installation on Mac Apple Silicon, Mac Intel and Windows.

If an old app freezes while quitting, Force Quit when no save operation is running and use the README bootstrap command once. It installs in Applications without using Downloads. Backups and saved credentials are preserved. README and User Guide include troubleshooting steps.
