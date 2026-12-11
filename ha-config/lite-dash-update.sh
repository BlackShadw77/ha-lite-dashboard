#!/bin/sh
# HA Lite Dashboard: one-tap install.
# Copy this file to /config/lite-dash-update.sh (NOT into www) and add to configuration.yaml:
#
#   shell_command:
#     lite_dash_install_stable: sh /config/lite-dash-update.sh stable
#     lite_dash_install_beta: sh /config/lite-dash-update.sh beta
#
# It downloads the latest release (stable) or the beta pre-release from GitHub into a temporary
# folder, checks the page, then swaps it in for /config/www/lite-dash in one move.
# The previous version is kept in /config/lite-dash-previous, so it can be copied back by hand.
# The download addresses are fixed below: whoever calls the command can only choose stable or beta.
set -u

repo_releases='https://github.com/BlackShadw77/ha-lite-dashboard/releases'
case "${1:-}" in
  stable) download_base="$repo_releases/latest/download" ;;
  beta)   download_base="$repo_releases/download/beta" ;;
  *)      echo "Choose stable or beta." >&2; exit 2 ;;
esac

installed_folder=/config/www/lite-dash
previous_folder=/config/lite-dash-previous
new_folder=/config/lite-dash-new   # on the same disk as www, so the swap is a rename, and not served to the web
files='ha-lite-dashboard.html lite-dash.ico lite-dash.png lite-dash-timer.mp3'

fail() { echo "$1" >&2; rm -rf "$new_folder"; exit 1; }

download() {   # download <address> <file>; https only, follows GitHub's redirect to its file server
  if command -v curl > /dev/null 2>&1; then
    curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' --max-time 40 -o "$2" "$1"
  else
    wget -q -T 40 -O "$2" "$1"
  fi
}

rm -rf "$new_folder"
mkdir -p "$new_folder" || fail "Couldn't make $new_folder."
for file in $files; do
  download "$download_base/$file" "$new_folder/$file" || fail "Couldn't download $file from GitHub."
  [ -s "$new_folder/$file" ] || fail "$file downloaded empty."
done

page="$new_folder/ha-lite-dashboard.html"
head -c 20 "$page" | grep -qi '^<!DOCTYPE html' || fail "The downloaded page doesn't look like the dashboard."
build=$(sed -n "s/.*var BUILD = '\([^']*\)'.*/\1/p" "$page" | head -n 1)
[ -n "$build" ] || fail "The downloaded page has no build number."

# Swap: current -> previous, new -> current. If the second move fails, put the current one back.
rm -rf "$previous_folder"
if [ -d "$installed_folder" ]; then
  mv "$installed_folder" "$previous_folder" || fail "Couldn't move the current version aside."
fi
if ! mv "$new_folder" "$installed_folder"; then
  [ -d "$previous_folder" ] && mv "$previous_folder" "$installed_folder"
  fail "Couldn't put the new version in place; the old one is back."
fi
echo "$build"
