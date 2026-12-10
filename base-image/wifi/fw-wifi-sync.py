#!/usr/bin/env python3
"""Import the Wi-Fi network ControlCenter writes to wpa_supplicant.conf into NetworkManager.

Debian 13 images run NetworkManager, which ignores /etc/wpa_supplicant/wpa_supplicant.conf, so the
touchscreen's "Wi-Fi settings" dialog silently did nothing. Triggered by fw-wifi-sync.path (root).
Safe on a Wi-Fi-only printer: if the new network does not come up, the new profile is removed and
the previously active connection is brought back.
"""
import re
import subprocess
import sys

_pos = [a for a in sys.argv[1:] if not a.startswith("--")]
CONF = _pos[0] if _pos else "/etc/wpa_supplicant/wpa_supplicant.conf"
DRY = "--dry-run" in sys.argv


def parse(text):
    """Yield dicts {ssid, psk, hidden} for every network={...} block."""
    for block in re.findall(r"network=\{(.*?)\}", text, re.S):
        def val(key):
            m = re.search(r'^\s*%s=(?:"(.*)"|(\S+))\s*$' % key, block, re.M)
            return (m.group(1) if m.group(1) is not None else m.group(2)) if m else None
        ssid = val("ssid")
        if ssid:
            yield {"ssid": ssid, "psk": val("psk"), "hidden": val("scan_ssid") == "1"}


def nm(*args, check=True):
    print("  nmcli", " ".join("<psk>" if a == "wifi-sec.psk" else a for a in args[:6]), flush=True)
    if DRY:
        return ""
    r = subprocess.run(["nmcli", *args], capture_output=True, text=True, timeout=90)
    if check and r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip())
    return r.stdout.strip()


def profiles():
    out = subprocess.run(["nmcli", "-t", "-f", "NAME,TYPE", "con", "show"], capture_output=True, text=True).stdout
    return [l.rsplit(":", 1)[0].replace(r"\:", ":") for l in out.splitlines() if l.endswith("802-11-wireless")]


def active_wifi():
    out = subprocess.run(["nmcli", "-t", "-f", "NAME,TYPE", "con", "show", "--active"], capture_output=True, text=True).stdout
    for l in out.splitlines():
        if l.endswith("802-11-wireless"):
            return l.rsplit(":", 1)[0]
    return None


def main():
    try:
        nets = list(parse(open(CONF, encoding="utf8", errors="replace").read()))
    except OSError as e:
        print("cannot read", CONF, e)
        return 0
    for n in nets:
        ssid, psk = n["ssid"], n["psk"]
        exists = ssid in profiles()
        if exists and not psk:
            print(f"{ssid!r}: profile exists and no new password given - nothing to do")
            continue
        if psk is not None and not 8 <= len(psk) <= 63:
            print(f"{ssid!r}: WPA password must be 8-63 characters - ignored")
            continue
        prev = active_wifi()
        print(f"{ssid!r}: {'updating' if exists else 'adding'} profile (previous: {prev!r})")
        try:
            if exists:
                nm("con", "modify", ssid, "wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", psk)
            else:
                cmd = ["con", "add", "type", "wifi", "ifname", "wlan0", "con-name", ssid, "ssid", ssid,
                       "connection.autoconnect", "yes", "connection.autoconnect-priority", "10"]
                if n["hidden"]:
                    cmd += ["802-11-wireless.hidden", "yes"]
                if psk:
                    cmd += ["wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", psk]
                nm(*cmd)
            nm("con", "up", ssid)
            print(f"{ssid!r}: connected")
        except Exception as e:  # noqa: BLE001 - roll back, never leave the printer offline
            print(f"{ssid!r}: FAILED ({e}) - rolling back")
            if not exists:
                nm("con", "delete", ssid, check=False)
            if prev:
                nm("con", "up", prev, check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
