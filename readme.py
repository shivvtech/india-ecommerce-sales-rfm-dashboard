# India E-Commerce Sales & RFM Analytics Dashboard

An end-to-end **Python, SQLite, SQL & Plotly** commercial analytics dashboard tracking Indian e-commerce sales across 8 major states (`Maharashtra`, `Karnataka`, `Delhi NCR`, `Tamil Nadu`, `Gujarat`, `Telangana`, `West Bengal`, `Uttar Pradesh`), gross margin trends, SKU return risk, and customer RFM segmentation.

## Project Architecture
- `src/etl_pipeline.py` — Pure-Python ETL pipeline that ingests custom CSV orders (or generates 2,500 Indian e-commerce transactions), computes customer RFM scores, and loads SQLite tables + SQL views.
- `sql/kpi_views.sql` — Analytical SQL views (`vw_monthly_sales`, `vw_state_performance`, `vw_sku_risk_matrix`, `vw_rfm_summary`).
- `app.py` — Interactive web dashboard featuring live SQL slicers, INR (`₹`) KPI cards, an India State Bubble Location Map, SKU/Customer Drill-Through ledgers, and one-click CSV export.

## How to Run Locally in PyCharm
1. Run `src/etl_pipeline.py` to build `data/india_ecommerce.db` and apply SQL views.
2. Run `app.py` to launch the dashboard at `http://127.0.0.1:8501`.
3. *(Optional)* Drop any custom CSV file at `data/custom_orders.csv` (with columns `order_id,order_date,customer_id,state,sku,product_name,category,quantity,net_revenue,cogs,status`) and re-run `src/etl_pipeline.py`.