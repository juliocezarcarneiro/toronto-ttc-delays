"""Combine the raw TTC subway delay files into one clean table.

Output: data/clean/subway_delays.csv and data/clean/delay_codes.csv
"""
from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, CLEAN = ROOT / "data" / "raw", ROOT / "data" / "clean"
LINES = {"YU": "Line 1 Yonge University", "BD": "Line 2 Bloor Danforth",
         "SHP": "Line 4 Sheppard", "SRT": "Line 3 Scarborough"}


def snake(col: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(col).strip().lower()).strip("_")


def read_any(path: Path) -> pd.DataFrame:
    return pd.read_excel(path) if path.suffix == ".xlsx" else pd.read_csv(path)


def load_codes(files: list[Path]) -> pd.DataFrame:
    frames = []
    for f in files:
        df = read_any(f)
        df.columns = [snake(c) for c in df.columns]
        code_col = next(c for c in df.columns if "code" in c and "desc" not in c)
        desc_col = next(c for c in df.columns if "desc" in c)
        frames.append(df[[code_col, desc_col]].set_axis(["code", "description"], axis=1))
    codes = pd.concat(frames).dropna()
    codes["code"] = codes["code"].astype(str).str.strip().str.upper()
    codes["description"] = codes["description"].astype(str).str.strip()
    return codes.drop_duplicates("code")


ALIASES = {"BLOOR": "BLOOR-YONGE", "YONGE": "BLOOR-YONGE", "VMC": "VAUGHAN MC",
           "DUNDAS": "TMU", "EGLINTON WEST": "CEDARVALE", "SHEPPARD": "SHEPPARD-YONGE",
           "NORTH YORK CTR": "NORTH YORK CENTRE", "PIONEER VILLAGE": "PIONEER VILLAGE",
           "YORK UNIVERSITY": "YORK UNIVERSITY"}
NOT_A_STATION = (",", "SUBWA", "LINE", "YARD", "TRANSIT", "WYE", "CARHOUSE", "TO ", " - ")


def clean_station(raw: str) -> str | None:
    """Turn the free text station field into one name per station.

    Entries that describe a whole line, a yard or a stretch between stations return None.
    """
    s = re.sub(r"\s+", " ", str(raw).upper().strip())
    if any(word in s for word in NOT_A_STATION):
        return None
    s = re.sub(r"\s+(STATION|STATIO|STATI|STATN|STN|STA|ST\.)$", "", s)
    s = re.sub(r"\s+\(?(BD|YUS|YU|SHP|BLOOR|LINE \d)\)?$", "", s)
    s = re.sub(r"\s+(STATION|STATIO|STATI|STN)$", "", s)
    return ALIASES.get(s, s)


def clean_line(raw: str) -> str | None:
    s = str(raw).upper().replace(" ", "")
    if s in ("YU", "YUS", "Y", "1") or s.startswith("YU") and "BD" not in s:
        return LINES["YU"]
    if s in ("BD", "B/D", "2") or s.startswith("BD") and "YU" not in s:
        return LINES["BD"]
    if s.startswith("SHP") or s.startswith("SHEP") or s == "4":
        return LINES["SHP"]
    if s.startswith("SRT") or s == "3":
        return LINES["SRT"]
    return None  # shared or unclear entries such as YU/BD are dropped


def main() -> None:
    CLEAN.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in RAW.iterdir() if p.suffix in (".xlsx", ".csv"))
    code_files = [p for p in files if "code" in p.name.lower()]
    delay_files = [p for p in files if p not in code_files and "readme" not in p.name.lower()]

    frames = []
    for f in delay_files:
        df = read_any(f)
        df.columns = [snake(c) for c in df.columns]
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    before = len(df)

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    t = pd.to_datetime(df["time"].astype(str).str[:5], format="%H:%M", errors="coerce")
    df["hour"] = t.dt.hour
    df["min_delay"] = pd.to_numeric(df["min_delay"], errors="coerce")
    df["min_gap"] = pd.to_numeric(df["min_gap"], errors="coerce")
    df["line"] = df["line"].map(clean_line)
    df["station"] = df["station"].map(clean_station)
    df["code"] = df["code"].astype(str).str.strip().str.upper()

    df = df.dropna(subset=["date", "hour", "min_delay", "line"])
    df = df[(df["min_delay"] >= 0) & (df["min_delay"] <= 600)]
    df = df.drop_duplicates(subset=["date", "time", "station", "code", "min_delay", "line"])

    cols = ["date", "hour", "day", "station", "code", "min_delay", "min_gap", "bound", "line"]
    df[cols].to_csv(CLEAN / "subway_delays.csv", index=False)
    if code_files:
        load_codes(code_files).to_csv(CLEAN / "delay_codes.csv", index=False)

    print(f"rows in: {before:,}  rows kept: {len(df):,}")
    print(f"dates: {df['date'].min().date()} to {df['date'].max().date()}")


if __name__ == "__main__":
    main()
