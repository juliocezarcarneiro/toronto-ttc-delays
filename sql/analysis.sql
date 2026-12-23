-- TTC subway delays, January 2024 to November 2026
-- Each query starts with a "-- name:" line. src/03_analyze.py runs them in order
-- and saves each result to outputs/<name>.csv

-- name: delays
-- Base table. A delay is any incident that held a train for at least one minute.
CREATE OR REPLACE TABLE delays AS
SELECT *,
       year(date)                                          AS year,
       date_trunc('month', date)                           AS month,
       dayofweek(date) BETWEEN 1 AND 5                     AS is_weekday,
       CASE left(code, 1)
            WHEN 'S' THEN 'Security and passenger conduct'
            WHEN 'M' THEN 'Passenger medical and other'
            WHEN 'P' THEN 'Track, signals and power'
            WHEN 'E' THEN 'Train equipment'
            WHEN 'T' THEN 'Train operations'
            ELSE 'Other' END                               AS cause_group
FROM read_csv('data/clean/subway_delays.csv', header = true, quote = '"')
WHERE min_delay > 0
  AND line <> 'Line 3 Scarborough';   -- closed in July 2023, only stray records left

-- name: summary
SELECT count(*)                                  AS delays,
       sum(min_delay)                            AS delay_minutes,
       round(sum(min_delay) / 60.0)              AS delay_hours,
       round(avg(min_delay), 1)                  AS avg_minutes,
       min(date)                                 AS first_day,
       max(date)                                 AS last_day
FROM delays;

-- name: by_line
SELECT line,
       count(*)                                                    AS delays,
       sum(min_delay)                                              AS delay_minutes,
       round(100.0 * sum(min_delay) / sum(sum(min_delay)) OVER (), 1) AS share_pct,
       round(avg(min_delay), 1)                                    AS avg_minutes
FROM delays
GROUP BY line
ORDER BY delay_minutes DESC;

-- name: by_hour_weekday
-- Weekdays only, so rush hour is not diluted by weekends
SELECT hour,
       count(*)                                   AS delays,
       sum(min_delay)                             AS delay_minutes,
       round(sum(min_delay) / count(DISTINCT date), 1) AS minutes_per_day
FROM delays
WHERE is_weekday
GROUP BY hour
ORDER BY hour;

-- name: rush_share
SELECT round(100.0 * sum(min_delay) FILTER (WHERE hour BETWEEN 6 AND 9 OR hour BETWEEN 15 AND 18)
             / sum(min_delay), 1)                 AS rush_share_pct
FROM delays
WHERE is_weekday;

-- name: by_cause_group
SELECT cause_group,
       count(*)                                                    AS delays,
       sum(min_delay)                                              AS delay_minutes,
       round(100.0 * sum(min_delay) / sum(sum(min_delay)) OVER (), 1) AS share_pct,
       round(avg(min_delay), 1)                                    AS avg_minutes
FROM delays
GROUP BY cause_group
ORDER BY delay_minutes DESC;

-- name: top_codes
SELECT code,
       cause_group,
       count(*)                                                    AS delays,
       sum(min_delay)                                              AS delay_minutes,
       round(100.0 * sum(min_delay) / sum(sum(min_delay)) OVER (), 1) AS share_pct,
       round(avg(min_delay), 1)                                    AS avg_minutes
FROM delays
GROUP BY code, cause_group
ORDER BY delay_minutes DESC
LIMIT 15;

-- name: top_stations
-- Only named stations. Line wide entries, yards and stretches between stations are left out.
WITH s AS (
    SELECT station, line,
           count(*)       AS delays,
           sum(min_delay) AS delay_minutes
    FROM delays
    WHERE station IS NOT NULL
    GROUP BY station, line
)
SELECT station, line, delays, delay_minutes,
       rank() OVER (ORDER BY delay_minutes DESC) AS rank
FROM s
QUALIFY rank <= 10
ORDER BY rank;

-- name: terminal_share
SELECT round(100.0 * sum(min_delay) FILTER (WHERE station IN
             ('KIPLING','KENNEDY','FINCH','VAUGHAN MC','SHEPPARD-YONGE','DON MILLS'))
             / sum(min_delay), 1) AS terminal_share_pct,
       round(100.0 * 6 / count(DISTINCT station), 1) AS terminal_station_pct
FROM delays
WHERE station IS NOT NULL;

-- name: by_month
SELECT month,
       count(*)       AS delays,
       sum(min_delay) AS delay_minutes
FROM delays
GROUP BY month
ORDER BY month;

-- name: by_year_same_months
-- January to November in each year, so 2026 compares fairly
SELECT year,
       count(*)       AS delays,
       sum(min_delay) AS delay_minutes,
       round(avg(min_delay), 2) AS avg_minutes
FROM delays
WHERE month(date) <= 11
GROUP BY year
ORDER BY year;
