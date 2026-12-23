![Toronto Subway Delays](assets/banner.svg)

# Toronto Subway Delays: What to Fix First

**Toronto's subway lost 3,418 hours to delays between January 2024 and November 2026. Most of that time was lost to passenger incidents, not broken trains, and the worst hour of the weekday is 6 AM, not rush hour.**

![SQL](https://img.shields.io/badge/SQL-1F4E79?style=flat-square&logo=postgresql&logoColor=white) ![DuckDB](https://img.shields.io/badge/DuckDB-1F4E79?style=flat-square&logo=duckdb&logoColor=white) ![Python](https://img.shields.io/badge/Python-1F4E79?style=flat-square&logo=python&logoColor=white) ![pandas](https://img.shields.io/badge/pandas-1F4E79?style=flat-square&logo=pandas&logoColor=white) ![Matplotlib](https://img.shields.io/badge/Matplotlib-1F4E79?style=flat-square&logoColor=white)

![64% of lost subway time starts with a passenger incident](images/1-causes.png)

---

## Business problem

The TTC publishes every subway delay: when it happened, where, on which line, what caused it and how many minutes it held the train. If the TTC had budget for one or two fixes, where would they win back the most time for riders?

> **Where and when do subway delays cost riders the most time, and what should the TTC fix first?**

- Which lines lose the most time?
- Which hours of the day are worst?
- Which causes and stations drive the lost minutes?

## The answer

| Finding | Number | What it means |
|---|---:|---|
| Time lost to delays | 3,418 hours | 27,423 delays of one minute or more in 35 months |
| Passenger incidents | 64% of minutes | Medical calls, disorderly passengers and people at track level cost far more than equipment |
| Train equipment | 8% of minutes | Broken trains are a small part of the problem |
| Line 1 Yonge University | 55% of minutes | The busiest line takes more than half of all lost time |
| Worst weekday hour | 6 AM | Service start loses more time than either rush hour |
| Service start causes | 55% track, signals and power | Mornings are hurt by infrastructure, the rest of the day by passenger incidents |
| Top three causes | 24% of minutes | Disorderly passengers, ill passengers on trains and other passenger issues |
| Year over year, Jan to Nov | 2026 down 4% vs 2024 | More incidents in 2026, but each one is cleared faster (7.1 vs 7.7 minutes) |

### The story in four charts

![64% of lost subway time starts with a passenger incident](images/1-causes.png)

![Line 1 takes 55% of all delay minutes](images/2-lines.png)

![Weekday delays peak at 6 AM, not at rush hour](images/3-hours.png)

![Line ends and Bloor-Yonge fill five of the ten worst spots](images/4-stations.png)

### Recommendations

| Priority | Action | Why |
|---|---|---|
| High | Put more station staff and paramedic support on Line 1, starting at Bloor-Yonge, Eglinton and Finch | Passenger incidents are 64% of lost time and Line 1 is 55% of it |
| High | Fix the service start: tighter handover from overnight track work and earlier signal checks | 5 to 7 AM on weekdays is the worst window, and over half of it is track, signals and power |
| Medium | Focus on the line ends, starting with Kipling, Kennedy and Finch | The six line end stations take 14% of station delay minutes, out of about 70 stations |
| Medium | Keep cutting the time to clear each incident | It already fell from 7.7 to 7.1 minutes, and that is what brought 2026 down |
| Low | Track people at track level as its own metric | Rare, but each one holds trains for almost 13 minutes |

## Approach

1. **Download** the TTC Subway Delay Data from the City of Toronto Open Data portal with Python (`src/01_download.py`).
2. **Clean** the two files into one table with pandas (`src/02_clean.py`): standard column names, dates and hours, one name per station (for example VMC and Vaughan MC become one), one name per line, and duplicates removed. Rows that describe a whole line, a yard or a stretch between stations are kept for the totals but left out of the station ranking.
3. **Analyze in SQL** with DuckDB (`sql/analysis.sql`): delay minutes by line, weekday hour, cause and station, window functions for shares and ranks, and a fair year over year compare on January to November only. Results are saved to `outputs/`.
4. **Chart** the findings with Matplotlib (`src/04_charts.py`), each chart titled with its takeaway.

### Notes on the data

- A delay here is any incident that held a train for at least one minute. Incidents logged with zero minutes are left out of the totals.
- Cause groups come from the first letter of the TTC delay code: S for security and passenger conduct, M for passenger medical and other, P for track, signals and power, E for train equipment, T for train operations.
- Delay minutes measure how long the train was held, not how many riders were on it. A rush hour delay affects more people than a 6 AM one, so the morning finding is about reliability, not rider count.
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

## How to run

```bash
pip install -r requirements.txt
python src/01_download.py    # or download the files by hand into data/raw/
python src/02_clean.py
python src/03_analyze.py
python src/04_charts.py
```

The raw files are not in this repo. They are on the [TTC Subway Delay Data](https://open.toronto.ca/dataset/ttc-subway-delay-data/) page of the City of Toronto Open Data portal. This analysis uses the 2024 file and the file covering 2025 onward, through November 30, 2026.

## Folder structure

```text
toronto-ttc-delays/
├── src/
│   ├── 01_download.py     # fetch the files from the open data portal
│   ├── 02_clean.py        # combine, clean and standardize
│   ├── 03_analyze.py      # run the SQL in DuckDB, save results
│   └── 04_charts.py       # README charts
├── sql/analysis.sql       # every question, answered in SQL
├── data/                  # raw and clean data (not committed)
├── outputs/               # SQL results (CSV)
├── images/                # charts for this README
└── assets/                # banner
```

## Contact

**Julio Carneiro** · Data Analyst · Toronto, ON
[LinkedIn](https://www.linkedin.com/in/juliocezarcarneiro/) · [Portfolio](https://github.com/juliocezarcarneiro) · [Email](mailto:juliocezarcarneiro@outlook.com)
