#!/usr/bin/env python3
"""
Load the Canadian Grocery Price Intelligence clean CSV files into PostgreSQL.

Run from the repository root:
    python scripts/load_postgres.py

The script:
  1. Creates the schema from sql/schema.sql if it does not already exist.
  2. Loads the two clean CSVs into temporary staging tables.
  3. Validates the source data and dimension mappings.
  4. Populates dimensions, then fact_price and fact_cpi.
  5. Prints row counts and reports missing price rows skipped.

It does not populate fact_forecast; forecast results are a separate deliverable.
"""

from __future__ import annotations

import argparse
import csv
import getpass
import os
import sys
from pathlib import Path

import psycopg2
from psycopg2 import sql


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_FILE = ROOT / "sql" / "schema.sql"
DEFAULT_PRICES = ROOT / "data" / "clean" / "prices_clean.csv"
DEFAULT_CPI = ROOT / "data" / "clean" / "cpi_clean.csv"

PRICE_COLUMNS = ["date", "province", "province_code", "product", "category", "unit", "price"]
CPI_COLUMNS = ["date", "province", "province_code", "cpi_group", "cpi_value"]


def read_connection_args():
    parser = argparse.ArgumentParser(description="Load clean grocery and CPI CSVs into PostgreSQL.")
    parser.add_argument("--host", default=os.getenv("PGHOST", "localhost"))
    parser.add_argument("--port", default=os.getenv("PGPORT", "5432"))
    parser.add_argument("--database", default=os.getenv("PGDATABASE", "Canadian_Grocery_Intelligence"))
    parser.add_argument("--user", default=os.getenv("PGUSER", "postgres"))
    parser.add_argument("--prices", type=Path, default=DEFAULT_PRICES)
    parser.add_argument("--cpi", type=Path, default=DEFAULT_CPI)
    return parser.parse_args()


def check_headers(path: Path, expected: list[str]) -> None:
    if not path.is_file():
        raise FileNotFoundError(
            f"Could not find {path}\n"
            "Place the clean CSV files in data/clean/, or supply --prices and --cpi."
        )
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle)
        actual = next(reader, [])
    if actual != expected:
        raise ValueError(
            f"Unexpected columns in {path.name}.\n"
            f"Expected: {expected}\n"
            f"Found:    {actual}\n"
            "The loader expects the agreed clean CSV column names and order."
        )


def copy_csv(cursor, table_name: str, path: Path, columns: list[str]) -> None:
    column_sql = sql.SQL(", ").join(map(sql.Identifier, columns))

    # Explicitly reference PostgreSQL's temporary-table schema.
    table_sql = sql.Identifier("pg_temp", table_name)

    copy_stmt = sql.SQL(
        "COPY {} ({}) FROM STDIN WITH "
        "(FORMAT CSV, HEADER TRUE, NULL '', ENCODING 'UTF8')"
    ).format(table_sql, column_sql)

    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        cursor.copy_expert(copy_stmt.as_string(cursor), handle)


def scalar(cursor, query: str):
    cursor.execute(query)
    return cursor.fetchone()[0]


def validate_staging(cursor) -> int:
    # Date values must be month-start dates, matching the dim_date contract.
    bad_dates = scalar(cursor, """
        SELECT
          (SELECT COUNT(*) FROM stg_prices WHERE date IS NULL OR EXTRACT(DAY FROM date) <> 1)
        + (SELECT COUNT(*) FROM stg_cpi WHERE date IS NULL OR EXTRACT(DAY FROM date) <> 1)
    """)
    if bad_dates:
        raise ValueError(f"Found {bad_dates} null or non-first-of-month dates.")

    # Required descriptive columns must be present.
    bad_required = scalar(cursor, """
        SELECT
          (SELECT COUNT(*) FROM stg_prices
           WHERE province IS NULL OR province_code IS NULL OR product IS NULL
             OR category IS NULL OR unit IS NULL)
        + (SELECT COUNT(*) FROM stg_cpi
           WHERE province IS NULL OR province_code IS NULL OR cpi_group IS NULL)
    """)
    if bad_required:
        raise ValueError(f"Found {bad_required} rows with missing required descriptive fields.")

    # Province name/code must be one-to-one across both files.
    mapping_conflicts = scalar(cursor, """
        WITH all_geo AS (
            SELECT province, province_code FROM stg_prices
            UNION
            SELECT province, province_code FROM stg_cpi
        ),
        bad_names AS (
            SELECT province FROM all_geo GROUP BY province HAVING COUNT(DISTINCT province_code) > 1
        ),
        bad_codes AS (
            SELECT province_code FROM all_geo GROUP BY province_code HAVING COUNT(DISTINCT province) > 1
        )
        SELECT (SELECT COUNT(*) FROM bad_names) + (SELECT COUNT(*) FROM bad_codes)
    """)
    if mapping_conflicts:
        raise ValueError("Province/province_code mappings are inconsistent between the CSVs.")

    # The schema's product natural key is (product, unit), so category must be stable too.
    product_conflicts = scalar(cursor, """
        SELECT COUNT(*) FROM (
            SELECT product, unit
            FROM stg_prices
            GROUP BY product, unit
            HAVING COUNT(DISTINCT category) > 1
        ) conflicts
    """)
    if product_conflicts:
        raise ValueError(
            "A product/unit combination has more than one category. "
            "This conflicts with the dim_product key design."
        )

    duplicate_prices = scalar(cursor, """
        SELECT COUNT(*) FROM (
            SELECT date, province, province_code, product, category, unit
            FROM stg_prices
            GROUP BY date, province, province_code, product, category, unit
            HAVING COUNT(*) > 1
        ) d
    """)
    duplicate_cpi = scalar(cursor, """
        SELECT COUNT(*) FROM (
            SELECT date, province, province_code, cpi_group
            FROM stg_cpi
            GROUP BY date, province, province_code, cpi_group
            HAVING COUNT(*) > 1
        ) d
    """)
    if duplicate_prices or duplicate_cpi:
        raise ValueError(
            f"Duplicate source grain detected: {duplicate_prices} price duplicates; "
            f"{duplicate_cpi} CPI duplicates. Resolve these before loading."
        )

    negative_values = scalar(cursor, """
        SELECT
          (SELECT COUNT(*) FROM stg_prices WHERE price < 0)
        + (SELECT COUNT(*) FROM stg_cpi WHERE cpi_value < 0)
    """)
    if negative_values:
        raise ValueError(f"Found {negative_values} negative price/CPI values.")

    # Return count of price records that cannot enter fact_price because price is NULL.
    return scalar(cursor, "SELECT COUNT(*) FROM stg_prices WHERE price IS NULL")


def main() -> int:
    args = read_connection_args()
    check_headers(args.prices, PRICE_COLUMNS)
    check_headers(args.cpi, CPI_COLUMNS)

    if not SCHEMA_FILE.is_file():
        raise FileNotFoundError(f"Schema file not found: {SCHEMA_FILE}")

    print(f"Connecting to database '{args.database}' at {args.host}:{args.port}...")
    conn = psycopg2.connect(
        host=args.host,
        port=args.port,
        dbname=args.database,
        user=args.user,
        password=os.getenv("PGPASSWORD") or getpass.getpass("PostgreSQL password: "),
    )
    conn.autocommit = False

    try:
        with conn.cursor() as cur:
            # Schema file includes its own BEGIN/COMMIT. Execute the complete DDL.
            cur.execute(SCHEMA_FILE.read_text(encoding="utf-8"))

            cur.execute("""
                CREATE TEMP TABLE stg_prices (
                    date DATE,
                    province VARCHAR(100),
                    province_code CHAR(2),
                    product VARCHAR(255),
                    category VARCHAR(100),
                    unit VARCHAR(100),
                    price NUMERIC(12,2)
                )
            """)
            cur.execute("""
                CREATE TEMP TABLE stg_cpi (
                    date DATE,
                    province VARCHAR(100),
                    province_code CHAR(2),
                    cpi_group VARCHAR(150),
                    cpi_value NUMERIC(12,2)
                )
            """)

            print("Copying CSV files into temporary staging tables...")
            copy_csv(cur, "stg_prices", args.prices, PRICE_COLUMNS)
            copy_csv(cur, "stg_cpi", args.cpi, CPI_COLUMNS)

            price_stage_count = scalar(cur, "SELECT COUNT(*) FROM stg_prices")
            cpi_stage_count = scalar(cur, "SELECT COUNT(*) FROM stg_cpi")
            null_price_count = validate_staging(cur)

            # Populate dimensions before facts.
            cur.execute("""
                INSERT INTO dim_date (date, year, month, quarter)
                SELECT dates.date,
                       EXTRACT(YEAR FROM dates.date)::SMALLINT,
                       EXTRACT(MONTH FROM dates.date)::SMALLINT,
                       EXTRACT(QUARTER FROM dates.date)::SMALLINT
                FROM (
                    SELECT date FROM stg_prices
                    UNION
                    SELECT date FROM stg_cpi
                ) dates
                ON CONFLICT (date) DO NOTHING
            """)

            cur.execute("""
                INSERT INTO dim_geography (province, province_code)
                SELECT geo.province, geo.province_code
                FROM (
                    SELECT province, province_code FROM stg_prices
                    UNION
                    SELECT province, province_code FROM stg_cpi
                ) geo
                ON CONFLICT DO NOTHING
            """)

            cur.execute("""
                INSERT INTO dim_product (product, category, unit)
                SELECT DISTINCT product, category, unit
                FROM stg_prices
                ON CONFLICT (product, unit) DO NOTHING
            """)

            # A NULL price is intentionally excluded because fact_price.price is NOT NULL.
            cur.execute("""
                INSERT INTO fact_price (date_key, geography_key, product_key, price)
                SELECT d.date_key, g.geography_key, p.product_key, s.price
                FROM stg_prices s
                JOIN dim_date d ON d.date = s.date
                JOIN dim_geography g
                  ON g.province = s.province AND g.province_code = s.province_code
                JOIN dim_product p
                  ON p.product = s.product AND p.unit = s.unit AND p.category = s.category
                WHERE s.price IS NOT NULL
                ON CONFLICT (date_key, geography_key, product_key) DO NOTHING
            """)

            cur.execute("""
                INSERT INTO fact_cpi (date_key, geography_key, cpi_group, cpi_value)
                SELECT d.date_key, g.geography_key, s.cpi_group, s.cpi_value
                FROM stg_cpi s
                JOIN dim_date d ON d.date = s.date
                JOIN dim_geography g
                  ON g.province = s.province AND g.province_code = s.province_code
                ON CONFLICT (date_key, geography_key, cpi_group) DO NOTHING
            """)

            # Confirm every non-null source observation found its dimension keys.
            unmatched_prices = scalar(cur, """
                SELECT COUNT(*) FROM stg_prices s
                LEFT JOIN dim_date d ON d.date = s.date
                LEFT JOIN dim_geography g
                  ON g.province = s.province AND g.province_code = s.province_code
                LEFT JOIN dim_product p
                  ON p.product = s.product AND p.unit = s.unit AND p.category = s.category
                WHERE s.price IS NOT NULL
                  AND (d.date_key IS NULL OR g.geography_key IS NULL OR p.product_key IS NULL)
            """)
            unmatched_cpi = scalar(cur, """
                SELECT COUNT(*) FROM stg_cpi s
                LEFT JOIN dim_date d ON d.date = s.date
                LEFT JOIN dim_geography g
                  ON g.province = s.province AND g.province_code = s.province_code
                WHERE d.date_key IS NULL OR g.geography_key IS NULL
            """)
            if unmatched_prices or unmatched_cpi:
                raise ValueError(
                    f"Unmatched source rows: {unmatched_prices} prices; {unmatched_cpi} CPI. "
                    "The transaction will be rolled back."
                )

            counts = {}
            for table in ("dim_date", "dim_geography", "dim_product", "fact_price", "fact_cpi", "fact_forecast"):
                counts[table] = scalar(cur, f"SELECT COUNT(*) FROM {table}")

        conn.commit()

        print("\nLoad completed successfully.")
        print(f"Staging price rows: {price_stage_count:,}")
        print(f"Staging CPI rows:   {cpi_stage_count:,}")
        print(f"Price rows skipped because price is NULL: {null_price_count:,}")
        print("\nFinal table row counts:")
        for table, count in counts.items():
            print(f"  {table:<18} {count:>10,}")
        print("\nNote: fact_forecast is created but remains empty until forecast output is loaded.")
        return 0

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        print("No partial data load was committed. Fix the issue and run the loader again.", file=sys.stderr)
        raise SystemExit(1)
