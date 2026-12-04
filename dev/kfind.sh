#!/bin/sh
# Resolve icon names the way KDE does (kiconfinder6), against a theme built
# in this repo, without touching the user's own KDE settings or icon cache.
#
#   dev/kfind.sh [Elementary-KDE|Elementary-KDE-Mono] name...
#
# Prints the file each name resolves to (repo paths shortened). A path under
# /usr/share/icons/breeze means the name falls through to Breeze.
set -eu
repo=$(cd "$(dirname "$0")/.." && pwd)
theme=Elementary-KDE
case "${1:-}" in Elementary-KDE*) theme=$1; shift ;; esac
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
mkdir -p "$sandbox/cfg" "$sandbox/data/icons"
ln -s "$repo/$theme" "$sandbox/data/icons/$theme"
printf '[Icons]\nTheme=%s\n' "$theme" > "$sandbox/cfg/kdeglobals"
for name in "$@"; do
    path=$(XDG_CONFIG_HOME="$sandbox/cfg" XDG_DATA_HOME="$sandbox/data" QT_QPA_PLATFORM=offscreen \
           kiconfinder6 "$name" 2>/dev/null || true)
    [ -n "$path" ] && path=$(readlink -f "$path" | sed "s|$repo/||")
    printf '%-40s %s\n' "$name" "${path:-(not found)}"
done
