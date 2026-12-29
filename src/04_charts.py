"""Draw the README charts from the SQL results in outputs/."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT, IMG = ROOT / "outputs", ROOT / "images"
# One accent colour for the point of each chart, grey for context
NAVY, GOLD, GREY, INK, MUTED = "#C3C9D1", "#1F4E79", "#D0D5DB", "#1F2328", "#6B7280"

plt.rcParams.update({
    "font.family": ["Inter", "DejaVu Sans"], "font.size": 11, "axes.edgecolor": GREY,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
    "axes.titleweight": "medium", "axes.titlesize": 16, "axes.titlecolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "figure.dpi": 200, "savefig.dpi": 300,
})


summary = pd.read_csv(OUT / "summary.csv").iloc[0]
FIRST, LAST = (pd.Timestamp(summary[c]).strftime("%b %Y") for c in ("first_day", "last_day"))


def finish(fig, ax, title, subtitle, name, source="City of Toronto Open Data, TTC Subway Delay Data"):
    ax.set_title(title, pad=30)
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, color=MUTED, fontsize=11)
    fig.text(0.01, 0.01, f"Source: {source}, {FIRST} to {LAST}",
             color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(IMG / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def hbar(df, label, value, colors, title, subtitle, name, fmt="{:,.0f} min", **kw):
    df = df.iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 0.55 * len(df) + 1.6))
    bars = ax.barh(df[label], df[value], color=colors[::-1], height=0.62)
    for b, v in zip(bars, df[value]):
        ax.text(b.get_width(), b.get_y() + b.get_height() / 2, "  " + fmt.format(v),
                va="center", color=INK, fontsize=10)
    ax.xaxis.set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=11, labelcolor=INK)
    ax.set_xlim(0, df[value].max() * 1.22)
    finish(fig, ax, title, subtitle, name, **kw)


def main():
    IMG.mkdir(exist_ok=True)

    # 1. Causes
    c = pd.read_csv(OUT / "by_cause_group.csv")
    people = c[c.cause_group.isin(["Passenger medical and other", "Security and passenger conduct"])].share_pct.sum()
    hbar(c, "cause_group", "share_pct",
         [GOLD if g in ("Passenger medical and other", "Security and passenger conduct") else NAVY for g in c.cause_group],
         f"{people:.0f}% of lost subway time starts with a passenger incident",
         f"Share of delay minutes by cause group. Broken trains are only {c.set_index('cause_group').share_pct['Train equipment']:.0f}%.",
         "1-causes.png", fmt="{:.1f}%")

    # 2. Lines
    l = pd.read_csv(OUT / "by_line.csv")
    hbar(l, "line", "delay_minutes", [GOLD, NAVY, NAVY],
         f"Line 1 takes {l.share_pct.iloc[0]:.0f}% of all delay minutes",
         f"Total delay minutes by line, {FIRST} to {LAST}", "2-lines.png")

    # 3. Hour of day
    h = pd.read_csv(OUT / "by_hour_weekday.csv").set_index("hour").reindex(range(24), fill_value=0)
    fig, ax = plt.subplots(figsize=(10, 4.8))
    colors = [GOLD if hr in (5, 6) else NAVY for hr in h.index]
    ax.bar(h.index, h.minutes_per_day, color=colors, width=0.75)
    ax.set_xticks(range(0, 24, 2), [f"{x}:00" for x in range(0, 24, 2)])
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}"))
    ax.set_ylabel("Minutes per weekday", color=MUTED)
    ax.yaxis.grid(True, color="#ECEEF1", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.annotate("Service start: over half is track,\nsignal and power problems",
                xy=(6.4, h.minutes_per_day[6] * 0.95), xytext=(7.4, h.minutes_per_day[6] * 0.91),
                color=INK, fontsize=10, arrowprops=dict(arrowstyle="-", color=MUTED))
    finish(fig, ax, "Weekday delays peak at 6 AM, not at rush hour",
           "Delay minutes on an average weekday, by the hour the delay started", "3-hours.png")

    # 4. Stations, by minutes
    s = pd.read_csv(OUT / "top_stations.csv")
    s["name"] = s.station.str.title().str.replace("Bloor-Yonge", "Bloor-Yonge") + "  (" + \
        s.line.str.extract(r"(Line \d)")[0] + ")"
    hot = ("KIPLING", "KENNEDY", "FINCH", "BLOOR-YONGE")
    hbar(s, "name", "delay_minutes", [GOLD if x in hot else NAVY for x in s.station],
         "Line ends and Bloor-Yonge fill five of the ten worst spots",
         "Delay minutes at the ten worst station and line pairs", "4-stations.png")

    # 5. Stations, by customers
    r = pd.read_csv(OUT / "station_riders.csv").head(10)
    r["name"] = r.station.str.title().replace({"Tmu": "TMU"}) + "  (" + r.line.str.extract(r"(Line \d)")[0] + ")"
    r["thousands"] = r.customers_held / 1000
    hbar(r, "name", "thousands", [GOLD if x in ("BLOOR-YONGE", "UNION") else NAVY for x in r.station],
         "Count the riders and Bloor-Yonge comes first, with Union third",
         "Estimated customers held by weekday delays, in thousands", "5-riders.png", fmt="{:,.0f}K",
         source="TTC Subway Delay Data and TTC Subway Ridership 2023-2024")

    # 6. Trend by line, same months of each year
    y = pd.read_csv(OUT / "line_trend.csv")
    y = y[~y.line.str.startswith("Line 4")]
    months = f"January to {pd.Timestamp(summary['last_day']).strftime('%B')}"
    fig, ax = plt.subplots(figsize=(10, 4.8))
    hours_top = y[y.year == y.year.min()].delay_minutes.max() / 60
    for (line, g), colour in zip(y.groupby("line"), (NAVY, GOLD)):
        hours = g.delay_minutes / 60
        ink = MUTED if colour == NAVY else GOLD
        ax.plot(g.year, hours, color=colour, linewidth=2.6, marker="o", markersize=6)
        above = hours.iloc[0] == hours_top   # the top line has its numbers above it, the other one below
        for x, v in zip(g.year, hours):
            ax.annotate(f"{v:,.0f}", (x, v), xytext=(0, 10 if above else -20), textcoords="offset points", ha="center", color=ink, fontsize=10)
        ax.annotate(line, (g.year.iloc[-1], hours.iloc[-1]), xytext=(26, 0 if above else -9), textcoords="offset points", color=ink, fontsize=11)
    ax.set_ylim(0, y.delay_minutes.max() / 60 * 1.15)
    ax.set_xlim(y.year.min() - 0.15, y.year.max() + 0.75)
    ax.set_xticks(sorted(y.year.unique()))
    ax.yaxis.set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="x", length=0)
    change = y[y.year == y.year.max()].set_index("line").change_pct
    finish(fig, ax, "Line 1 keeps improving. Line 2 got worse in 2026",
           f"Hours lost to delays, {months} of each year. In 2026: Line 1 {change.iloc[0]:+.0f}%, Line 2 {change.iloc[1]:+.0f}%",
           "6-trend.png")


if __name__ == "__main__":
    main()
