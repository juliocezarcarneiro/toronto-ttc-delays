"""Run every query in sql/analysis.sql with DuckDB and save the results to outputs/."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]


def run() -> dict:
    con = duckdb.connect()
    results = {}
    blocks = (ROOT / "sql" / "analysis.sql").read_text().split("-- name: ")[1:]
    for block in blocks:
        name, sql = block.split("\n", 1)
        name = name.strip()
        if sql.strip().upper().startswith(("CREATE", "--")) and "CREATE" in sql.upper():
            con.execute(sql.replace("data/clean", str(ROOT / "data" / "clean")))
            continue
        df = con.execute(sql).df()
        # sums of whole minutes and riders stay whole numbers, whatever version of DuckDB made them
        for column in ("delay_minutes", "delay_hours", "customers_held", "year_before"):
            if column in df:
                df[column] = df[column].astype("Int64")
        df.to_csv(ROOT / "outputs" / f"{name}.csv", index=False)
        results[name] = df
    return results


if __name__ == "__main__":
    (ROOT / "outputs").mkdir(exist_ok=True)
    for name, df in run().items():
        print(f"\n== {name}\n{df.to_string(index=False)}")
