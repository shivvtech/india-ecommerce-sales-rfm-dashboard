-- ============================================================================
-- INDIA E-COMMERCE SALES & RFM ANALYTICS - SQLITE ANALYTICAL VIEWS
-- ============================================================================

DROP VIEW IF EXISTS vw_monthly_sales;
CREATE VIEW vw_monthly_sales AS
SELECT
    year_month,
    quarter,
    COUNT(DISTINCT order_id) AS delivered_orders,
    SUM(quantity) AS total_units,
    ROUND(SUM(net_revenue), 2) AS net_revenue_inr,
    ROUND(SUM(gross_profit), 2) AS gross_profit_inr,
    ROUND(SUM(gross_profit) * 100.0 / NULLIF(SUM(net_revenue), 0), 2) AS gross_margin_pct
FROM fact_orders
WHERE status = 'Delivered'
GROUP BY year_month, quarter
ORDER BY year_month;

DROP VIEW IF EXISTS vw_state_performance;
CREATE VIEW vw_state_performance AS
SELECT
    state,
    lat,
    lon,
    COUNT(DISTINCT customer_id) AS active_customers,
    COUNT(DISTINCT order_id) AS delivered_orders,
    ROUND(SUM(net_revenue), 2) AS net_revenue_inr,
    ROUND(SUM(gross_profit), 2) AS gross_profit_inr,
    ROUND(AVG(net_revenue), 2) AS avg_order_value_inr
FROM fact_orders
WHERE status = 'Delivered'
GROUP BY state, lat, lon
ORDER BY net_revenue_inr DESC;

DROP VIEW IF EXISTS vw_sku_risk_matrix;
CREATE VIEW vw_sku_risk_matrix AS
SELECT
    sku,
    product_name,
    category,
    SUM(CASE WHEN status = 'Delivered' THEN quantity ELSE 0 END) AS units_sold,
    ROUND(SUM(CASE WHEN status = 'Delivered' THEN net_revenue ELSE 0 END), 2) AS net_revenue_inr,
    ROUND(SUM(CASE WHEN status = 'Delivered' THEN gross_profit ELSE 0 END) * 100.0 /
          NULLIF(SUM(CASE WHEN status = 'Delivered' THEN net_revenue ELSE 0 END), 0), 2) AS gross_margin_pct,
    ROUND(SUM(CASE WHEN status = 'Returned' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS return_rate_pct,
    CASE
        WHEN (SUM(CASE WHEN status = 'Returned' THEN 1 ELSE 0 END) * 100.0 / COUNT(*)) >= 15.0 THEN 'High Return Risk'
        WHEN (SUM(CASE WHEN status = 'Delivered' THEN gross_profit ELSE 0 END) * 100.0 /
              NULLIF(SUM(CASE WHEN status = 'Delivered' THEN net_revenue ELSE 0 END), 0)) >= 55.0 THEN 'Star Performer'
        ELSE 'Healthy'
    END AS diagnostic_status
FROM fact_orders
GROUP BY sku, product_name, category
ORDER BY net_revenue_inr DESC;

DROP VIEW IF EXISTS vw_rfm_summary;
CREATE VIEW vw_rfm_summary AS
SELECT
    rfm_segment,
    COUNT(DISTINCT customer_id) AS customer_count,
    ROUND(AVG(recency_days), 1) AS avg_recency_days,
    ROUND(AVG(frequency), 1) AS avg_order_frequency,
    ROUND(SUM(monetary), 2) AS total_segment_revenue_inr,
    ROUND(AVG(monetary), 2) AS avg_customer_clv_inr
FROM dim_customer_rfm
GROUP BY rfm_segment
ORDER BY total_segment_revenue_inr DESC;