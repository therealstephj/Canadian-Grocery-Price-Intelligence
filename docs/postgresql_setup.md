# PostgreSQL database setup — Canadian Grocery Price Intelligence

This guide lets each team member create and populate their own local PostgreSQL database from the project's cleaned CSV files. No shared database or manual row-by-row entry is required.

## What the loader does

The loader:

1. Creates the project's tables and indexes using `sql/schema.sql`.
2. Reads `data/clean/prices\_clean.csv` and `data/clean/cpi\_clean.csv`.
3. Loads the CSV data into temporary staging tables.
4. Checks the source columns, dates, geography mappings, product mappings and duplicate records.
5. Populates `dim\_date`, `dim\_geography` and `dim\_product`.
6. Populates `fact\_price` and `fact\_cpi` using the generated dimension keys.
7. Prints final row counts.

`fact\_forecast` is created by the schema but is not populated by these two CSVs. Forecast results must be loaded separately when that dataset is available.

## Repository files

```text
repository/
├── data/
│   └── clean/
│       ├── prices\_clean.csv
│       └── cpi\_clean.csv
├── scripts/
│   └── load\_postgres.py
├── sql/
│   ├── schema.sql
│   └── verify\_load.sql
└── requirements-postgres.txt
```

Keep the two cleaned CSV files in `data/clean/` and preserve their agreed column names.

## Requirements

* PostgreSQL installed and running locally.
* Python.
* The repository cloned to your computer.
* A PostgreSQL user with permission to create tables in the target database.

## One-time setup

### 1\. Create an empty database

In pgAdmin:

1. Connect to your PostgreSQL server.
2. Right-click **Databases**.
3. Select **Create → Database**.
4. Name it `Canadian\_Grocery\_Intelligence`.
5. Save.

Do not create the tables manually. The loader runs `sql/schema.sql`.

### 2\. Open a terminal in the repository root

The repository root is the folder containing `data`, `sql` and `scripts`.

### 3\. Install the Python dependency

Windows:

```powershell
py -m pip install -r requirements-postgres.txt
```

macOS/Linux:

```bash
python3 -m pip install -r requirements-postgres.txt
```

### 4\. Run the loader

Windows:

```powershell
py scripts/load\_postgres.py
```

macOS/Linux:

```bash
python3 scripts/load\_postgres.py
```

The script connects to `localhost:5432`, database `Canadian\_Grocery\_Intelligence`, user `postgres` by default. It will prompt for the PostgreSQL password if `PGPASSWORD` is not set.

If your connection details differ, provide them as arguments:

```bash
python scripts/load\_postgres.py --host localhost --port 5432 --database Canadian\_Grocery\_Intelligence --user postgres
```

You can also supply CSV paths if your files are stored elsewhere:

```bash
python scripts/load\_postgres.py --prices "yourpath/prices\_clean.csv" --cpi "yourpath/cpi\_clean.csv"
```

Avoid putting a database password directly in a command or committing it to Git. If using environment variables, set `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, and optionally `PGPASSWORD` in your local terminal/session.

## Verify the database

After the loader reports success:

1. Open pgAdmin.
2. Select `Canadian\_Grocery\_Intelligence`.
3. Open **Tools → Query Tool** (or right-click the database and choose **Query Tool**).
4. Open and execute `sql/verify\_load.sql`.

You can also check the tables in the Browser tree:

`Databases → Canadian\_Grocery\_Intelligence → Schemas → public → Tables`

Expected tables:

* `dim\_date`
* `dim\_geography`
* `dim\_product`
* `fact\_price`
* `fact\_cpi`
* `fact\_forecast`

The two fact tables should contain the cleaned price and CPI observations. The forecast fact table will be empty until forecast data is loaded.

## Important data-handling note

The supplied price CSV contains 37 records where `price` is blank. The schema defines `fact\_price.price` as `NOT NULL`, so these records cannot be inserted into `fact\_price`. The loader intentionally skips those 37 records and reports the skipped count. It does not replace missing prices with zero or estimate them.

The loader rejects duplicate fact-table grain records and inconsistent province/code or product/unit/category mappings rather than silently choosing one.

## Re-running the loader

The loader uses `ON CONFLICT DO NOTHING` for dimension and fact inserts. It can be run again against the same database without duplicating existing rows. It does not delete existing records.

If the clean CSVs have been replaced with a materially different dataset and you need a completely fresh load, the simplest approach is to create a new empty database and run the loader there. Do not manually truncate individual dimension tables because the fact tables reference them with foreign keys.

## Troubleshooting

### `connection refused` / could not connect

* Confirm the PostgreSQL service is running.
* Check the host and port (usually `localhost` and `5432`).
* Confirm the database name and username.

### `password authentication failed`

* Check the PostgreSQL password for the selected user.
* Run the script again and enter the correct password when prompted.

### CSV file not found

* Confirm both CSVs are in `data/clean/`.
* Confirm their names are exactly `prices\_clean.csv` and `cpi\_clean.csv`, or pass the correct paths with `--prices` and `--cpi`.

### Unexpected columns

The loader expects these exact CSV headers and order:

Price CSV:

```text
date,province,province\_code,product,category,unit,price
```

CPI CSV:

```text
date,province,province\_code,cpi\_group,cpi\_value
```

Do not rename shared-schema columns without team agreement.

### Duplicate or mapping validation error

The loader has stopped because the input data conflicts with the database's expected grain or dimension keys. Review the clean CSVs and resolve the issue with the data-cleaning owner before loading.

### `permission denied`

Use a PostgreSQL role that has permission to create tables and insert rows in the target database, or ask the database administrator to grant those permissions.

## Data flow at a glance

```text
prices\_clean.csv ─┐
                  ├─> temporary staging tables
cpi\_clean.csv ────┘             |
                                v
                         dimension tables
                                |
                                v
                          fact\_price
                           fact\_cpi
```

Each team member runs this process locally. The repository contains the shared schema, loader and source CSVs; each person's PostgreSQL database remains on their own computer.

