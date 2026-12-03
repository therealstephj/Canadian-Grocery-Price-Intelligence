# Canadian Grocery Price Intelligence

A five-person data analytics portfolio project. We use Statistics Canada data to answer one question: what happened to grocery prices in Canada, where did it hit hardest, and where are staple prices heading next?

## Business questions

1. Which grocery items have risen most since 2019, and which ones in the last 12 months?
2. Has food inflation outpaced overall inflation, and has it slowed down?
3. Which provinces were hit hardest?
4. Has the price of groceries risen faster than the price of eating out?
5. Where are staple prices likely heading next year?

Full detail and the KPI behind each question: [docs/business_questions.md](docs/business_questions.md)

## Data

Both tables are from Statistics Canada (Open Government Licence - Canada):

- Monthly average retail prices for selected products, table 18-10-0245-01
- Consumer Price Index, monthly, table 18-10-0004-01 (all-items, food, food from stores, food from restaurants, by province)

See [docs/data_dictionary.md](docs/data_dictionary.md) for columns, source log and known limitations.

## Team and roles

| Role | Stage | Owner |
|---|---|---|
| Project Lead and Data Sourcing | 1 | Stephanie |
| Data Cleaning and EDA | 2 | Haritha |
| SQL and Data Modelling | 3 | Jay |
| Power BI Dashboard | 4a | Danny |
| Forecasting and ML | 4b | Samir |

## Repo structure

```
data/raw        untouched downloads from StatCan (never edit these by hand)
data/clean      cleaned CSVs from the EDA role
notebooks/      EDA and forecasting notebooks
sql/            schema, reusable queries, KPI views
dashboard/      Power BI file, screenshots, dashboard guide
models/         forecasting code and saved results
docs/           business questions, data dictionary, schema, board cards
scripts/        helper scripts (data fetch, issue creation)
```

## Getting started

```bash
git clone https://github.com/therealstephj/Canadian-Grocery-Price-Intelligence.git
cd Canadian-Grocery-Price-Intelligence
python scripts/fetch_statcan.py
```

How we work (branches, pull requests, reviews): [CONTRIBUTING.md](CONTRIBUTING.md)

## Results

Filled in at the end of week 6: recommendations, dashboard screenshots, forecast results.

### Where are staple prices heading? (question 5)

We forecast the 8 agreed staples 12 months ahead (Oct 2026 to Sep 2027) for Canada and the 10 provinces, 87 price series in all. Three models were compared on the same three past test years. Each model was trained only on data from before its test year.

| Test year | Seasonal naive (same month last year) | SARIMA | Gradient boosting |
|---|---:|---:|---:|
| Oct 2023 to Sep 2024 | 5.2% | 6.3% | **5.0%** |
| Oct 2024 to Sep 2025 | 6.8% | **4.2%** | 4.3% |
| Oct 2025 to Sep 2026 | 6.9% | 5.0% | **4.0%** |

*Average forecast error (MAPE) across the 87 series. Lower is better.*

**Gradient boosting is the headline forecast.** It was the most consistent model, staying between 4% and 5% error every year, including the year after the 2022 to 2023 inflation peak. In that year SARIMA kept projecting increases and did worse than the simple baseline.

**Canada, Sep 2027 forecast (gradient boosting):**

| Staple | Sep 2026 | Sep 2027 forecast | Change | 80% interval |
|---|---:|---:|---:|---|
| Ground beef, per kg | $16.92 | $18.35 | +8.5% | $16.56 to $20.10 |
| Coffee, 340 g | $9.27 | $9.66 | +4.2% | $9.33 to $10.41 |
| Eggs, 1 dozen | $4.83 | $5.02 | +3.9% | $4.85 to $5.16 |
| Milk, 4 L | $6.99 | $7.21 | +3.1% | $7.03 to $7.62 |
| Chicken breasts, per kg | $14.48 | $14.86 | +2.6% | $14.10 to $16.27 |
| White bread, 675 g | $3.58 | $3.67 | +2.5% | $3.54 to $3.93 |
| Butter, 454 g | $5.58 | $5.67 | +1.6% | $5.41 to $6.36 |
| Bananas, per kg | $1.88 | $1.89 | +0.5% | $1.84 to $2.02 |

- **Ground beef is the one to watch.** Its price has climbed steadily since 2021, and both trend-aware models expect that to continue: gradient boosting forecasts +8.5% and SARIMA +14.5%.
- **Most other staples are expected to rise only slightly,** by 0.5% to 4.2% under gradient boosting.
- **Limits:** the models only learn from past prices, so they can't see shocks like tariffs, avian flu or weather. In testing, the 80% intervals were slightly too narrow, containing the actual price 70% to 83% of the time. The territories are not forecast because their price data only starts in Sep 2025.

Full method and charts: [notebooks/forecasting.ipynb](notebooks/forecasting.ipynb). Dashboard table and column guide: [models/README.md](models/README.md). To reproduce, run `pip install -r requirements.txt`, then the four scripts listed in `models/README.md`, which take about 5 minutes.
