#!/usr/bin/env bash
# Installs the Agata cursor themes for the current user (no sudo required).
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/dist"
DEST="$HOME/.icons"
ALL=(Agata-Nord-Dark Agata-Nord-Light Agata-Gruvbox-Dark Agata-Gruvbox-Light)

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  echo "Usage: $0 [THEME...]"
  echo "Themes: ${ALL[*]} (default: all)"
  exit 0
fi

themes=("$@")
[[ $# -eq 0 ]] && themes=("${ALL[@]}")

for t in "${themes[@]}"; do
  if [[ " ${ALL[*]} " != *" $t "* || ! -f "$SRC/$t-cursors/index.theme" ]]; then
    echo "Unknown or missing theme: $t" >&2
    exit 1
  fi
done

mkdir -p "$DEST"
for t in "${themes[@]}"; do
  rm -rf "${DEST:?}/$t-cursors"
  cp -r "$SRC/$t-cursors" "$DEST/"
  echo "Installed: $DEST/$t-cursors"
done
echo "Select the cursor theme in your desktop's theme settings."
