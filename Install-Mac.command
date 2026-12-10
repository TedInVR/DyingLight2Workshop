#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
APP='Dying Light 2 Workshop.app'
DEV='Dying Light 2 Workshop Development'
if [ ! -d "$APP" ]; then echo 'Keep this installer next to the application from the extracted ZIP.'; exit 1; fi
if pgrep -f '/Dying Light 2 Workshop.app/Contents/MacOS/' >/dev/null; then echo 'Quit Dying Light 2 Workshop before installing.'; exit 1; fi
DEST='/Applications'
if [ ! -w "$DEST" ]; then echo 'Open the ZIP and drag the app to Applications. Administrator access is needed for this folder.'; exit 1; fi
STAMP=$(date +%Y%m%d-%H%M%S)
if [ -e "$DEST/$APP" ]; then mv "$DEST/$APP" "$DEST/$APP.previous-$STAMP"; fi
if [ -e "$DEST/$DEV" ]; then mv "$DEST/$DEV" "$DEST/$DEV.previous-$STAMP"; fi
ditto "$APP" "$DEST/$APP"
ditto "$DEV" "$DEST/$DEV"
echo 'Installed Dying Light 2 Workshop and its development files in Applications.'
open "$DEST/$APP"
