#!/bin/bash
# One-time installer for versions that do not yet have the in-app updater.
set -euo pipefail
if [ "$(uname -s)" != 'Darwin' ]; then echo 'This installer is for macOS.'; exit 1; fi
case "$(uname -m)" in arm64) LABEL='Mac-AppleSilicon';; x86_64) LABEL='Mac-Intel';; *) echo 'Unsupported Mac architecture.'; exit 1;; esac
VERSION='0.3.1'
BASE="https://github.com/TedInVR/DyingLight2Workshop/releases/download/v$VERSION"
SUPPORT="$HOME/Library/Application Support/Dying Light 2 Workshop/Updates"
mkdir -p "$SUPPORT"
TEMP=$(mktemp -d "$SUPPORT/Bootstrap.XXXXXX")
trap 'rm -rf "$TEMP"' EXIT
ARCHIVE="DyingLight2Workshop-$VERSION-$LABEL.zip"
echo "Downloading Dying Light 2 Workshop $VERSION to private update storage…"
/usr/bin/curl --proto '=https' --proto-redir '=https' --tlsv1.2 --fail --location --show-error --max-time 300 --max-filesize 134217728 "$BASE/$ARCHIVE" -o "$TEMP/$ARCHIVE"
/usr/bin/curl --proto '=https' --proto-redir '=https' --tlsv1.2 --fail --location --show-error --max-time 60 --max-filesize 4096 "$BASE/${ARCHIVE%.zip}-SHA256.txt" -o "$TEMP/checksum.txt"
EXPECTED=$(awk 'NR==1 {print $1}' "$TEMP/checksum.txt")
if ! [[ "$EXPECTED" =~ ^[a-f0-9]{64}$ ]]; then echo 'Invalid download checksum.'; exit 1; fi
ACTUAL=$(/usr/bin/shasum -a 256 "$TEMP/$ARCHIVE" | awk '{print $1}')
if [ "$EXPECTED" != "$ACTUAL" ]; then echo 'Download checksum did not match. Nothing was installed.'; exit 1; fi
/usr/bin/ditto -x -k "$TEMP/$ARCHIVE" "$TEMP/unpacked"
INSTALLER="$TEMP/unpacked/release-stage/Install-Mac.command"
if [ ! -f "$INSTALLER" ]; then echo 'The release is missing its installer.'; exit 1; fi
/bin/bash "$INSTALLER"
echo 'Installation finished. Future updates are available inside the app.'
