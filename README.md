# Toronto Subway Delays: What to Fix First

Toronto's subway lost 3,418 hours to delays between January 2024 and November 2026. Most of it started with a passenger incident, not a broken train. Line 1 keeps improving, Line 2 got 19% worse in 2026, and counting riders puts Bloor-Yonge first by a wide margin.

<sub>SQL · DuckDB · Python · pandas · Matplotlib</sub>

[Open the delay explorer](https://juliocezarcarneiro.github.io/toronto-ttc-delays/) to pick a line, a station or an hour and see the time lost there.

---

## Business problem

The TTC publishes every subway delay: when it happened, where, on which line, what caused it and how many minutes it held the train. If the TTC had budget for one or two fixes, where would they win back the most time for riders?

> Where and when do subway delays cost riders the most time, and what should the TTC fix first?

- Which lines lose the most time?
- Which hours of the day are worst?
- Which causes and stations drive the lost minutes?
- Which stations hold the most riders?
- Is each line getting better or worse?

## Approach

1. Download the TTC Subway Delay Data from the City of Toronto Open Data portal with Python (`src/01_download.py`).
2. Clean the two files into one table with pandas (`src/02_clean.py`): standard column names, dates and hours, one name per station (for example VMC and Vaughan MC become one), one name per line, and duplicates removed. Rows that describe a whole line, a yard or a stretch between stations are kept for the totals but left out of the station ranking.
3. Analyze in SQL with DuckDB (`sql/analysis.sql`): delay minutes by line, weekday hour, cause and station, window functions for shares and ranks, and a fair year over year compare on the same months only. Station delays are also weighed by the customers each station serves. Results are saved to `outputs/`.
4. Chart the findings with Matplotlib (`src/04_charts.py`), each chart titled with its takeaway.

### Notes on the data

- A delay here is any incident that held a train for at least one minute. Incidents logged with zero minutes are left out of the totals.
- Cause groups come from the first letter of the TTC delay code: S for security and passenger conduct, M for passenger medical and other, P for track, signals and power, E for train equipment, T for train operations.
- Delay minutes measure how long the train was held, not how many riders were on it. A rush hour delay affects more people than a 6 AM one, so the morning finding is about reliability, not rider count.
- The rider ranking multiplies weekday delay minutes by the customers a station serves in an average minute, from the TTC's [Subway Ridership 2023-2024](https://pw.ttc.ca/-/media/Project/TTC/DevProto/Documents/Home/Transparency-and-accountability/Subway-Ridership-20232024.pdf). It is an estimate to rank stations. It treats every hour of the day alike and counts only people using that station, not those riding through it.
- Hourly averages divide by all 761 weekdays in the period, including the ones with no delay in that hour.
- Line 3 Scarborough closed in July 2023 and is left out.

<details>
<summary>Top delay codes</summary>

| Code | Cause | Delays | Minutes | Avg minutes |
|---|---|---:|---:|---:|
| SUDP | Disorderly passenger | 3,393 | 21,970 | 6.5 |
| MUIR | Ill or injured passenger on train | 2,030 | 14,207 | 7.0 |
| SUO | Passenger, other | 1,439 | 12,987 | 9.0 |
| SUUT | Person at track level | 1,012 | 12,948 | 12.8 |
| PUOPO | Train door monitoring | 2,095 | 11,054 | 5.3 |
| MUI | Ill or injured passenger, transported | 979 | 10,953 | 11.2 |
| MUPAA | Passenger alarm, no problem found | 2,353 | 9,652 | 4.1 |
| MUPR1 | Priority One, train in contact with a person | 72 | 5,734 | 79.6 |

Full results are in `outputs/top_codes.csv`. Code names follow the TTC delay code list published with the dataset.

</details>

## Key findings

| Finding | Number | What it means |
|---|---:|---|
| Time lost to delays | 3,418 hours | 27,423 delays of one minute or more in 35 months |
| Passenger incidents | 64% of minutes | Medical calls, disorderly passengers and people at track level cost far more than equipment |
| Train equipment | 8% of minutes | Broken trains are a small part of the problem |
| Line 1 Yonge University | 55% of minutes | The busiest line takes more than half of all lost time |
| Worst weekday hour | 6 AM, 14 minutes a day | Service start loses more time than the evening rush, 13 minutes at 5 PM |
| Service start causes | 55% track, signals and power | Mornings are hurt by infrastructure, the rest of the day by passenger incidents |
| Top three causes | 24% of minutes | Disorderly passengers, ill passengers on trains and other passenger issues |
| Most riders held | Bloor-Yonge, both platforms | A fifth of all riders held at stations. St George and Union come next, and neither makes the top ten by minutes |
| Line 1, Jan to Nov 2026 | Down 10%, after 8% in 2025 | Two years of steady progress |
| Line 2, Jan to Nov 2026 | Up 19% | More ill passengers and more equipment trouble. The total looks flat because Line 1 hides it |
| Whole subway, Jan to Nov | 2026 down 4% vs 2024 | More incidents, but each one is cleared faster (7.1 vs 7.7 minutes) |

### The story in charts

![64% of lost subway time starts with a passenger incident](images/1-causes.png)

![Line 1 keeps improving. Line 2 got worse in 2026](images/6-trend.png)

![Count the riders and Bloor-Yonge comes first, with Union third](images/5-riders.png)

![Weekday delays peak at 6 AM, not at rush hour](images/3-hours.png)

<details>
<summary>By line and by station minutes</summary>

![Line 1 takes 55% of all delay minutes](images/2-lines.png)

![Line ends and Bloor-Yonge fill five of the ten worst spots](images/4-stations.png)

</details>

### Recommendations

| Priority | Action | Why |
|---|---|---|
| High | Put more station staff and paramedic support at Bloor-Yonge first, then St George, Union, Finch and Eglinton | Passenger incidents are 64% of lost time, and these stations hold the most riders |
| High | Find out what changed on Line 2 in 2026 | It lost 19% more time than in the same months of 2025, while Line 1 lost 10% less |
| High | Fix the service start: tighter handover from overnight track work and earlier signal checks | 5 to 7 AM on weekdays is the worst window, and over half of it is track, signals and power |
| Medium | Keep cutting the time to clear each incident | It fell from 7.7 to 7.1 minutes, and that is what brought 2026 down |
| Low | Track people at track level as its own metric | Rare, but each one holds trains for almost 13 minutes |

## How to run

```bash
pip install -r requirements.txt
python src/01_download.py    # or download the files by hand into data/raw/
python src/02_clean.py
python src/03_analyze.py
python src/04_charts.py
python src/05_site_data.py   # data for the explorer page in docs/
python -m pytest tests       # totals, weekday averages and station names
```

A GitHub job runs this every month and updates `outputs/` and the explorer page. The findings and charts on this page stay as written, for January 2024 to November 2026.

The raw files are not in this repo. They are on the [TTC Subway Delay Data](https://open.toronto.ca/dataset/ttc-subway-delay-data/) page of the City of Toronto Open Data portal. This analysis uses the 2024 file and the file covering 2025 onward, through November 30, 2026.

## Folder structure

```text
toronto-ttc-delays/
├── src/
│   ├── 01_download.py     # fetch the files from the open data portal
│   ├── 02_clean.py        # combine, clean and standardize
│   ├── 03_analyze.py      # run the SQL in DuckDB, save results
│   ├── 04_charts.py       # README charts
│   └── 05_site_data.py    # data for the explorer page
├── sql/analysis.sql       # every question, answered in SQL
├── data/                  # raw and clean data (not committed), station usage
├── outputs/               # SQL results (CSV)
├── tests/                 # three checks on the results
├── .github/workflows/     # monthly update
├── docs/                  # delay explorer page (GitHub Pages)
├── index.html             # sends the Pages address to docs/
└── images/                # charts for this README
```

## Contact

Julio Carneiro · Data Analyst · Toronto, ON
[LinkedIn](https://www.linkedin.com/in/juliocezarcarneiro/) · [Portfolio](https://github.com/juliocezarcarneiro) · [Email](mailto:juliocezarcarneiro@outlook.com)
