DROP VIEW IF EXISTS vw_monthly_sales;
CREATE VIEW vw_monthly_sales AS
SELECT
    year_month,
    quarter,
    COUNT(DISTINCT order_id) AS delivered_orders,
    ROUND(SUM(net_revenue), 2) AS net_revenue_inr,
    ROUND(SUM(gross_profit), 2) AS gross_profit_inr,
    ROUND(SUM(gross_profit) * 100.0 / NULLIF(SUM(net_revenue), 0), 2) AS gross_margin_pct
FROM fact_orders
WHERE status = 'Delivered'
GROUP BY year_month, quarter
ORDER BY year_month;
