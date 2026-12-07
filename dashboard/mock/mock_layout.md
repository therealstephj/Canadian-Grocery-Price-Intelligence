# Power BI Dashboard — Mock Layout (Issue #16)

This 3-page layout is designed to answer all 5 Business Questions using the agreed **2019 pre-pandemic average** baseline, the Star Schema (`fact_price`, `fact_cpi`, `dim_date`, `dim_geography`, `dim_product`), and the ML forecast output table.

> **Note:** All numbers shown in these mockups are placeholder data for layout approval only.  
> **Global Filter:** `category != 'Household and personal care'` applied across all pages.

---

## Page 1: Executive Overview (BQ2 & BQ4)
* **Goal:** Show how food inflation compares to overall inflation and whether groceries rose faster than eating out.
* **Slicers (Synced):** Date Range, Province (default: Canada).
* **Visuals:**
  * 4 KPI Cards: Food Prices Since 2019, Current Food Inflation (YoY), Food vs. Overall Gap (percentage points), Groceries vs. Eating Out (% since 2019).
  * Line Chart: Food CPI vs. All-Items CPI (YoY % Change).
  * Line Chart: Groceries (Stores) vs. Eating Out (Restaurants), indexed to `2019 = 100`.

![Page 1 Executive Overview](mockups/page1_executive_overview.png)

---

## Page 2: Product Drill-Down & Provincial Map (BQ1 & BQ3)
* **Goal:** Identify which provinces were hit hardest and which individual grocery items drove the steepest increases.
* **Slicers:** Category (9 grocery categories), Province, Metric Toggle (`% vs. 2019` | `YoY %`).
* **Visuals:**
  * Filled Canada Map: Provincial Food CPI % Change vs. 2019 (includes mandatory footnote: *Yukon = Whitehorse, NWT = Yellowknife; Nunavut excluded*).
  * Province Inflation Leaderboard Table: Rank, Province, % vs. 2019 (with data bars), Latest YoY %.
  * Top 10 Grocery Risers Bar Chart (cross-filters the trend chart below).
  * Selected Product Retail Price Trend ($) with 2019 average reference line.

![Page 2 Product Drill-Down and Provincial Map](mockups/page2_product_provincial_map.png)

---

## Page 3: Staple Price Forecasts (BQ5 — Integrates #23)
* **Goal:** Present the 6–12 month ML price projections and model accuracy for the 8 agreed staples.
* **Slicers:** 8 Agreed Staples (Tile slicer), Forecast Horizon (`6 Months` | `12 Months`).
* **Visuals:**
  * 3 KPI Cards: Current Price, Projected Price (with 95% confidence range), Expected 12-Month % Change & Best Model.
  * Line Chart with Error Band: Historical Actuals + 6–12 Month Forecast + 95% Confidence Range.
  * Model Accuracy Table: MAE, RMSE, and % error reduction vs. Seasonal-Naive Baseline across all 8 staples.

![Page 3 Staple Price Forecasts](mockups/page3_staple_forecasts.png)