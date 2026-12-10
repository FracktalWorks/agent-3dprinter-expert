"""fw-wifi-sync parses what ControlCenter writes to wpa_supplicant.conf."""
import importlib.util
from pathlib import Path

_p = Path(__file__).resolve().parents[1] / "base-image" / "wifi" / "fw-wifi-sync.py"
_spec = importlib.util.spec_from_file_location("fw_wifi_sync", _p)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)

CC = 'country=IN\nctrl_interface=DIR=/var/run/wpa_supplicant GROUP=netdev\nupdate_config=1\nnetwork={\nssid="My Phone"\nscan_ssid=1\npsk="pa55 word!"\n}'


def test_parse_controlcenter_output():
    assert list(mod.parse(CC)) == [{"ssid": "My Phone", "psk": "pa55 word!", "hidden": True}]


def test_parse_open_network_without_psk():
    assert list(mod.parse('network={\nssid="Cafe"\n}'))[0]["psk"] is None
