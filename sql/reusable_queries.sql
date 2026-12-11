-- Reusable queries

-- Query 1
-- YoY price changes by product and province
-- Sorted by highest YoY percentage to lowest

WITH price_lagged AS (
    SELECT
        d.date,
        d.year,
        d.month,
        g.province,
        g.province_code,
        p.product,
        p.category,
        p.unit,
        fp.price,
        LAG(fp.price, 12) OVER (
            PARTITION BY fp.geography_key, fp.product_key
            ORDER BY d.date
        ) AS price_12m_ago,
        LAG(d.date, 12) OVER (
            PARTITION BY fp.geography_key, fp.product_key
            ORDER BY d.date
        ) AS date_12m_ago
    FROM fact_price fp
    JOIN dim_date d ON fp.date_key = d.date_key
    JOIN dim_geography g ON fp.geography_key = g.geography_key
    JOIN dim_product p ON fp.product_key = p.product_key
)
SELECT
    date,
    year,
    month,
    province,
    province_code,
    product,
    category,
    unit,
    price,
    CASE
        WHEN date_12m_ago = (date - INTERVAL '1 year')::date
        THEN price_12m_ago
    END AS price_12m_ago,
    CASE
        WHEN date_12m_ago = (date - INTERVAL '1 year')::date
        THEN ROUND((price - price_12m_ago)::numeric, 2)
    END AS yoy_abs_change,
    CASE
        WHEN date_12m_ago = (date - INTERVAL '1 year')::date
             AND price_12m_ago <> 0
        THEN ROUND(
            ((price - price_12m_ago) / price_12m_ago * 100)::numeric,
            2
        )
    END AS yoy_pct_change
FROM price_lagged
ORDER BY yoy_pct_change DESC NULLS LAST, date DESC, province, product;

-- Query 2
-- YoY CPI change by province and cpi group
-- Sorted by highest YoY percentage to lowest

WITH cpi_lagged AS (
    SELECT
        d.date,
        g.province,
        g.province_code,
        fc.cpi_group,
        fc.cpi_value,
        LAG(fc.cpi_value, 12) OVER (
            PARTITION BY fc.geography_key, fc.cpi_group
            ORDER BY d.date
        ) AS cpi_12m_ago,
        LAG(d.date, 12) OVER (
            PARTITION BY fc.geography_key, fc.cpi_group
            ORDER BY d.date
        ) AS date_12m_ago
    FROM fact_cpi fc
    JOIN dim_date d ON fc.date_key = d.date_key
    JOIN dim_geography g ON fc.geography_key = g.geography_key
)
SELECT
    date,
    province,
    province_code,
    cpi_group,
    cpi_value,
    CASE
        WHEN date_12m_ago = (date - INTERVAL '1 year')::date
        THEN cpi_12m_ago
    END AS cpi_12m_ago,
    CASE
        WHEN date_12m_ago = (date - INTERVAL '1 year')::date
             AND cpi_12m_ago <> 0
        THEN ROUND(
            ((cpi_value - cpi_12m_ago) / cpi_12m_ago * 100)::numeric,
            2
        )
    END AS yoy_cpi_pct
FROM cpi_lagged
ORDER BY yoy_cpi_pct DESC NULLS LAST, date DESC, province, cpi_group;

-- Query 3
-- Top 10 largest YoY percentage price increases in the latest available month

WITH price_yoy AS (
    SELECT
        d.date,
        g.province,
        g.province_code,
        p.product,
        p.category,
        p.unit,
        fp.price,
        LAG(fp.price, 12) OVER (
            PARTITION BY fp.geography_key, fp.product_key
            ORDER BY d.date
        ) AS price_12m_ago,
        LAG(d.date, 12) OVER (
            PARTITION BY fp.geography_key, fp.product_key
            ORDER BY d.date
        ) AS date_12m_ago
    FROM fact_price fp
    JOIN dim_date d ON fp.date_key = d.date_key
    JOIN dim_geography g ON fp.geography_key = g.geography_key
    JOIN dim_product p ON fp.product_key = p.product_key
),
latest_dt AS (
    SELECT MAX(date) AS max_date
    FROM price_yoy
    WHERE date_12m_ago = (date - INTERVAL '1 year')::date
      AND price_12m_ago > 0
),
calculated AS (
    SELECT
        py.date,
        py.province,
        py.province_code,
        py.product,
        py.category,
        py.unit,
        py.price,
        py.price_12m_ago,
        ROUND(
            ((py.price - py.price_12m_ago) / py.price_12m_ago * 100)::numeric,
            2
        ) AS yoy_pct_change
    FROM price_yoy py
    CROSS JOIN latest_dt ld
    WHERE py.date = ld.max_date
      AND py.date_12m_ago = (py.date - INTERVAL '1 year')::date
      AND py.price_12m_ago > 0
),
ranked AS (
    SELECT
        *,
        RANK() OVER (
            ORDER BY yoy_pct_change DESC
        ) AS increase_rank
    FROM calculated
)
SELECT *
FROM ranked
WHERE increase_rank <= 10
ORDER BY increase_rank, province, product;

-- Query 4
-- Province comparison of Food at Home (stores) vs. Restaurants YoY %

WITH cpi_with_yoy AS (
    SELECT
        d.date,
        g.province,
        g.province_code,
        fc.cpi_group,
        fc.cpi_value,
        LAG(fc.cpi_value, 12) OVER (
            PARTITION BY fc.geography_key, fc.cpi_group
            ORDER BY d.date
        ) AS cpi_12m_ago,
        LAG(d.date, 12) OVER (
            PARTITION BY fc.geography_key, fc.cpi_group
            ORDER BY d.date
        ) AS date_12m_ago
    FROM fact_cpi fc
    JOIN dim_date d ON fc.date_key = d.date_key
    JOIN dim_geography g ON fc.geography_key = g.geography_key
),
cpi_yoy_pct AS (
    SELECT
        date,
        province,
        province_code,
        cpi_group,
        CASE
            WHEN date_12m_ago = (date - INTERVAL '1 year')::date
                 AND cpi_12m_ago <> 0
            THEN ROUND(
                ((cpi_value - cpi_12m_ago) / cpi_12m_ago * 100)::numeric,
                2
            )
        END AS yoy_pct
    FROM cpi_with_yoy
),
store_vs_restaurant AS (
    SELECT
        date,
        province,
        province_code,
        MAX(CASE WHEN cpi_group = 'Food purchased from stores'
            THEN yoy_pct END) AS stores_yoy_pct,
        MAX(CASE WHEN cpi_group = 'Food purchased from restaurants'
            THEN yoy_pct END) AS restaurants_yoy_pct,
        MAX(CASE WHEN cpi_group = 'Food'
            THEN yoy_pct END) AS food_total_yoy_pct,
        MAX(CASE WHEN cpi_group = 'All-items'
            THEN yoy_pct END) AS all_items_yoy_pct
    FROM cpi_yoy_pct
    GROUP BY date, province, province_code
)
SELECT
    date,
    province,
    province_code,
    stores_yoy_pct,
    restaurants_yoy_pct,
    ROUND(
        (stores_yoy_pct - restaurants_yoy_pct)::numeric, 2
    ) AS stores_minus_restaurants_pp,
    food_total_yoy_pct,
    all_items_yoy_pct
FROM store_vs_restaurant
WHERE stores_yoy_pct IS NOT NULL
  AND restaurants_yoy_pct IS NOT NULL
ORDER BY stores_minus_restaurants_pp DESC NULLS LAST,
         date DESC,
         province;