#!/usr/bin/env bash
# Builds chemki.ankiaddon for AnkiWeb, with ReShiki inside.
# Usage: ./build.sh [folder where you ran npm install]
set -euo pipefail
NPM="${1:-$HOME/Rxnki/web}/node_modules/@ameyanagi"
HERE="$(cd "$(dirname "$0")" && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cp -r "$HERE/chemki/." "$TMP/"
rm -f "$TMP/meta.json" # your own settings
mkdir -p "$TMP/web/vendor/editor" "$TMP/web/vendor/headless"
cp -r "$NPM/reshiki/src" "$NPM/reshiki/dist" "$TMP/web/vendor/editor/"
cp -r "$NPM/reshiki-headless/src" "$NPM/reshiki-headless/dist" "$TMP/web/vendor/headless/"
if [ -f "$HERE/LICENSE" ]; then cp "$HERE/LICENSE" "$TMP/"; else echo "Warning: no LICENSE file next to build.sh"; fi
find "$TMP" -name __pycache__ -prune -exec rm -rf {} +
rm -f "$HERE/chemki.ankiaddon"
(cd "$TMP" && zip -qr -9 "$HERE/chemki.ankiaddon" .) # no top-level folder
ls -lh "$HERE/chemki.ankiaddon"
