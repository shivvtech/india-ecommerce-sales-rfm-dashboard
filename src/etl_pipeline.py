import csv
import os
import random
import sqlite3
from datetime import date, datetime, timedelta

STATE_COORDS = {
    "Maharashtra": (19.7515, 75.7139),
    "Karnataka": (15.3173, 75.7139),
    "Delhi NCR": (28.6139, 77.2090),
    "Tamil Nadu": (11.1271, 78.6569),
    "Gujarat": (22.2587, 71.1924),
    "Telangana": (18.1124, 79.0193),
    "West Bengal": (22.9868, 87.8550),
    "Uttar Pradesh": (26.8467, 80.9462),
}


def apply_sql_views(conn: sqlite3.Connection, sql_path: str = "sql/kpi_views.sql") -> None:
    if os.path.exists(sql_path):
        with open(sql_path, "r", encoding="utf-8") as f:
            conn.executescript(f.read())


def generate_and_load_db(
    db_path: str = "data/india_ecommerce.db",
    custom_csv_path: str = "data/custom_orders.csv",
) -> None:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    orders = []
    cust_stats = {}

    # Option A: Load user's custom CSV if placed at data/custom_orders.csv
    if os.path.exists(custom_csv_path):
        with open(custom_csv_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                dt = datetime.strptime(row["order_date"][:10], "%Y-%m-%d").date()
                st_name = row.get("state", "Maharashtra")
                lat, lon = STATE_COORDS.get(st_name, (20.5937, 78.9629))
                net_rev = float(row["net_revenue"])
                cogs = float(row.get("cogs", round(net_rev * 0.45, 2)))
                profit = round(net_rev - cogs, 2)
                status = row.get("status", "Delivered")
                cid = row["customer_id"]

                if status == "Delivered":
                    if cid not in cust_stats:
                        cust_stats[cid] = {"last_date": dt, "freq": 0, "monetary": 0.0}
                    if dt > cust_stats[cid]["last_date"]:
                        cust_stats[cid]["last_date"] = dt
                    cust_stats[cid]["freq"] += 1
                    cust_stats[cid]["monetary"] += net_rev

                orders.append({
                    "order_id": row["order_id"],
                    "order_date": dt.isoformat(),
                    "year_month": dt.strftime("%Y-%m"),
                    "quarter": f"Q{(dt.month - 1) // 3 + 1}",
                    "customer_id": cid,
                    "customer_name": row.get("customer_name", cid),
                    "state": st_name,
                    "lat": lat,
                    "lon": lon,
                    "channel": row.get("channel", "Organic Search"),
                    "sku": row.get("sku", "SKU-001"),
                    "product_name": row.get("product_name", "Product"),
                    "category": row.get("category", "General"),
                    "quantity": int(row.get("quantity", 1)),
                    "discount_pct": float(row.get("discount_pct", 0.0)),
                    "net_revenue": net_rev,
                    "cogs": cogs,
                    "gross_profit": profit,
                    "status": status,
                })
    else:
        # Option B: Generate realistic 2,500-order Indian dataset
        rng = random.Random(202612)
        states = [
            ("Maharashtra", 19.7515, 75.7139, 22),
            ("Karnataka", 15.3173, 75.7139, 18),
            ("Delhi NCR", 28.6139, 77.2090, 16),
            ("Tamil Nadu", 11.1271, 78.6569, 12),
            ("Gujarat", 22.2587, 71.1924, 10),
            ("Telangana", 18.1124, 79.0193, 9),
            ("West Bengal", 22.9868, 87.8550, 7),
            ("Uttar Pradesh", 26.8467, 80.9462, 6),
        ]
        state_choices = [s[0] for s in states]
        state_weights = [s[3] for s in states]

        skus = [
            ("EL-101", "ANC Wireless Studio Headphones", "Electronics", 14999, 6100, 0.05),
            ("EL-102", "34-inch Curved 4K OLED Monitor", "Electronics", 42999, 24500, 0.08),
            ("EL-103", "Smart GPS Multisport Watch", "Electronics", 11999, 4800, 0.14),
            ("AP-201", "Handloom Silk Festive Kurta", "Apparel", 6499, 2150, 0.19),
            ("AP-202", "Carbon-Plate Marathon Trainers", "Apparel", 8999, 2950, 0.22),
            ("AP-203", "Organic Cotton Heavyweight Hoodie", "Apparel", 3499, 1100, 0.07),
            ("HK-301", "Dual-Boiler Espresso Machine", "Home & Kitchen", 28999, 14200, 0.04),
            ("HK-302", "HEPA-14 Smart Air Purifier", "Home & Kitchen", 12499, 5100, 0.05),
            ("HK-303", "Enameled Cast Iron Kadai Set", "Home & Kitchen", 7999, 2750, 0.03),
            ("BH-401", "Kumkumadi Bio-Peptide Serum", "Beauty & Health", 2899, 640, 0.03),
            ("BH-402", "Ionic Ceramic Airflow Styler", "Beauty & Health", 9499, 3600, 0.17),
            ("BH-403", "Ashwagandha & Marine Collagen", "Beauty & Health", 2499, 620, 0.04),
        ]

        channels = ["Organic Search", "Paid Ads", "Email", "Social Media"]
        customers = []
        for i in range(250):
            st_name = rng.choices(state_choices, weights=state_weights, k=1)[0]
            lat, lon = STATE_COORDS[st_name]
            customers.append({
                "customer_id": f"CUST-{1001 + i}",
                "customer_name": f"Customer {1001 + i}",
                "state": st_name,
                "lat": lat,
                "lon": lon,
                "channel": rng.choices(channels, weights=[35, 30, 20, 15], k=1)[0],
            })

        start_date = date(2025, 7, 1)
        for i in range(2500):
            order_dt = start_date + timedelta(days=rng.randint(0, 364))
            cust = rng.choice(customers)
            sku, prod_name, cat, unit_price, unit_cogs, ret_prob = rng.choice(skus)
            qty = rng.choices([1, 2, 3], weights=[74, 20, 6], k=1)[0]
            disc = (
                rng.choices([0.05, 0.10, 0.15], weights=[30, 40, 30], k=1)[0]
                if order_dt.month in (10, 11, 12)
                else rng.choices([0.0, 0.05, 0.10], weights=[65, 25, 10], k=1)[0]
            )
            net_rev = round(unit_price * qty * (1 - disc), 2)
            cogs = round(unit_cogs * qty, 2)
            gross_profit = round(net_rev - cogs, 2)
            roll = rng.random()
            status = "Returned" if roll < ret_prob else ("Cancelled" if roll < ret_prob + 0.03 else "Delivered")
            cid = cust["customer_id"]

            if status == "Delivered":
                if cid not in cust_stats:
                    cust_stats[cid] = {"last_date": order_dt, "freq": 0, "monetary": 0.0}
                if order_dt > cust_stats[cid]["last_date"]:
                    cust_stats[cid]["last_date"] = order_dt
                cust_stats[cid]["freq"] += 1
                cust_stats[cid]["monetary"] += net_rev

            orders.append({
                "order_id": f"SO-{10001 + i}",
                "order_date": order_dt.isoformat(),
                "year_month": order_dt.strftime("%Y-%m"),
                "quarter": f"Q{(order_dt.month - 1) // 3 + 1}",
                "customer_id": cid,
                "customer_name": cust["customer_name"],
                "state": cust["state"],
                "lat": cust["lat"],
                "lon": cust["lon"],
                "channel": cust["channel"],
                "sku": sku,
                "product_name": prod_name,
                "category": cat,
                "quantity": qty,
                "discount_pct": round(disc * 100, 1),
                "net_revenue": net_rev,
                "cogs": cogs,
                "gross_profit": gross_profit,
                "status": status,
            })

    # Compute Customer RFM Segmentation
    snapshot_date = max((s["last_date"] for s in cust_stats.values()), default=date(2026, 7, 1)) + timedelta(days=1)
    rfm_rows = []
    for cid, st_data in cust_stats.items():
        recency = (snapshot_date - st_data["last_date"]).days
        freq = st_data["freq"]
        mon = round(st_data["monetary"], 2)

        r_score = 5 if recency <= 20 else (4 if recency <= 45 else (3 if recency <= 80 else (2 if recency <= 130 else 1)))
        f_score = 5 if freq >= 10 else (4 if freq >= 8 else (3 if freq >= 6 else (2 if freq >= 4 else 1)))
        m_score = 5 if mon >= 160000 else (4 if mon >= 115000 else (3 if mon >= 80000 else (2 if mon >= 45000 else 1)))
        avg_rfm = (r_score + f_score + m_score) / 3.0

        if avg_rfm >= 4.2:
            seg = "Champions"
        elif avg_rfm >= 3.4:
            seg = "Loyal Customers"
        elif r_score >= 3 and avg_rfm >= 2.6:
            seg = "Potential Loyalists"
        elif r_score <= 2 and freq >= 5:
            seg = "At Risk"
        else:
            seg = "Hibernating"

        rfm_rows.append((cid, recency, freq, mon, r_score, f_score, m_score, seg))

    rfm_lookup = {r[0]: (r[7], r[1]) for r in rfm_rows}

    with sqlite3.connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("DROP TABLE IF EXISTS fact_orders")
        cur.execute("DROP TABLE IF EXISTS dim_customer_rfm")

        cur.execute("""
            CREATE TABLE fact_orders (
                order_id TEXT PRIMARY KEY,
                order_date TEXT,
                year_month TEXT,
                quarter TEXT,
                customer_id TEXT,
                customer_name TEXT,
                state TEXT,
                lat REAL,
                lon REAL,
                channel TEXT,
                sku TEXT,
                product_name TEXT,
                category TEXT,
                quantity INTEGER,
                discount_pct REAL,
                net_revenue REAL,
                cogs REAL,
                gross_profit REAL,
                status TEXT,
                rfm_segment TEXT,
                recency_days INTEGER
            )
        """)

        cur.execute("""
            CREATE TABLE dim_customer_rfm (
                customer_id TEXT PRIMARY KEY,
                recency_days INTEGER,
                frequency INTEGER,
                monetary REAL,
                r_score INTEGER,
                f_score INTEGER,
                m_score INTEGER,
                rfm_segment TEXT
            )
        """)

        order_tuples = [
            (
                o["order_id"], o["order_date"], o["year_month"], o["quarter"],
                o["customer_id"], o["customer_name"], o["state"], o["lat"], o["lon"],
                o["channel"], o["sku"], o["product_name"], o["category"],
                o["quantity"], o["discount_pct"], o["net_revenue"], o["cogs"],
                o["gross_profit"], o["status"],
                rfm_lookup.get(o["customer_id"], ("Hibernating", 300))[0],
                rfm_lookup.get(o["customer_id"], ("Hibernating", 300))[1],
            )
            for o in orders
        ]

        cur.executemany("INSERT INTO fact_orders VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", order_tuples)
        cur.executemany("INSERT INTO dim_customer_rfm VALUES (?,?,?,?,?,?,?,?)", rfm_rows)
        apply_sql_views(conn)
        conn.commit()

    print(f"SUCCESS! Loaded {len(orders)} orders, {len(rfm_rows)} RFM profiles & SQL views into {db_path}")


if __name__ == "__main__":
    generate_and_load_db()