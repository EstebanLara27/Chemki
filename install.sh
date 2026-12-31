#!/usr/bin/env bash
# Usage: ./install.sh [folder where you ran npm install]
set -euo pipefail
NPM="${1:-$HOME/Rxnki/web}/node_modules/@ameyanagi"
DEST="$HOME/.local/share/Anki2/addons21/chemki"
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$DEST/web/vendor/editor" "$DEST/web/vendor/headless"
cp -r "$HERE/chemki/." "$DEST/"
cp -r "$NPM/reshiki/src" "$NPM/reshiki/dist" "$DEST/web/vendor/editor/"
cp -r "$NPM/reshiki-headless/src" "$NPM/reshiki-headless/dist" "$DEST/web/vendor/headless/"
echo "Installed to $DEST. Restart Anki."
