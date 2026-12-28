"""Download the TTC Subway Delay Data from the City of Toronto Open Data portal.

Files land in data/raw/. If the portal can't be reached, download the files by hand
from the TTC Subway Delay Data page on open.toronto.ca and drop them in data/raw/.
"""
from pathlib import Path
import json
import urllib.request

PACKAGE = "ttc-subway-delay-data"
API = "https://ckan0.cf.opendata.inc.toronto.ca/api/3/action/package_show?id=" + PACKAGE
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
YEARS = ("2024", "2025", "2026", "2027", "code", "readme")   # the analysis starts in January 2024


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(API, timeout=60) as resp:
        package = json.load(resp)["result"]
    for res in package["resources"]:
        name = res["name"].lower()
        fmt = (res.get("format") or "").lower()
        if fmt not in ("xlsx", "csv") or not any(y in name for y in YEARS):
            continue
        target = RAW / f"{res['name']}.{fmt}"
        print("downloading", target.name)
        urllib.request.urlretrieve(res["url"], target)


if __name__ == "__main__":
    main()
