-- TTC subway delays, January 2024 onward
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
-- Weekdays only, so rush hour is not diluted by weekends.
-- The average divides by every weekday in the period, with or without a delay in that hour.
-- Some line has a delay every weekday, so counting the dates in the table counts them all.
SELECT hour,
       count(*)                                   AS delays,
       sum(min_delay)                             AS delay_minutes,
       round(sum(min_delay) / (SELECT count(DISTINCT date) FROM delays WHERE is_weekday), 1) AS minutes_per_day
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

-- name: station_usage
-- Customers on a typical weekday, by platform. TTC, Subway Ridership 2023-2024.
CREATE OR REPLACE TABLE station_usage AS
SELECT * FROM read_csv('data/reference/station_usage_2023_2024.csv', header = true);

-- name: station_riders
-- Minutes lost say nothing about how many people were there. This weighs each weekday delay by the
-- customers the station serves in an average minute of a 19.5 hour service day (1,170 minutes).
-- It is an estimate to rank stations: it does not know that some hours are busier than others.
WITH s AS (
    SELECT d.station, d.line, u.weekday_customers,
           count(*)         AS delays,
           sum(d.min_delay) AS delay_minutes
    FROM delays d
    JOIN station_usage u ON u.station = d.station AND u.line = d.line
    WHERE d.is_weekday
    GROUP BY d.station, d.line, u.weekday_customers
)
SELECT station, line, weekday_customers, delays, delay_minutes,
       round(delay_minutes * weekday_customers / 1170.0) AS customers_held,
       rank() OVER (ORDER BY delay_minutes * weekday_customers DESC) AS rank_by_customers,
       rank() OVER (ORDER BY delay_minutes DESC)                     AS rank_by_minutes
FROM s
ORDER BY rank_by_customers;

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
-- The same months of each year. The last month in the data sets the cut, so the latest year compares fairly
SELECT year,
       count(*)       AS delays,
       sum(min_delay) AS delay_minutes,
       round(avg(min_delay), 2) AS avg_minutes
FROM delays
WHERE month(date) <= (SELECT month(max(date)) FROM delays)
GROUP BY year
ORDER BY year;

-- name: by_line_month
-- Each month against the same month one year earlier, so winter is compared with winter
WITH m AS (
    SELECT line, year(date) AS year, month(date) AS month_number, sum(min_delay) AS delay_minutes
    FROM delays
    GROUP BY line, year(date), month(date)
)
SELECT m.line, m.year, m.month_number, m.delay_minutes,
       b.delay_minutes AS year_before,
       round(100.0 * (m.delay_minutes / b.delay_minutes - 1), 1) AS change_pct
FROM m
LEFT JOIN m b ON b.line = m.line AND b.month_number = m.month_number AND b.year = m.year - 1
ORDER BY m.line, m.year, m.month_number;

-- name: line_trend
-- The same months of each year, by line. The last month in the data sets the cut, so every year is compared fairly.
WITH cut AS (
    SELECT month(max(date)) AS last_month FROM delays
), y AS (
    SELECT line, year(date) AS year, count(*) AS delays, sum(min_delay) AS delay_minutes
    FROM delays, cut
    WHERE month(date) <= last_month
    GROUP BY line, year(date)
)
SELECT line, year, delays, delay_minutes,
       round(100.0 * (delay_minutes / lag(delay_minutes) OVER (PARTITION BY line ORDER BY year) - 1), 1) AS change_pct
FROM y
ORDER BY line, year;
