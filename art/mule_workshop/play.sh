#!/usr/bin/env bash
# Open the workshop player with its own persistent copy of the driver's progress.
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
player="$root/unity/AthenHill/Builds/LinuxDevelopment/AthenHill.x86_64"
if [[ ! -x "$player" || ! -f "$root/unity/evidence/mule_workshop/linux-build.json" ]]; then
    echo "The workshop player has not been built at $player." >&2
    exit 1
fi
data="${XDG_DATA_HOME:-$HOME/.local/share}/athen-hill"
saves="$data/mule-workshop"
normal="${XDG_CONFIG_HOME:-$HOME/.config}/unity3d/Free Column/Athen Hill"
mkdir -p "$data" "$saves"
(
    flock -x 9
    if [[ ! -e "$saves/.initialised" ]]; then
        for file in ward-save.json ward-save.previous.json; do
            if [[ -f "$normal/$file" && ! -e "$saves/$file" ]]; then
                cp -- "$normal/$file" "$saves/$file.tmp"
                mv -- "$saves/$file.tmp" "$saves/$file"
            fi
        done
        touch "$saves/.initialised"
    fi
) 9>"$saves/.startup.lock"
exec "$player" --athen-save-dir "$saves" "$@"
