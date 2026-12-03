#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
read -r -e -p 'A meglévő TF Nexus könyvtára: ' target
target=${target/#\~/$HOME}
[[ -f "$target/main.py" && -f "$target/config.json" ]] || { echo 'Nem található a Nexus.'; exit 1; }
exec 9>"$target/.nexus.lock"
flock -n 9 || { echo 'Előbb zárd be a Nexust.'; exit 1; }
backup="$target/backup-1.6-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$backup"
for f in start.sh install-desktop.sh update.sh app_migration.py main.py config.json rounds.py pantheon.py bookmarks.py commander.py commander_data.py zones.json README.md; do
    if [[ -f "$target/$f" ]]; then cp -a "$target/$f" "$backup/"; fi
done
cp start.sh install-desktop.sh update.sh app_migration.py main.py rounds.py pantheon.py bookmarks.py commander.py commander_data.py zones.json "$target/"
mkdir -p "$target/assets/pantheon"
mkdir -p "$backup/assets"
for icon in journal profile-studio atlas; do
    if [[ -f "$target/assets/$icon.svg" ]]; then cp -a "$target/assets/$icon.svg" "$backup/assets/"; fi
    cp "assets/$icon.svg" "$target/assets/"
done
cp assets/pantheon/*.svg "$target/assets/pantheon/"
cp README.md "$target/README.md"
echo "Frissítve. Mentés: $backup"
