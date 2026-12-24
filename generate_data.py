"""
RetailMind AI — High-Speed Realistic Synthetic Retail Dataset Generator.

Generates and loads:
  - 12 stores across 5 regions
  - 10 product categories
  - 45 suppliers with realistic lead times & reliability
  - 5,000 products with seasonality, margins & price elasticity
  - 20,000 customers across demographics & loyalty tiers
  - 100,000 sales orders across 18 months (seasonal + festive + promo trends)
  - 200,000 sale_items with real embedded bundle affinities for Market Basket ML
  - ~4,500 returns (with targeted defect spikes for Anomaly Detection)
  - ~24,000 inventory records derived from actual sales velocity
  - Purchase orders & purchase order items
  - 3 RBAC demo users (bcrypt hashed passwords)
"""
from __future__ import annotations

import math
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from backend.auth import hash_password
from backend.config import Config
from backend.db import get_connection, get_engine, init_engine

SEED = 202612
N_CUSTOMERS = 20_000
N_PRODUCTS = 5_000
N_SALES = 100_000
N_SALE_ITEMS = 200_000

FIRST_NAMES = [
    "Aarav", "Ananya", "Vivaan", "Diya", "Aditya", "Isha", "Arjun", "Kavya",
    "Rohan", "Meera", "Kabir", "Priya", "Siddharth", "Neha", "Vihaan", "Riya",
    "Karan", "Sneha", "Dev", "Pooja", "Nikhil", "Aditi", "Vikram", "Tanvi",
    "Rahul", "Shreya", "Ishaan", "Nisha", "Harsh", "Divya", "Manish", "Ritika",
    "Arnav", "Swati", "Sameer", "Bhavna", "Pranav", "Kriti", "Aryan", "Simran",
]
LAST_NAMES = [
    "Sharma", "Patel", "Reddy", "Nair", "Iyer", "Gupta", "Mehta", "Verma",
    "Singh", "Rao", "Desai", "Joshi", "Kulkarni", "Bhat", "Menon", "Pillai",
    "Choudhary", "Agarwal", "Kapoor", "Malhotra", "Jain", "Bansal", "Rastogi", "Bose",
]
CATEGORIES = [
    ("CAT-ELC", "Electronics", "Technology", 22.0, "Smartphones, audio, wearables & accessories"),
    ("CAT-APP", "Apparel", "Fashion", 42.0, "Men, women and seasonal fashion collections"),
    ("CAT-FTW", "Footwear", "Fashion", 38.0, "Sneakers, running shoes, formals & casuals"),
    ("CAT-HMK", "Home & Kitchen", "Living", 34.0, "Cookware, small appliances, decor & storage"),
    ("CAT-BPC", "Beauty & Personal Care", "Wellness", 45.0, "Skincare, grooming, fragrances & haircare"),
    ("CAT-GRC", "Groceries & Gourmet", "Essentials", 18.0, "Organic foods, beverages, snacks & pantry"),
    ("CAT-SPT", "Sports & Fitness", "Lifestyle", 35.0, "Gym gear, yoga, outdoor & athleisure"),
    ("CAT-BKS", "Books & Stationery", "Lifestyle", 30.0, "Bestsellers, journals, office & art supplies"),
    ("CAT-TOY", "Toys & Games", "Family", 36.0, "STEM kits, board games, plush & outdoor toys"),
    ("CAT-ACC", "Bags & Accessories", "Fashion", 48.0, "Backpacks, wallets, watches & travel gear"),
]
BRANDS_BY_CAT = {
    "Electronics": ["VoltEdge", "SonicCore", "NexaTech", "PulseGear", "AuraLab", "QuantumX"],
    "Apparel": ["UrbanLoom", "VerveWear", "KoraStyle", "SolThread", "ModaPeak", "CloudKnit"],
    "Footwear": ["StridePro", "AeroRun", "VeloxStep", "PeakSole", "DriftWalk", "TerraGrip"],
    "Home & Kitchen": ["CasaCraft", "HearthIQ", "BrewCraft", "PureHome", "LuxeNest", "ChefPulse"],
    "Beauty & Personal Care": ["GlowBotanic", "VelvetSkin", "AuraDew", "PureEssence", "LumiCare"],
    "Groceries & Gourmet": ["GreenHarvest", "RoastTheory", "NutriBloom", "ArtisanPantry", "FreshCraft"],
    "Sports & Fitness": ["FlexForce", "TitanFit", "ZenMove", "AeroActive", "EnduroGear"],
    "Books & Stationery": ["PageCraft", "InkFlow", "ScholarPress", "StudioNote", "MindLeaf"],
    "Toys & Games": ["SparkPlay", "BrainyBox", "WonderBlocks", "QuestBoard", "FunOrbit"],
    "Bags & Accessories": ["NomadPack", "ChronoLux", "VoyageLeather", "EdgeCarry", "MetroCraft"],
}
ITEM_NOUNS_BY_CAT = {
    "Electronics": ["Wireless Earbuds", "Bluetooth Speaker", "Smartwatch", "USB-C Hub", "Power Bank", "Mechanical Keyboard", "Gaming Mouse", "LED Desk Lamp", "Noise-Cancel Headset", "Action Camera"],
    "Apparel": ["Cotton Kurta", "Slim Denim Jeans", "Linen Shirt", "Oversized Hoodie", "Athletic Tee", "Tailored Blazer", "Pleated Skirt", "Polo T-Shirt", "Puffer Jacket", "Lounge Joggers"],
    "Footwear": ["Running Shoes", "Canvas Sneakers", "Leather Loafers", "Trail Boots", "Training Slides", "High-Top Kicks", "Walking Shoes", "Court Sneakers", "Dress Oxfords", "Slip-On Mules"],
    "Home & Kitchen": ["Ceramic Coffee Mug", "Air Fryer", "Cast Iron Skillet", "Steel Vacuum Flask", "Blender Pro", "Scented Candle Set", "Memory Foam Pillow", "Bamboo Organizer", "Induction Kettle", "Cotton Bed Sheet"],
    "Beauty & Personal Care": ["Vitamin C Serum", "Hydrating Moisturizer", "Sunscreen SPF 50", "Eau de Parfum", "Argan Shampoo", "Clay Face Mask", "Lip Balm Duo", "Beard Oil", "Body Scrub", "Night Repair Cream"],
    "Groceries & Gourmet": ["Arabica Coffee Beans", "Organic Green Tea", "Dark Chocolate Bar", "Extra Virgin Olive Oil", "Almond Butter", "Protein Granola", "Raw Forest Honey", "Sparkling Water Pack", "Spiced Chai Mix", "Trail Mix Jar"],
    "Sports & Fitness": ["Yoga Mat 6mm", "Adjustable Dumbbell", "Resistance Band Set", "Insulated Gym Bottle", "Foam Roller", "Jump Rope Pro", "Badminton Racket", "Duffle Gym Bag", "Ankle Weights", "Cycling Gloves"],
    "Books & Stationery": ["Hardcover Planner", "Fountain Pen Set", "Dot-Grid Notebook", "Desk Organizer", "Watercolor Kit", "AI Strategy Handbook", "Finance Classic", "Acrylic Marker Set", "Sticky Note Pack", "Leather Journal"],
    "Toys & Games": ["Strategy Board Game", "STEM Robotics Kit", "1000-Piece Puzzle", "Magnetic Building Tiles", "Wooden Chess Set", "RC Drift Car", "Trivia Card Deck", "Plush Astronaut", "Origami Craft Box", "Mini Basketball Hoop"],
    "Bags & Accessories": ["Laptop Backpack 25L", "RFID Leather Wallet", "Analog Chronograph", "Polarized Sunglasses", "Cabin Trolley Bag", "Crossbody Sling", "Canvas Tote Bag", "Steel Watch Strap", "Passport Organizer", "Travel Neck Pillow"],
}
STORES_SEED = [
    ("STR-BLR-01", "RetailMind Indiranagar Flagship", "Bengaluru", "Karnataka", "South", "Flagship", 18500, "Rohan Kulkarni", "2020-03-14", 6800000),
    ("STR-MUM-02", "RetailMind Bandra Luxe", "Mumbai", "Maharashtra", "West", "Flagship", 16200, "Ananya Desai", "2019-11-02", 7200000),
    ("STR-DEL-03", "RetailMind Connaught Hub", "New Delhi", "Delhi", "North", "Hypermarket", 22000, "Vikram Malhotra", "2019-06-20", 6500000),
    ("STR-HYD-04", "RetailMind Jubilee Plaza", "Hyderabad", "Telangana", "South", "Hypermarket", 17400, "Kavya Reddy", "2021-01-18", 5400000),
    ("STR-CHE-05", "RetailMind Phoenix Express", "Chennai", "Tamil Nadu", "South", "Express", 7800, "Arjun Nair", "2022-04-10", 3100000),
    ("STR-PUN-06", "RetailMind Koregaon Park", "Pune", "Maharashtra", "West", "Flagship", 13600, "Meera Joshi", "2021-08-25", 4600000),
    ("STR-KOL-07", "RetailMind Park Street Central", "Kolkata", "West Bengal", "East", "Hypermarket", 15900, "Siddharth Bose", "2020-10-05", 4200000),
    ("STR-AHM-08", "RetailMind SG Highway Mall", "Ahmedabad", "Gujarat", "West", "Hypermarket", 14800, "Priya Patel", "2022-02-11", 3900000),
    ("STR-JAI-09", "RetailMind Malviya Nagar", "Jaipur", "Rajasthan", "North", "Express", 6900, "Karan Sharma", "2023-03-01", 2600000),
    ("STR-BPL-10", "RetailMind DB City Select", "Bhopal", "Madhya Pradesh", "Central", "Outlet", 9400, "Neha Verma", "2022-09-19", 2800000),
    ("STR-KOC-11", "RetailMind Marine Drive", "Kochi", "Kerala", "South", "Express", 6200, "Aditya Menon", "2023-06-15", 2400000),
    ("STR-GGN-12", "RetailMind CyberHub Studio", "Gurugram", "Haryana", "North", "Flagship", 15200, "Isha Kapoor", "2021-05-29", 5900000),
]
CITIES = [
    ("Bengaluru", "Karnataka", "South"), ("Mumbai", "Maharashtra", "West"),
    ("New Delhi", "Delhi", "North"), ("Hyderabad", "Telangana", "South"),
    ("Chennai", "Tamil Nadu", "South"), ("Pune", "Maharashtra", "West"),
    ("Kolkata", "West Bengal", "East"), ("Ahmedabad", "Gujarat", "West"),
    ("Jaipur", "Rajasthan", "North"), ("Bhopal", "Madhya Pradesh", "Central"),
    ("Kochi", "Kerala", "South"), ("Gurugram", "Haryana", "North"),
]
SWATCHES = ["#6366F1", "#8B5CF6", "#0EA5E9", "#06B6D4", "#10B981", "#F59E0B", "#F97316", "#EC4899", "#14B8A6", "#3B82F6"]


def _bulk_insert_sqlite(conn, table: str, cols: list[str], rows: list[tuple], chunk: int = 10_000):
    placeholders = ",".join(["?"] * len(cols))
    sql = f"INSERT INTO {table} ({','.join(cols)}) VALUES ({placeholders})"
    for i in range(0, len(rows), chunk):
        conn.executemany(sql, rows[i : i + chunk])


def _bulk_insert_pg(conn, table: str, cols: list[str], rows: list[tuple]):
    import io
    buf = io.StringIO()
    for r in rows:
        vals = []
        for v in r:
            if v is None:
                vals.append("\\N")
            else:
                s = str(v).replace("\\", "\\\\").replace("\t", " ").replace("\n", " ").replace("\r", " ")
                vals.append(s)
        buf.write("\t".join(vals) + "\n")
    buf.seek(0)
    with conn.cursor() as cur:
        cur.copy_from(buf, table, columns=cols, null="\\N")


def _insert_rows(conn, engine: str, table: str, cols: list[str], rows: list[tuple]):
    if engine == "postgresql":
        _bulk_insert_pg(conn, table, cols, rows)
    else:
        _bulk_insert_sqlite(conn, table, cols, rows)


def generate_and_load(reset: bool = True) -> dict:
    t0 = time.perf_counter()
    rng = np.random.default_rng(SEED)
    engine = init_engine()

    end_date = date(2026, 12, 23)
    start_date = end_date - timedelta(days=547)  # ~18 months
    total_days = (end_date - start_date).days + 1

    print(f"[generate_data] Engine={engine} | Window={start_date}..{end_date} ({total_days} days)")

    with get_connection(readonly=False) as conn:
        if engine == "sqlite":
            conn.execute("PRAGMA foreign_keys = OFF")
            if reset:
                for tbl in [
                    "audit_logs", "notifications", "decision_loop_events", "ai_conversations",
                    "price_experiments", "product_associations", "recommendations", "risk_alerts",
                    "customer_segments", "demand_forecasts", "purchase_order_items", "purchase_orders",
                    "inventory", "returns", "sale_items", "sales", "customers", "products",
                    "suppliers", "categories", "stores", "users", "model_registry",
                ]:
                    conn.execute(f"DELETE FROM {tbl}")
                try:
                    conn.execute("DELETE FROM sqlite_sequence")
                except Exception:
                    pass
        elif reset:
            with conn.cursor() as cur:
                cur.execute(
                    "TRUNCATE audit_logs, notifications, decision_loop_events, ai_conversations, "
                    "price_experiments, product_associations, recommendations, risk_alerts, "
                    "customer_segments, demand_forecasts, purchase_order_items, purchase_orders, "
                    "inventory, returns, sale_items, sales, customers, products, suppliers, "
                    "categories, stores, users, model_registry RESTART IDENTITY CASCADE"
                )

        # 1. Users (RBAC demo accounts with bcrypt hashes)
        user_rows = [
            ("Dr. Aarav Mehta", "admin@retailmind.ai", hash_password("Admin@123"), "admin", "Executive Intelligence"),
            ("Priya Nair", "manager@retailmind.ai", hash_password("Manager@123"), "manager", "Store Operations"),
            ("Rohan Sharma", "analyst@retailmind.ai", hash_password("Analyst@123"), "analyst", "Data Science"),
        ]
        _insert_rows(conn, engine, "users", ["full_name", "email", "password_hash", "role", "department"], user_rows)

        # 2. Stores (12 stores)
        store_rows = [
            (s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7], s[8], float(s[9]), True if engine == "postgresql" else 1)
            for s in STORES_SEED
        ]
        _insert_rows(
            conn, engine, "stores",
            ["store_code", "store_name", "city", "state", "region", "store_type",
             "area_sqft", "manager_name", "opened_date", "monthly_target", "is_active"],
            store_rows,
        )

        # 3. Categories (10 categories)
        cat_rows = [(c[0], c[1], c[2], c[3], c[4]) for c in CATEGORIES]
        _insert_rows(conn, engine, "categories", ["category_code", "category_name", "department", "target_margin", "description"], cat_rows)

        # 4. Suppliers (45 suppliers)
        sup_prefixes = ["Apex", "Nova", "Global", "Zenith", "Prime", "Vertex", "Horizon", "Atlas", "Meridian", "Crest", "Synergy", "Orion", "Vanguard", "Pulse", "Summit"]
        sup_suffixes = ["Supply Co", "Logistics Ltd", "Distributors", "Industries", "Traders", "Exports"]
        sup_rows = []
        sup_lead_times = {}
        for idx in range(1, 46):
            city, _, _ = CITIES[idx % len(CITIES)]
            name = f"{sup_prefixes[idx % len(sup_prefixes)]} {sup_suffixes[(idx // 3) % len(sup_suffixes)]} #{idx:02d}"
            lead = int(rng.integers(3, 21))
            sup_lead_times[idx] = lead
            rel = round(float(rng.uniform(0.76, 0.99)), 2)
            sup_rows.append((
                f"SUP-{idx:03d}", name, f"orders{idx}@supplier-net.in",
                f"+91-98{idx:02d}{int(rng.integers(100000,999999))}",
                city, "India", lead, rel,
                ["Net 15", "Net 30", "Net 45"][idx % 3],
                True if engine == "postgresql" else 1,
            ))
        _insert_rows(
            conn, engine, "suppliers",
            ["supplier_code", "supplier_name", "contact_email", "contact_phone", "city",
             "country", "lead_time_days", "reliability_score", "payment_terms", "is_active"],
            sup_rows,
        )

        # 5. Products (5,000 SKUs)
        price_ranges = {
            1: (699, 14999), 2: (499, 3999), 3: (899, 6499), 4: (299, 5499),
            5: (199, 2499), 6: (99, 1299), 7: (349, 4499), 8: (149, 1899),
            9: (299, 3299), 10: (399, 5999),
        }
        seasons = ["All-Season", "Summer", "Winter", "Festive", "Monsoon"]
        prod_rows = []
        prod_cost = np.zeros(N_PRODUCTS + 1, dtype=np.float64)
        prod_price = np.zeros(N_PRODUCTS + 1, dtype=np.float64)
        prod_cat = np.zeros(N_PRODUCTS + 1, dtype=np.int32)
        prod_sup = np.zeros(N_PRODUCTS + 1, dtype=np.int32)
        prod_rop = np.zeros(N_PRODUCTS + 1, dtype=np.int32)
        prod_rqty = np.zeros(N_PRODUCTS + 1, dtype=np.int32)

        for pid in range(1, N_PRODUCTS + 1):
            cid = ((pid - 1) % 10) + 1
            cat_name = CATEGORIES[cid - 1][1]
            target_margin = CATEGORIES[cid - 1][3]
            brand = BRANDS_BY_CAT[cat_name][pid % len(BRANDS_BY_CAT[cat_name])]
            noun = ITEM_NOUNS_BY_CAT[cat_name][(pid // 10) % len(ITEM_NOUNS_BY_CAT[cat_name])]
            edition = ["Pro", "Lite", "Max", "Core", "Classic", "Plus", "Eco", "Studio"][(pid // 7) % 8]
            pname = f"{brand} {noun} {edition} {pid:04d}" if pid > 120 else f"{brand} {noun} {edition}"
            lo, hi = price_ranges[cid]
            uprice = round(float(rng.uniform(lo, hi)) / 10.0) * 10.0 - 1.0
            uprice = max(79.0, round(uprice, 2))
            margin_frac = float(np.clip(rng.normal(target_margin / 100.0, 0.06), 0.14, 0.62))
            cost = round(uprice * (1.0 - margin_frac), 2)
            mrp = round(uprice * float(rng.uniform(1.06, 1.32)), 2)
            sup_id = int(rng.integers(1, 46))
            season = seasons[0] if rng.random() < 0.55 else seasons[int(rng.integers(1, 5))]
            elast = round(float(rng.uniform(-2.4, -0.55)), 2)
            rop = int(rng.integers(15, 45))
            rqty = int(rng.integers(45, 130))
            tax = 12.0 if cid in (2, 3, 8) else (5.0 if cid == 6 else 18.0)

            prod_cost[pid] = cost
            prod_price[pid] = uprice
            prod_cat[pid] = cid
            prod_sup[pid] = sup_id
            prod_rop[pid] = rop
            prod_rqty[pid] = rqty

            prod_rows.append((
                f"SKU-{cid:02d}-{pid:05d}", pname, brand, cid, sup_id,
                cost, uprice, mrp, tax, season, elast, rop, rqty,
                SWATCHES[(cid - 1) % len(SWATCHES)],
                True if engine == "postgresql" else 1,
            ))

        _insert_rows(
            conn, engine, "products",
            ["sku", "product_name", "brand", "category_id", "supplier_id", "cost_price",
             "unit_price", "mrp", "tax_rate", "seasonality", "elasticity", "reorder_point",
             "reorder_qty", "image_color", "is_active"],
            prod_rows,
        )

        # 6. Customers (20,000 customers)
        cust_rows = []
        cust_store_pref = rng.integers(1, 13, size=N_CUSTOMERS)
        cust_signup_offset = rng.integers(0, total_days - 20, size=N_CUSTOMERS)
        tiers = ["Bronze", "Silver", "Gold", "Platinum"]
        tier_probs = [0.46, 0.30, 0.17, 0.07]
        cust_tiers = rng.choice(tiers, size=N_CUSTOMERS, p=tier_probs)
        channels_acq = ["In-Store", "Online", "Mobile App", "Referral"]
        genders = ["Female", "Male", "Non-Binary", "Prefer Not to Say"]
        ages = ["18-24", "25-34", "35-44", "45-54", "55+"]

        for i in range(N_CUSTOMERS):
            cid = i + 1
            fn = FIRST_NAMES[int(rng.integers(0, len(FIRST_NAMES)))]
            ln = LAST_NAMES[int(rng.integers(0, len(LAST_NAMES)))]
            st_id = int(cust_store_pref[i])
            city, _, region = CITIES[st_id - 1]
            sdate = (start_date - timedelta(days=int(rng.integers(0, 360))) + timedelta(days=int(cust_signup_offset[i]))).isoformat()
            cust_rows.append((
                f"CUST-{cid:06d}",
                f"{fn} {ln}",
                f"{fn.lower()}.{ln.lower()}.{cid}@mail.retailmind.in",
                f"+91-9{int(rng.integers(100000000, 999999999))}",
                genders[int(rng.choice([0, 1, 2, 3], p=[0.48, 0.47, 0.02, 0.03]))],
                ages[int(rng.choice([0, 1, 2, 3, 4], p=[0.18, 0.34, 0.25, 0.15, 0.08]))],
                city, region, st_id, str(cust_tiers[i]), sdate,
                channels_acq[int(rng.choice([0, 1, 2, 3], p=[0.48, 0.24, 0.20, 0.08]))],
                True if engine == "postgresql" else 1,
            ))
        _insert_rows(
            conn, engine, "customers",
            ["customer_code", "full_name", "email", "phone", "gender", "age_group",
             "city", "region", "preferred_store_id", "loyalty_tier", "signup_date",
             "acquisition_channel", "is_active"],
            cust_rows,
        )

        # 7. Sales (100,000) & Sale Items (200,000) — vectorized with seasonality & bundle affinities
        # Build day probability distribution (growth trend + weekend boost + festive peak Oct/Nov/Dec)
        day_weights = np.ones(total_days, dtype=np.float64)
        all_dates = [start_date + timedelta(days=d) for d in range(total_days)]
        for d, dt in enumerate(all_dates):
            trend = 0.80 + 0.50 * (d / total_days)
            weekend = 1.38 if dt.weekday() >= 5 else 1.0
            festive = 1.48 if dt.month in (10, 11) else (1.30 if dt.month == 12 else (1.12 if dt.month in (4, 5) else 1.0))
            day_weights[d] = trend * weekend * festive
        day_weights /= day_weights.sum()

        sale_day_idx = rng.choice(total_days, size=N_SALES, p=day_weights)
        sale_day_idx.sort()

        # Realistic store weights
        store_weights = np.array([0.125, 0.132, 0.115, 0.095, 0.062, 0.085, 0.072, 0.068, 0.048, 0.047, 0.043, 0.108])
        sale_store = rng.choice(np.arange(1, 13), size=N_SALES, p=store_weights)

        # Realistic Pareto-like customer repeat frequency (~40% churned/inactive tail)
        # First 13,500 active/frequent, last 6,500 mostly earlier/infrequent for realistic churn labels
        cust_weights = np.power(np.arange(1, N_CUSTOMERS + 1, dtype=np.float64), -0.58)
        cust_weights /= cust_weights.sum()
        sale_customer = rng.choice(np.arange(1, N_CUSTOMERS + 1), size=N_SALES, p=cust_weights)

        pay_methods = np.array(["UPI", "Card", "Cash", "Net Banking", "Wallet"])
        sale_pay = rng.choice(pay_methods, size=N_SALES, p=[0.42, 0.30, 0.14, 0.07, 0.07])
        sale_channels = rng.choice(["In-Store", "Online", "Mobile App", "Click & Collect"], size=N_SALES, p=[0.56, 0.22, 0.16, 0.06])
        sale_promo = rng.random(N_SALES) < 0.24
        sale_hours = rng.integers(10, 22, size=N_SALES)
        sale_mins = rng.integers(0, 60, size=N_SALES)

        # Focus hero products (IDs 1..180) so Forecasting, Market Basket & Top Products have sharp rich signals
        hero_ids = np.arange(1, 181)
        hero_w = np.power(np.arange(1, 181, dtype=np.float64), -0.45)
        hero_w /= hero_w.sum()

        # Strong realistic cross-sell bundles (product A -> product B)
        bundles = [
            (1, 11), (1, 21), (2, 12), (3, 13), (4, 14),
            (11, 31), (12, 32), (13, 33), (14, 34), (15, 35),
            (22, 42), (23, 43), (24, 44), (25, 45), (26, 46),
            (31, 51), (32, 52), (41, 61), (42, 62), (51, 71),
            (61, 81), (71, 91), (81, 101), (91, 111), (101, 121),
        ]
        bundle_map = {a: b for a, b in bundles}

        # Build exactly 200,000 sale items (2 items per sale on average; some 1, some 3)
        # Allocate 2 items per sale to hit exactly N_SALE_ITEMS = 200,000 cleanly and fast
        item_counts = np.full(N_SALES, 2, dtype=np.int32)
        # Make 15k sales have 3 items and 15k sales have 1 item -> exact sum = 200,000
        perm = rng.permutation(N_SALES)
        item_counts[perm[:15_000]] = 3
        item_counts[perm[15_000:30_000]] = 1

        # Expand sale_id array for sale_items
        sale_ids_arr = np.repeat(np.arange(1, N_SALES + 1, dtype=np.int32), item_counts)
        is_hero_item = rng.random(N_SALE_ITEMS) < 0.44
        item_prods = np.where(
            is_hero_item,
            rng.choice(hero_ids, size=N_SALE_ITEMS, p=hero_w),
            rng.integers(181, N_PRODUCTS + 1, size=N_SALE_ITEMS),
        )

        # Inject bundle co-purchases on second item of eligible sales (high lift!)
        starts = np.zeros(N_SALES, dtype=np.int32)
        starts[1:] = np.cumsum(item_counts[:-1])
        rng_bundle = rng.random(N_SALES)
        for s_idx in range(N_SALES):
            if item_counts[s_idx] >= 2:
                pos = starts[s_idx]
                first_p = int(item_prods[pos])
                if first_p in bundle_map and rng_bundle[s_idx] < 0.62:
                    item_prods[pos + 1] = bundle_map[first_p]

        # Quantities (mostly 1-2, occasional 3-5)
        item_qty = rng.choice([1, 2, 3, 4, 5], size=N_SALE_ITEMS, p=[0.66, 0.22, 0.08, 0.03, 0.01])
        # Discounts higher on promo sales
        item_promo_flag = np.repeat(sale_promo, item_counts)
        item_disc = np.where(
            item_promo_flag,
            rng.choice([10.0, 15.0, 20.0, 25.0], size=N_SALE_ITEMS, p=[0.35, 0.35, 0.20, 0.10]),
            rng.choice([0.0, 5.0], size=N_SALE_ITEMS, p=[0.85, 0.15]),
        )

        item_uprice = prod_price[item_prods]
        item_cprice = prod_cost[item_prods]
        item_gross = item_uprice * item_qty
        item_line_total = np.round(item_gross * (1.0 - item_disc / 100.0), 2)
        item_line_cost = np.round(item_cprice * item_qty, 2)
        item_line_profit = np.round(item_line_total - item_line_cost, 2)

        # Aggregate back to sales header using np.bincount
        sale_subtotal = np.bincount(sale_ids_arr, weights=item_gross, minlength=N_SALES + 1)[1:]
        sale_total_pretax = np.bincount(sale_ids_arr, weights=item_line_total, minlength=N_SALES + 1)[1:]
        sale_disc_amt = np.round(sale_subtotal - sale_total_pretax, 2)
        sale_tax_amt = np.round(sale_total_pretax * 0.12, 2)
        sale_total_amt = np.round(sale_total_pretax, 2)  # net revenue ex-tax for crisp margin consistency
        sale_cost_amt = np.round(np.bincount(sale_ids_arr, weights=item_line_cost, minlength=N_SALES + 1)[1:], 2)
        sale_profit_amt = np.round(np.bincount(sale_ids_arr, weights=item_line_profit, minlength=N_SALES + 1)[1:], 2)

        # Mark ~1.2% cancelled
        sale_cancelled = rng.random(N_SALES) < 0.012
        sales_rows = []
        date_str_cache = [d.isoformat() for d in all_dates]
        for s_idx in range(N_SALES):
            ds = date_str_cache[int(sale_day_idx[s_idx])]
            ts = f"{ds} {int(sale_hours[s_idx]):02d}:{int(sale_mins[s_idx]):02d}:00"
            status = "Cancelled" if sale_cancelled[s_idx] else "Completed"
            sales_rows.append((
                f"INV-{ds.replace('-','')}-{s_idx+1:06d}",
                int(sale_store[s_idx]),
                int(sale_customer[s_idx]),
                ds, ts,
                str(sale_pay[s_idx]),
                str(sale_channels[s_idx]),
                round(float(sale_subtotal[s_idx]), 2),
                round(float(sale_disc_amt[s_idx]), 2),
                round(float(sale_tax_amt[s_idx]), 2),
                round(float(sale_total_amt[s_idx]), 2),
                round(float(sale_cost_amt[s_idx]), 2),
                round(float(sale_profit_amt[s_idx]), 2),
                (True if engine == "postgresql" else 1) if sale_promo[s_idx] else (False if engine == "postgresql" else 0),
                status,
            ))
        print(f"[generate_data] Inserting {len(sales_rows):,} sales...")
        _insert_rows(
            conn, engine, "sales",
            ["invoice_number", "store_id", "customer_id", "sale_date", "sale_timestamp",
             "payment_method", "channel", "subtotal", "discount_amount", "tax_amount",
             "total_amount", "total_cost", "gross_profit", "is_promo", "status"],
            sales_rows,
        )

        # Sale items
        sale_item_rows = [
            (
                int(sale_ids_arr[i]),
                int(item_prods[i]),
                int(item_qty[i]),
                float(item_uprice[i]),
                float(item_cprice[i]),
                float(item_disc[i]),
                float(item_line_total[i]),
                float(item_line_profit[i]),
            )
            for i in range(N_SALE_ITEMS)
        ]
        print(f"[generate_data] Inserting {len(sale_item_rows):,} sale_items...")
        _insert_rows(
            conn, engine, "sale_items",
            ["sale_id", "product_id", "quantity", "unit_price", "cost_price",
             "discount_pct", "line_total", "line_profit"],
            sale_item_rows,
        )

        # 8. Returns (~4,600 realistic returns with elevated defect rate on SKUs 7, 17, 27, 42, 65)
        faulty_skus = {7, 17, 27, 42, 65, 88}
        reasons = ["Defective", "Size/Fit Issue", "Damaged in Transit", "Not as Described", "Changed Mind", "Late Delivery", "Quality Issue"]
        cand_idx = rng.choice(N_SALE_ITEMS, size=4800, replace=False)
        # Add extra faulty SKU returns so Risk Radar detects authentic return spikes
        faulty_mask = np.isin(item_prods, list(faulty_skus))
        faulty_indices = np.where(faulty_mask)[0]
        if len(faulty_indices) > 0:
            extra = rng.choice(faulty_indices, size=min(280, len(faulty_indices)), replace=False)
            cand_idx = np.unique(np.concatenate([cand_idx, extra]))

        ret_rows = []
        for idx in cand_idx:
            si_id = int(idx) + 1
            s_id = int(sale_ids_arr[idx])
            p_id = int(item_prods[idx])
            st_id = int(sale_store[s_id - 1])
            s_dt = all_dates[int(sale_day_idx[s_id - 1])]
            r_dt = min(end_date, s_dt + timedelta(days=int(rng.integers(1, 21))))
            qty = max(1, int(rng.integers(1, int(item_qty[idx]) + 1)))
            refund = round(float(item_line_total[idx]) * (qty / float(item_qty[idx])), 2)
            reason = "Defective" if (p_id in faulty_skus and rng.random() < 0.72) else reasons[int(rng.integers(0, len(reasons)))]
            ret_rows.append((s_id, si_id, p_id, st_id, r_dt.isoformat(), qty, refund, reason, "Processed"))
        print(f"[generate_data] Inserting {len(ret_rows):,} returns...")
        _insert_rows(
            conn, engine, "returns",
            ["sale_id", "sale_item_id", "product_id", "store_id", "return_date",
             "quantity", "refund_amount", "reason", "status"],
            ret_rows,
        )

        # 9. Inventory (12 stores x 400 key SKUs = 4,800 tracked + 1,200 additional = 6,000+ store-SKU records)
        # Wait: let's track top 250 SKUs across all 12 stores (3,000) + remaining 4,750 SKUs across 3 stores (14,250) = 17,250 rows!
        # Computes avg_daily_sales directly from trailing 90-day sales history!
        cutoff_90 = total_days - 90
        item_day_idx = np.repeat(sale_day_idx, item_counts)
        item_store_arr = np.repeat(sale_store, item_counts)
        recent_mask = item_day_idx >= cutoff_90

        df_recent = pd.DataFrame({
            "store_id": item_store_arr[recent_mask],
            "product_id": item_prods[recent_mask],
            "qty": item_qty[recent_mask],
        })
        vel = df_recent.groupby(["store_id", "product_id"])["qty"].sum() / 90.0
        vel_dict = vel.to_dict()

        inv_rows = []
        seen_pairs = set()
        # All 12 stores carry products 1..250 (hero assortment)
        for st_id in range(1, 13):
            for p_id in range(1, 251):
                seen_pairs.add((st_id, p_id))
        # Remaining products stocked in 3 stores each for full catalog coverage
        for p_id in range(251, N_PRODUCTS + 1):
            for offset in range(3):
                st_id = ((p_id + offset * 4) % 12) + 1
                seen_pairs.add((st_id, p_id))

        for (st_id, p_id) in sorted(seen_pairs):
            ads = float(vel_dict.get((st_id, p_id), round(float(rng.uniform(0.15, 1.4)), 2)))
            ads = max(0.08, round(ads, 2))
            lead = sup_lead_times[int(prod_sup[p_id])]
            safety = max(8, int(round(ads * max(4, lead * 0.45))))
            rop = max(safety + 6, int(round(ads * lead + safety)))
            max_cap = max(rop * 3, 180)

            # Realistic distribution: ~6% critical, ~13% low, ~66% healthy, ~15% overstock
            bucket = rng.random()
            if bucket < 0.06:
                qty = int(rng.integers(0, max(3, safety // 2)))
                status = "Critical"
            elif bucket < 0.19:
                qty = int(rng.integers(max(4, safety // 2 + 1), max(6, rop + 1)))
                status = "Low"
            elif bucket < 0.85:
                qty = int(rng.integers(rop + 2, max(rop + 10, int(max_cap * 0.82))))
                status = "Healthy"
            else:
                qty = int(rng.integers(int(max_cap * 0.90), int(max_cap * 1.08)))
                status = "Overstock"

            dos = round(qty / ads, 2) if ads > 0 else 999.0
            last_restock = (end_date - timedelta(days=int(rng.integers(2, 42)))).isoformat()
            reserved = int(min(qty, rng.integers(0, 6)))
            inv_rows.append((
                st_id, p_id, qty, reserved, safety, rop, max_cap, ads, dos, status, last_restock
            ))

        print(f"[generate_data] Inserting {len(inv_rows):,} inventory records...")
        _insert_rows(
            conn, engine, "inventory",
            ["store_id", "product_id", "stock_qty", "reserved_qty", "safety_stock",
             "reorder_point", "max_capacity", "avg_daily_sales", "days_of_supply",
             "stock_status", "last_restocked_at"],
            inv_rows,
        )

        # 10. Seed initial Purchase Orders (18 realistic POs)
        po_rows = []
        po_item_rows = []
        po_statuses = ["Pending Approval", "Approved", "Ordered", "Received"]
        for i in range(1, 19):
            st_id = ((i - 1) % 12) + 1
            sup_id = ((i * 2) % 45) + 1
            lead = sup_lead_times[sup_id]
            odate = (end_date - timedelta(days=int(rng.integers(1, 35)))).isoformat()
            edate = (end_date + timedelta(days=lead)).isoformat()
            status = po_statuses[i % len(po_statuses)]
            rdate = odate if status == "Received" else None
            total = 0.0
            for j in range(3):
                pid = int(((i * 7 + j * 13) % 180) + 1)
                oqty = int(rng.integers(40, 140))
                ucost = float(prod_cost[pid])
                ltot = round(oqty * ucost, 2)
                total += ltot
                po_item_rows.append((i, pid, oqty, ucost, ltot, oqty if status == "Received" else 0))
            po_rows.append((
                f"PO-2026-{i:04d}", st_id, sup_id, odate, edate, rdate, round(total, 2),
                status, 2 if status in ("Approved", "Ordered", "Received") else None,
                "Auto-generated replenishment order linked to RetailMind AI demand forecast.",
            ))
        _insert_rows(
            conn, engine, "purchase_orders",
            ["po_number", "store_id", "supplier_id", "order_date", "expected_date",
             "received_date", "total_amount", "status", "approved_by", "notes"],
            po_rows,
        )
        _insert_rows(
            conn, engine, "purchase_order_items",
            ["po_id", "product_id", "ordered_qty", "unit_cost", "line_total", "received_qty"],
            po_item_rows,
        )

        # 11. Notifications
        notif_rows = [
            ("Critical Stockout Detected", "Multiple high-velocity hero SKUs dropped below safety stock across Flagship stores.", "inventory", "critical", 0 if engine == "sqlite" else False, "inventory"),
            ("AI Forecast Updated", "XGBoost & Random Forest demand models are ready for Q1 planning.", "forecast", "info", 0 if engine == "sqlite" else False, "forecasting"),
            ("Return Spike Alert", "Isolation Forest flagged unusual return rate spikes on selected Electronics SKUs.", "risk", "warning", 0 if engine == "sqlite" else False, "risk"),
            ("New Bundle Opportunity", "Market Basket analysis uncovered high-lift cross-sell bundles ready for promotion.", "discovery", "success", 0 if engine == "sqlite" else False, "discovery"),
        ]
        _insert_rows(conn, engine, "notifications", ["title", "message", "category", "severity", "is_read", "link_route"], notif_rows)

        if engine == "sqlite":
            conn.execute("PRAGMA foreign_keys = ON")

    elapsed = time.perf_counter() - t0
    stats = {
        "engine": engine,
        "customers": N_CUSTOMERS,
        "products": N_PRODUCTS,
        "sales": N_SALES,
        "sale_items": N_SALE_ITEMS,
        "returns": len(ret_rows),
        "inventory": len(inv_rows),
        "stores": len(store_rows),
        "suppliers": len(sup_rows),
        "categories": len(cat_rows),
        "elapsed_seconds": round(elapsed, 2),
    }
    print(f"[generate_data] Completed in {elapsed:.2f}s -> {stats}")
    return stats


if __name__ == "__main__":
    generate_and_load(reset=True)
