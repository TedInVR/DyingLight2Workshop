#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
APP='Dying Light 2 Workshop.app'
DEV='Dying Light 2 Workshop Development'
if [ ! -d "$APP" ]; then
  echo 'This folder does not contain the compiled app. It may be a source-code ZIP.'
  echo 'To install in Applications without using Downloads, quit Workshop and run:'
  echo 'curl -fsSL https://raw.githubusercontent.com/TedInVR/DyingLight2Workshop/main/Bootstrap-Mac.command | /bin/bash'
  exit 1
fi
if [ ! -d "$DEV" ]; then echo 'The release is missing its Development folder.'; exit 1; fi
if pgrep -f '/Dying Light 2 Workshop.app/Contents/MacOS/' >/dev/null; then echo 'Quit Dying Light 2 Workshop before installing.'; exit 1; fi
DEST='/Applications'
if [ ! -w "$DEST" ]; then echo 'Applications is not writable. Drag the app there in Finder with administrator authorization.'; exit 1; fi
STAMP=$(/usr/bin/uuidgen)
NEW_APP="$DEST/.DL2W-new-$STAMP.app"
NEW_DEV="$DEST/.DL2W-dev-new-$STAMP"
OLD_APP="$DEST/.DL2W-old-$STAMP.app"
OLD_DEV="$DEST/.DL2W-dev-old-$STAMP"
MOVED_APP=0; MOVED_DEV=0; INSTALLED_APP=0; INSTALLED_DEV=0; SUCCESS=0
cleanup() {
  if [ "$SUCCESS" -eq 0 ]; then
    if [ "$INSTALLED_APP" -eq 1 ]; then rm -rf "$DEST/$APP"; fi
    if [ "$INSTALLED_DEV" -eq 1 ]; then rm -rf "$DEST/$DEV"; fi
    if [ "$MOVED_APP" -eq 1 ]; then mv "$OLD_APP" "$DEST/$APP"; fi
    if [ "$MOVED_DEV" -eq 1 ]; then mv "$OLD_DEV" "$DEST/$DEV"; fi
  fi
  rm -rf "$NEW_APP" "$NEW_DEV"
}
trap cleanup EXIT
/usr/bin/ditto "$APP" "$NEW_APP"
/usr/bin/ditto "$DEV" "$NEW_DEV"
/usr/bin/codesign --verify --deep --strict "$NEW_APP"
if [ -e "$DEST/$APP" ]; then mv "$DEST/$APP" "$OLD_APP"; MOVED_APP=1; fi
if [ -e "$DEST/$DEV" ]; then mv "$DEST/$DEV" "$OLD_DEV"; MOVED_DEV=1; fi
mv "$NEW_APP" "$DEST/$APP"; INSTALLED_APP=1
mv "$NEW_DEV" "$DEST/$DEV"; INSTALLED_DEV=1
open "$DEST/$APP"
SUCCESS=1
rm -rf "$OLD_APP" "$OLD_DEV"
echo 'Installed Dying Light 2 Workshop and its Development folder in Applications.'
