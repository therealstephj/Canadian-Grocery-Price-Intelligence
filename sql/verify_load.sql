-- Run this in pgAdmin's Query Tool after the loader completes.

-- 1. Row counts
SELECT 'dim_date' AS table_name, COUNT(*) AS row_count FROM dim_date
UNION ALL SELECT 'dim_geography', COUNT(*) FROM dim_geography
UNION ALL SELECT 'dim_product', COUNT(*) FROM dim_product
UNION ALL SELECT 'fact_price', COUNT(*) FROM fact_price
UNION ALL SELECT 'fact_cpi', COUNT(*) FROM fact_cpi
UNION ALL SELECT 'fact_forecast', COUNT(*) FROM fact_forecast
ORDER BY table_name;

-- 2. Date coverage
SELECT MIN(date) AS first_date, MAX(date) AS last_date, COUNT(*) AS months
FROM dim_date;

-- 3. Geography coverage
SELECT province, province_code
FROM dim_geography
ORDER BY province;

-- 4. Price fact coverage
SELECT MIN(d.date) AS first_price_month,
       MAX(d.date) AS last_price_month,
       COUNT(*) AS price_observations
FROM fact_price f
JOIN dim_date d ON d.date_key = f.date_key;

-- 5. CPI fact coverage
SELECT MIN(d.date) AS first_cpi_month,
       MAX(d.date) AS last_cpi_month,
       COUNT(*) AS cpi_observations
FROM fact_cpi f
JOIN dim_date d ON d.date_key = f.date_key;

-- 6. Sample joined price records
SELECT d.date, g.province, p.product, p.category, p.unit, f.price
FROM fact_price f
JOIN dim_date d ON d.date_key = f.date_key
JOIN dim_geography g ON g.geography_key = f.geography_key
JOIN dim_product p ON p.product_key = f.product_key
ORDER BY d.date, g.province, p.product
LIMIT 25;

-- 7. Sample joined CPI records
SELECT d.date, g.province, f.cpi_group, f.cpi_value
FROM fact_cpi f
JOIN dim_date d ON d.date_key = f.date_key
JOIN dim_geography g ON g.geography_key = f.geography_key
ORDER BY d.date, g.province, f.cpi_group
LIMIT 25;
