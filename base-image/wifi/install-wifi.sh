#!/usr/bin/env bash
# Make the touchscreen "Wi-Fi settings" dialog work on Debian 13 / NetworkManager.
#   sudo bash install-wifi.sh [--user pi]          # dry run
#   sudo bash install-wifi.sh --yes
# Changes: /usr/local/bin/iwlist (scan shim), /usr/local/sbin/fw-wifi-sync + fw-wifi-sync.path/.service,
#   and /etc/wpa_supplicant/wpa_supplicant.conf becomes owned by the printer user (ControlCenter runs
#   as that user and could not open the root-only 600 file). Does not touch the active Wi-Fi connection.
set -euo pipefail
DO=0; U=pi; HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
while [ $# -gt 0 ]; do case "$1" in --yes) DO=1;; --user) U="$2"; shift;; *) echo "unknown $1" >&2; exit 2;; esac; shift; done
[ "$(id -u)" = 0 ] || { echo "run with sudo" >&2; exit 2; }
run() { if [ "$DO" = 1 ]; then "$@"; else echo "   [dry-run] $*"; fi; }
command -v nmcli >/dev/null || { echo "NetworkManager not present - nothing to do"; exit 0; }
run install -m 755 "$HERE/fw-iwlist" /usr/local/bin/iwlist
run install -m 755 "$HERE/fw-wifi-sync.py" /usr/local/sbin/fw-wifi-sync
run install -m 644 "$HERE/fw-wifi-sync.service" /etc/systemd/system/fw-wifi-sync.service
run install -m 644 "$HERE/fw-wifi-sync.path" /etc/systemd/system/fw-wifi-sync.path
run install -d -m 755 /etc/wpa_supplicant
[ -f /etc/wpa_supplicant/wpa_supplicant.conf ] || run touch /etc/wpa_supplicant/wpa_supplicant.conf
run chown "$U:$U" /etc/wpa_supplicant/wpa_supplicant.conf
run chmod 600 /etc/wpa_supplicant/wpa_supplicant.conf
run systemctl daemon-reload
run systemctl enable --now fw-wifi-sync.path
echo "done. Test: sudo /usr/local/sbin/fw-wifi-sync --dry-run   |   iwlist wlan0 scan"
