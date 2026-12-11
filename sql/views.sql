-- Power BI View 1:
-- Product Price KPIs & YoY %

CREATE OR REPLACE VIEW vw_powerbi_product_price_kpis AS
SELECT
    d.date,
    d.year,
    d.month,
    d.quarter,
    g.province,
    g.province_code,
    p.product,
    p.category,
    p.unit,

    fp.price AS current_price,
    prev.price AS prev_year_price,

    ROUND(
        (fp.price - prev.price)::numeric,
        2
    ) AS yoy_price_diff,

    ROUND(
        (
            100.0 * (fp.price - prev.price)
            / NULLIF(prev.price, 0)
        )::numeric,
        2
    ) AS yoy_price_pct

FROM fact_price fp

JOIN dim_date d
    ON fp.date_key = d.date_key

JOIN dim_geography g
    ON fp.geography_key = g.geography_key

JOIN dim_product p
    ON fp.product_key = p.product_key

LEFT JOIN dim_date prev_date
    ON prev_date.date = (d.date - INTERVAL '1 year')::date

LEFT JOIN fact_price prev
    ON prev.date_key = prev_date.date_key
    AND fp.geography_key = prev.geography_key
    AND fp.product_key = prev.product_key;


-- Power BI View 2:
-- CPI Group KPIs & YoY %

CREATE OR REPLACE VIEW vw_powerbi_cpi_kpis AS
SELECT
    d.date,
    d.year,
    d.month,
    d.quarter,
    g.province,
    g.province_code,
    fc.cpi_group,

    fc.cpi_value AS current_cpi,
    prev.cpi_value AS prev_year_cpi,

    ROUND(
        (
            100.0 * (fc.cpi_value - prev.cpi_value)
            / NULLIF(prev.cpi_value, 0)
        )::numeric,
        2
    ) AS yoy_cpi_pct

FROM fact_cpi fc

JOIN dim_date d
    ON fc.date_key = d.date_key

JOIN dim_geography g
    ON fc.geography_key = g.geography_key

LEFT JOIN dim_date prev_date
    ON prev_date.date = (d.date - INTERVAL '1 year')::date

LEFT JOIN fact_cpi prev
    ON prev.date_key = prev_date.date_key
    AND fc.geography_key = prev.geography_key
    AND fc.cpi_group = prev.cpi_group;

-- Indexes

CREATE INDEX IF NOT EXISTS idx_fact_price_powerbi
ON fact_price (geography_key, product_key, date_key);

CREATE INDEX IF NOT EXISTS idx_fact_cpi_powerbi
ON fact_cpi (geography_key, cpi_group, date_key);
