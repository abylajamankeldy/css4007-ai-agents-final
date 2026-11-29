"""Download the official Roblox API dump used by the lookup_roblox_api tool.

Usage:  python scripts/fetch_api_dump.py
Writes: data/api-dump.json  (about 8 MB, not committed; re-run to update)

Источник — зеркало дампа API, который выгружает сам Roblox Studio (репозиторий
MaximumADHD/Roblox-Client-Tracker, ветка roblox). Файл большой, поэтому не храним его в git.
"""
import json
import os
import sys
import urllib.request

URL = "https://raw.githubusercontent.com/MaximumADHD/Roblox-Client-Tracker/roblox/API-Dump.json"
OUT = os.path.join("data", "api-dump.json")


def main():
    os.makedirs("data", exist_ok=True)
    print(f"downloading {URL} ...")
    with urllib.request.urlopen(URL, timeout=60) as r:
        raw = r.read()
    data = json.loads(raw)                       # проверяем, что это правда JSON с классами
    if "Classes" not in data:
        print("unexpected file format", file=sys.stderr)
        return 1
    with open(OUT, "wb") as f:
        f.write(raw)
    print(f"saved {OUT}: {len(data['Classes'])} classes, {len(raw) / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
