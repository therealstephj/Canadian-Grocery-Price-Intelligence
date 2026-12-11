## Set up the local PostgreSQL database

Each team member can create their own local database from the repository's cleaned CSVs.

1. Create an empty PostgreSQL database named `Canadian_Grocery_Intelligence`.
2. From the repository root, install the dependency:
   `py -m pip install -r requirements-postgres.txt` (Windows) or
   `python3 -m pip install -r requirements-postgres.txt` (macOS/Linux).
3. Run:
   `py scripts/load_postgres.py` (Windows) or
   `python3 scripts/load_postgres.py` (macOS/Linux).
4. The script creates the schema, imports the cleaned CSVs, populates the dimensions and fact tables, and prints row counts.
5. Run `sql/verify_load.sql` in pgAdmin to inspect the results.

See [`docs/postgresql_setup.md`](docs/postgresql_setup.md) for requirements, connection options, validation details and troubleshooting.

Note: the 37 price records with blank prices are skipped because `fact_price.price` is `NOT NULL`. `fact_forecast` is created but remains empty until forecast output is loaded.
