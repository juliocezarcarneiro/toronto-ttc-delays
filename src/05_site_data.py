"""Build docs/data.json for the delay explorer page from the SQL results in outputs/.

Run after 03_analyze.py. The page in docs/ reads this file, so rerun it whenever the
outputs change.
"""
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT, DOCS = ROOT / "outputs", ROOT / "docs"


def records(name: str) -> list[dict]:
    return pd.read_csv(OUT / f"{name}.csv").to_dict(orient="records")


def main() -> None:
    summary = records("summary")[0]
    data = {
        "summary": summary,
        "lines": records("by_line"),
        "stations": records("top_stations"),
        "hours": records("by_hour_weekday"),
        "months": [{**m, "month": str(m["month"])[:7]} for m in records("by_month")],
        "causes": records("by_cause_group"),
        "riders": records("station_riders")[:10],
        "trend": pd.read_csv(OUT / "line_trend.csv").astype(object).where(lambda d: d.notna(), None).to_dict(orient="records"),
    }
    DOCS.mkdir(exist_ok=True)
    (DOCS / "data.json").write_text(json.dumps(data, indent=1))
    print("wrote docs/data.json")


if __name__ == "__main__":
    main()
