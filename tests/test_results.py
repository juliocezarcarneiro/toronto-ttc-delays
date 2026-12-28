"""Run after src/03_analyze.py: python -m pytest tests"""
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
OUT = ROOT / "outputs"
clean = __import__("02_clean")


def table(name):
    return pd.read_csv(OUT / f"{name}.csv")


def test_every_split_adds_up_to_the_same_minutes():
    total = table("summary").delay_minutes[0]
    for name in ("by_line", "by_cause_group", "by_month", "by_line_month"):
        assert table(name).delay_minutes.sum() == total, name


def test_hourly_average_counts_every_weekday():
    s, h = table("summary").iloc[0], table("by_hour_weekday")
    weekdays = len(pd.bdate_range(s.first_day, s.last_day))
    assert ((h.delay_minutes / weekdays).round(1) - h.minutes_per_day).abs().max() < 0.11


def test_station_names_are_merged_and_all_have_riders():
    assert clean.clean_station("DUNDAS STATION") == "TMU"
    assert clean.clean_station("BLOOR STATION") == clean.clean_station("YONGE BD STATION") == "BLOOR-YONGE"
    assert clean.clean_station("VMC STATION") == "VAUGHAN MC"
    assert clean.clean_station("DAVISVILLE YARD") is None
    usage = pd.read_csv(ROOT / "data" / "reference" / "station_usage_2023_2024.csv")
    assert len(usage) == len(table("station_riders")) == 74
