#!/usr/bin/env bash
# Usage: ./install.sh [folder where you ran npm install]
set -euo pipefail
DEST="$HOME/.local/share/Anki2/addons21/chemki"
HERE="$(cd "$(dirname "$0")" && pwd)"
NPM="${1:-$HERE/.deps}/node_modules/@ameyanagi"
mkdir -p "$DEST/web/vendor/editor" "$DEST/web/vendor/headless"
cp -r "$HERE/chemki/." "$DEST/"
cp -r "$NPM/reshiki/src" "$NPM/reshiki/dist" "$DEST/web/vendor/editor/"
cp -r "$NPM/reshiki-headless/src" "$NPM/reshiki-headless/dist" "$DEST/web/vendor/headless/"
echo "Installed to $DEST. Restart Anki."
