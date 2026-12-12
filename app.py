import csv
import io
import json
import os
import sqlite3
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from src.etl_pipeline import generate_and_load_db

DB_PATH = "data/india_ecommerce.db"
PORT = int(os.environ.get("PORT", 8501))

if not os.path.exists(DB_PATH):
    generate_and_load_db(DB_PATH)


def query_db(sql: str, params: tuple = ()) -> list[dict]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


def build_where_clause(qs: dict) -> tuple[str, tuple]:
    clauses = ["1=1"]
    params = []
    for col, key in [("quarter", "quarter"), ("state", "state"), ("category", "category"), ("channel", "channel")]:
        val = qs.get(key, ["ALL"])[0]
        if val != "ALL":
            clauses.append(f"{col} = ?")
            params.append(val)
    return " AND ".join(clauses), tuple(params)


HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>India E-Commerce Sales & RFM Analytics Dashboard</title>
  <script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
  <style>
    * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
    body { margin: 0; background: #F3F2F1; color: #252423; }
    header { background: #252423; color: #fff; padding: 12px 24px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; }
    .badge { background: #F2C811; color: #252423; font-weight: 800; padding: 4px 10px; border-radius: 3px; font-size: 13px; margin-right: 10px; }
    .hdr-actions { display: flex; align-items: center; gap: 10px; }
    .btn-export { background: #107C41; color: #fff; border: none; padding: 7px 14px; border-radius: 3px; font-size: 12px; font-weight: 700; cursor: pointer; }
    .btn-export:hover { background: #0B5A2F; }
    .layout { display: grid; grid-template-columns: 240px 1fr; min-height: calc(100vh - 50px); }
    aside { background: #fff; border-right: 1px solid #E1DFDD; padding: 16px; }
    aside h3 { font-size: 12px; text-transform: uppercase; letter-spacing: 0.05em; color: #605E5C; margin: 14px 0 6px; }
    select, button.slicer-btn { width: 100%; padding: 8px 10px; border: 1px solid #8A8886; border-radius: 3px; font-size: 13px; background: #fff; }
    button.primary { background: #118DFF; color: #fff; border: none; font-weight: 700; cursor: pointer; margin-top: 14px; }
    button.primary:hover { background: #0078D4; }
    main { padding: 20px; display: flex; flex-direction: column; gap: 16px; }
    .kpis { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; }
    .card { background: #fff; border: 1px solid #E1DFDD; border-top: 3px solid #118DFF; border-radius: 3px; padding: 14px; }
    .card .lbl { font-size: 11px; font-weight: 700; text-transform: uppercase; color: #605E5C; }
    .card .val { font-size: 22px; font-weight: 800; margin-top: 6px; color: #252423; }
    .grid-2 { display: grid; grid-template-columns: 1.15fr 1fr; gap: 16px; }
    .panel { background: #fff; border: 1px solid #E1DFDD; border-radius: 3px; padding: 14px; }
    table { width: 100%; border-collapse: collapse; font-size: 12px; }
    th, td { padding: 8px; border-bottom: 1px solid #EDEBE9; text-align: left; }
    th { background: #FAF9F8; color: #605E5C; font-weight: 700; position: sticky; top: 0; }
    tr.clickable:hover { background: #EFF6FC; cursor: pointer; }
    .num { text-align: right; }
    .modal-backdrop { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.45); z-index: 100; justify-content: center; align-items: center; }
    .modal-box { background: #fff; width: 92%; max-width: 780px; max-height: 82vh; border-radius: 4px; overflow: hidden; display: flex; flex-direction: column; box-shadow: 0 12px 30px rgba(0,0,0,0.25); }
    .modal-hdr { background: #252423; color: #fff; padding: 12px 18px; display: flex; justify-content: space-between; align-items: center; }
    .modal-body { padding: 16px; overflow-y: auto; }
    @media (max-width: 1000px) { .layout { grid-template-columns: 1fr; } .kpis { grid-template-columns: repeat(2, 1fr); } .grid-2 { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <header>
    <div><span class="badge">Power BI • SQLite</span><strong>India E-Commerce Sales & RFM Analytics Dashboard</strong></div>
    <div class="hdr-actions">
      <span id="row-count" style="font-size:12px;color:#F2C811;">Loading SQLite data...</span>
      <button class="btn-export" onclick="exportCSV()">⬇️ Export Filtered CSV</button>
    </div>
  </header>

  <div class="layout">
    <aside>
      <div style="font-weight:800;font-size:13px;border-bottom:1px solid #EDEBE9;padding-bottom:8px;">🎛️ Report Slicers</div>

      <h3>Fiscal Quarter</h3>
      <select id="f-quarter" onchange="refreshDashboard()">
        <option value="ALL">All Quarters (FY25–26)</option>
        <option value="Q3">Q3 (Jul – Sep)</option>
        <option value="Q4">Q4 Peak (Oct – Dec)</option>
        <option value="Q1">Q1 (Jan – Mar)</option>
        <option value="Q2">Q2 (Apr – Jun)</option>
      </select>

      <h3>Indian State</h3>
      <select id="f-state" onchange="refreshDashboard()">
        <option value="ALL">All Indian States</option>
        <option value="Maharashtra">Maharashtra</option>
        <option value="Karnataka">Karnataka</option>
        <option value="Delhi NCR">Delhi NCR</option>
        <option value="Tamil Nadu">Tamil Nadu</option>
        <option value="Gujarat">Gujarat</option>
        <option value="Telangana">Telangana</option>
        <option value="West Bengal">West Bengal</option>
        <option value="Uttar Pradesh">Uttar Pradesh</option>
      </select>

      <h3>Product Category</h3>
      <select id="f-category" onchange="refreshDashboard()">
        <option value="ALL">All Categories</option>
        <option value="Electronics">Electronics</option>
        <option value="Apparel">Apparel</option>
        <option value="Home & Kitchen">Home & Kitchen</option>
        <option value="Beauty & Health">Beauty & Health</option>
      </select>

      <h3>Acquisition Channel</h3>
      <select id="f-channel" onchange="refreshDashboard()">
        <option value="ALL">All Channels</option>
        <option value="Organic Search">Organic Search</option>
        <option value="Paid Ads">Paid Ads</option>
        <option value="Email">Email</option>
        <option value="Social Media">Social Media</option>
      </select>

      <button class="slicer-btn primary" onclick="resetSlicers()">Reset All Slicers</button>
    </aside>

    <main>
      <div class="kpis">
        <div class="card"><div class="lbl">Net Revenue</div><div class="val" id="k-rev">—</div></div>
        <div class="card" style="border-top-color:#107C41;"><div class="lbl">Gross Margin %</div><div class="val" id="k-margin">—</div></div>
        <div class="card" style="border-top-color:#6B007B;"><div class="lbl">Delivered Orders</div><div class="val" id="k-orders">—</div></div>
        <div class="card" style="border-top-color:#008272;"><div class="lbl">Avg Order Value (AOV)</div><div class="val" id="k-aov">—</div></div>
        <div class="card" style="border-top-color:#E66C37;"><div class="lbl">Return Rate %</div><div class="val" id="k-ret">—</div></div>
      </div>

      <div class="panel"><div id="chart-combo" style="height:310px;"></div></div>

      <div class="grid-2">
        <div class="panel"><div id="chart-india-map" style="height:390px;"></div></div>
        <div class="panel"><div id="chart-donut" style="height:390px;"></div></div>
      </div>

      <div class="grid-2">
        <div class="panel"><div id="chart-rfm" style="height:330px;"></div></div>
        <div class="panel">
          <div style="font-weight:700;font-size:14px;margin-bottom:8px;">Top SKUs (Click any row for Drill-Through)</div>
          <div style="max-height:290px;overflow-y:auto;">
            <table>
              <thead><tr><th>SKU</th><th>Product</th><th class="num">Revenue</th><th class="num">Margin %</th><th class="num">Return %</th></tr></thead>
              <tbody id="sku-tbody"></tbody>
            </table>
          </div>
        </div>
      </div>

      <div class="panel">
        <div style="font-weight:700;font-size:14px;margin-bottom:8px;">Top Indian Customers by Lifetime Spend (Click any row for Drill-Through)</div>
        <div style="max-height:260px;overflow-y:auto;">
          <table>
            <thead><tr><th>Customer ID</th><th>State</th><th>RFM Segment</th><th class="num">Orders</th><th class="num">Net Spend (₹)</th></tr></thead>
            <tbody id="cust-tbody"></tbody>
          </table>
        </div>
      </div>
    </main>
  </div>

  <!-- Drill-Through Modal -->
  <div id="drill-modal" class="modal-backdrop" onclick="if(event.target===this) closeModal()">
    <div class="modal-box">
      <div class="modal-hdr">
        <strong id="modal-title">Transaction Drill-Through</strong>
        <button onclick="closeModal()" style="background:none;border:none;color:#fff;font-size:18px;cursor:pointer;">✕</button>
      </div>
      <div class="modal-body">
        <table>
          <thead><tr><th>Order ID</th><th>Date</th><th>State</th><th>Customer</th><th>Product</th><th class="num">Net Rev</th><th>Status</th></tr></thead>
          <tbody id="modal-tbody"></tbody>
        </table>
      </div>
    </div>
  </div>

  <script>
    const fmtINR = (n) => {
      if (n >= 1e7) return '₹' + (n / 1e7).toFixed(2) + ' Cr';
      if (n >= 1e5) return '₹' + (n / 1e5).toFixed(2) + ' L';
      return '₹' + Math.round(n).toLocaleString('en-IN');
    };

    function getFilterQuery() {
      const q = document.getElementById('f-quarter').value;
      const st = document.getElementById('f-state').value;
      const cat = document.getElementById('f-category').value;
      const ch = document.getElementById('f-channel').value;
      return `quarter=${encodeURIComponent(q)}&state=${encodeURIComponent(st)}&category=${encodeURIComponent(cat)}&channel=${encodeURIComponent(ch)}`;
    }

    function exportCSV() {
      window.location.href = `/api/export?${getFilterQuery()}`;
    }

    function closeModal() {
      document.getElementById('drill-modal').style.display = 'none';
    }

    async function openDrillThrough(type, value, label) {
      const res = await fetch(`/api/drill?type=${encodeURIComponent(type)}&value=${encodeURIComponent(value)}`);
      const rows = await res.json();
      document.getElementById('modal-title').innerText = `Drill-Through Ledger: ${label} (${rows.length} orders)`;
      document.getElementById('modal-tbody').innerHTML = rows.map(r => `
        <tr>
          <td><strong>${r.order_id}</strong></td>
          <td>${r.order_date}</td>
          <td>${r.state}</td>
          <td>${r.customer_id}</td>
          <td>${r.product_name}</td>
          <td class="num"><strong>${fmtINR(r.net_revenue)}</strong></td>
          <td>${r.status}</td>
        </tr>
      `).join('');
      document.getElementById('drill-modal').style.display = 'flex';
    }

    function resetSlicers() {
      document.getElementById('f-quarter').value = 'ALL';
      document.getElementById('f-state').value = 'ALL';
      document.getElementById('f-category').value = 'ALL';
      document.getElementById('f-channel').value = 'ALL';
      refreshDashboard();
    }

    async function refreshDashboard() {
      const res = await fetch(`/api/data?${getFilterQuery()}`);
      const d = await res.json();

      document.getElementById('row-count').innerText = `SQLite Live: ${d.kpis.total_rows.toLocaleString()} orders`;
      document.getElementById('k-rev').innerText = fmtINR(d.kpis.net_revenue);
      document.getElementById('k-margin').innerText = d.kpis.margin_pct.toFixed(1) + '%';
      document.getElementById('k-orders').innerText = d.kpis.delivered_orders.toLocaleString();
      document.getElementById('k-aov').innerText = fmtINR(d.kpis.aov);
      document.getElementById('k-ret').innerText = d.kpis.return_rate.toFixed(1) + '%';

      Plotly.newPlot('chart-combo', [
        { x: d.monthly.map(m => m.year_month), y: d.monthly.map(m => m.net_revenue), type: 'bar', name: 'Net Revenue (₹)', marker: { color: '#118DFF' } },
        { x: d.monthly.map(m => m.year_month), y: d.monthly.map(m => m.margin_pct), type: 'scatter', mode: 'lines+markers', name: 'Gross Margin %', yaxis: 'y2', line: { color: '#E66C37', width: 3 } }
      ], {
        title: 'Monthly Net Revenue & Gross Margin % Trend',
        margin: { t: 40, b: 35, l: 55, r: 50 },
        yaxis: { title: 'Net Revenue (₹)' },
        yaxis2: { title: 'Margin %', overlaying: 'y', side: 'right', range: [0, 80] },
        legend: { orientation: 'h', y: 1.15 }
      }, { responsive: true });

      Plotly.newPlot('chart-india-map', [{
        type: 'scattergeo',
        lat: d.states.map(s => s.lat),
        lon: d.states.map(s => s.lon),
        text: d.states.map(s => `${s.state}<br>${fmtINR(s.net_revenue)}`),
        mode: 'markers+text',
        textposition: 'top center',
        marker: {
          size: d.states.map(s => Math.max(12, Math.sqrt(s.net_revenue) / 32)),
          color: d.states.map(s => s.net_revenue),
          colorscale: 'Blues',
          line: { color: '#1E3A8A', width: 1.5 }
        }
      }], {
        title: 'India State-Wise Sales Location Map',
        margin: { t: 40, b: 10, l: 10, r: 10 },
        geo: {
          scope: 'asia',
          center: { lat: 22.5, lon: 80.0 },
          projection: { scale: 4.4 },
          showcountries: true,
          countrycolor: '#1E3A8A',
          showland: true,
          landcolor: '#F8FAFC',
          showocean: true,
          oceancolor: '#EBF3FA'
        }
      }, { responsive: true });

      Plotly.newPlot('chart-donut', [{
        type: 'pie',
        labels: d.categories.map(c => c.category),
        values: d.categories.map(c => c.net_revenue),
        hole: 0.52,
        marker: { colors: ['#118DFF', '#6B007B', '#E66C37', '#107C41'] }
      }], {
        title: 'Net Revenue Share by Product Category',
        margin: { t: 40, b: 20, l: 20, r: 20 }
      }, { responsive: true });

      Plotly.newPlot('chart-rfm', [{
        type: 'bar',
        orientation: 'h',
        y: d.rfm.map(r => r.rfm_segment),
        x: d.rfm.map(r => r.net_revenue),
        marker: { color: '#107C41' }
      }], {
        title: 'Net Revenue by RFM Customer Segment',
        margin: { t: 40, b: 35, l: 130, r: 20 }
      }, { responsive: true });

      document.getElementById('sku-tbody').innerHTML = d.skus.map(s => `
        <tr class="clickable" onclick="openDrillThrough('sku', '${s.sku}', '${s.sku} — ${s.product_name.replace(/'/g, '')}')">
          <td><strong>${s.sku}</strong></td>
          <td>${s.product_name}</td>
          <td class="num"><strong>${fmtINR(s.net_revenue)}</strong></td>
          <td class="num" style="color:#107C41;">${s.margin_pct.toFixed(1)}%</td>
          <td class="num" style="color:${s.return_rate >= 15 ? '#A4262C' : '#252423'};">${s.return_rate.toFixed(1)}%</td>
        </tr>
      `).join('');

      document.getElementById('cust-tbody').innerHTML = d.customers.map(c => `
        <tr class="clickable" onclick="openDrillThrough('customer_id', '${c.customer_id}', '${c.customer_id} (${c.state})')">
          <td><strong>${c.customer_id}</strong></td>
          <td>${c.state}</td>
          <td>${c.rfm_segment}</td>
          <td class="num">${c.orders}</td>
          <td class="num"><strong>${fmtINR(c.net_revenue)}</strong></td>
        </tr>
      `).join('');
    }

    refreshDashboard();
  </script>
</body>
</html>
"""


class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)

        if parsed.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))

        elif parsed.path == "/api/export":
            where_sql, p_tuple = build_where_clause(qs)
            rows = query_db(f"SELECT * FROM fact_orders WHERE {where_sql} ORDER BY order_date DESC", p_tuple)
            output = io.StringIO()
            if rows:
                writer = csv.DictWriter(output, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                writer.writerows(rows)
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="india_ecommerce_export.csv"')
            self.end_headers()
            self.wfile.write(output.getvalue().encode("utf-8"))

        elif parsed.path == "/api/drill":
            col = "sku" if qs.get("type", ["sku"])[0] == "sku" else "customer_id"
            val = qs.get("value", [""])[0]
            rows = query_db(f"SELECT * FROM fact_orders WHERE {col} = ? ORDER BY order_date DESC LIMIT 50", (val,))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(rows).encode("utf-8"))

        elif parsed.path == "/api/data":
            where_sql, p_tuple = build_where_clause(qs)
            kpi_row = query_db(f"""
                SELECT
                    COUNT(*) AS total_rows,
                    SUM(CASE WHEN status='Delivered' THEN 1 ELSE 0 END) AS delivered_orders,
                    COALESCE(SUM(CASE WHEN status='Delivered' THEN net_revenue ELSE 0 END), 0) AS net_revenue,
                    COALESCE(SUM(CASE WHEN status='Delivered' THEN gross_profit ELSE 0 END), 0) AS gross_profit,
                    SUM(CASE WHEN status='Returned' THEN 1 ELSE 0 END) AS returned_orders
                FROM fact_orders WHERE {where_sql}
            """, p_tuple)[0]

            net_rev = kpi_row["net_revenue"]
            del_ord = kpi_row["delivered_orders"] or 0
            tot_rows = kpi_row["total_rows"] or 0

            kpis = {
                "total_rows": tot_rows,
                "delivered_orders": del_ord,
                "net_revenue": net_rev,
                "margin_pct": (kpi_row["gross_profit"] / net_rev * 100) if net_rev > 0 else 0,
                "aov": (net_rev / del_ord) if del_ord > 0 else 0,
                "return_rate": ((kpi_row["returned_orders"] or 0) / tot_rows * 100) if tot_rows > 0 else 0,
            }

            monthly = query_db(f"""
                SELECT year_month,
                       SUM(net_revenue) AS net_revenue,
                       ROUND(SUM(gross_profit) * 100.0 / NULLIF(SUM(net_revenue), 0), 2) AS margin_pct
                FROM fact_orders
                WHERE {where_sql} AND status='Delivered'
                GROUP BY year_month ORDER BY year_month
            """, p_tuple)

            states = query_db(f"""
                SELECT state, lat, lon, SUM(net_revenue) AS net_revenue
                FROM fact_orders
                WHERE {where_sql} AND status='Delivered'
                GROUP BY state, lat, lon ORDER BY net_revenue DESC
            """, p_tuple)

            categories = query_db(f"""
                SELECT category, SUM(net_revenue) AS net_revenue
                FROM fact_orders
                WHERE {where_sql} AND status='Delivered'
                GROUP BY category ORDER BY net_revenue DESC
            """, p_tuple)

            rfm = query_db(f"""
                SELECT rfm_segment, SUM(net_revenue) AS net_revenue
                FROM fact_orders
                WHERE {where_sql} AND status='Delivered'
                GROUP BY rfm_segment ORDER BY net_revenue ASC
            """, p_tuple)

            skus = query_db(f"""
                SELECT sku, product_name,
                       COALESCE(SUM(CASE WHEN status='Delivered' THEN net_revenue ELSE 0 END), 0) AS net_revenue,
                       ROUND(COALESCE(SUM(CASE WHEN status='Delivered' THEN gross_profit ELSE 0 END), 0) * 100.0 /
                             NULLIF(SUM(CASE WHEN status='Delivered' THEN net_revenue ELSE 0 END), 0), 1) AS margin_pct,
                       ROUND(SUM(CASE WHEN status='Returned' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS return_rate
                FROM fact_orders
                WHERE {where_sql}
                GROUP BY sku, product_name ORDER BY net_revenue DESC
            """, p_tuple)

            customers = query_db(f"""
                SELECT customer_id, state, rfm_segment,
                       COUNT(DISTINCT order_id) AS orders,
                       SUM(net_revenue) AS net_revenue
                FROM fact_orders
                WHERE {where_sql} AND status='Delivered'
                GROUP BY customer_id, state, rfm_segment
                ORDER BY net_revenue DESC LIMIT 15
            """, p_tuple)

            payload = json.dumps({
                "kpis": kpis,
                "monthly": monthly,
                "states": states,
                "categories": categories,
                "rfm": rfm,
                "skus": skus,
                "customers": customers,
            })
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload.encode("utf-8"))

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    host = "0.0.0.0" if "PORT" in os.environ else "127.0.0.1"
    url = f"http://127.0.0.1:{PORT}"
    print(f"🚀 India E-Commerce Sales Dashboard running at {url}")
    if host == "127.0.0.1":
        webbrowser.open(url)
    HTTPServer((host, PORT), DashboardHandler).serve_forever()