"""
generate_samples.py - creates the 4 PRELOADED SAMPLE DATASETS (Option A: sample data + upload).

Real company data is confidential, so we generate realistic data with hidden patterns that the
AI must discover. Column names follow well-known public datasets, so you can later upload:
  * HR        -> IBM HR Analytics Employee Attrition dataset (Kaggle)
  * Sales     -> Superstore Sales dataset (Kaggle)

Hidden patterns planted on purpose (the dashboard should find them):
  HR        : overtime, low satisfaction, low income, frequent travel -> more attrition
  Finance   : expenses rise every month; ~1.5% of transactions are abnormally large;
              the IT and Marketing departments drift over their budgets
  Sales     : growth + festive-season peaks; 'Tables' and the 'East' region decline lately
  Inventory : a few products get a sudden demand spike in the latest month -> shortage risk

Run:  python sample_data/generate_samples.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent
rng = np.random.default_rng(7)
MONTHS = pd.date_range("2024-12-01", "2026-11-01", freq="MS")   # 24 months of history


# ------------------------------------------------------------------------------------------ HR
def make_hr(n=1470):
    dept = rng.choice(["Research & Development", "Sales", "Human Resources"], n, p=[0.65, 0.30, 0.05])
    roles = {"Research & Development": ["Research Scientist", "Laboratory Technician", "Manager"],
             "Sales": ["Sales Executive", "Sales Representative", "Manager"],
             "Human Resources": ["Human Resources", "Manager"]}
    age = rng.integers(18, 60, n)
    total_years = np.clip(age - 18 - rng.integers(0, 6, n), 0, 40)
    years_company = np.clip((total_years * rng.uniform(0.2, 1, n)).astype(int), 0, 40)
    df = pd.DataFrame({
        "EmployeeNumber": np.arange(1001, 1001 + n),
        "Age": age,
        "Gender": rng.choice(["Male", "Female"], n, p=[0.6, 0.4]),
        "Department": dept,
        "JobRole": [rng.choice(roles[d]) for d in dept],
        "BusinessTravel": rng.choice(["Non-Travel", "Travel_Rarely", "Travel_Frequently"], n, p=[0.1, 0.71, 0.19]),
        "DistanceFromHome": rng.integers(1, 30, n),
        "MonthlyIncome": np.clip(rng.normal(2500 + 420 * total_years, 2500), 1009, 19999).round(0),
        "OverTime": rng.choice(["Yes", "No"], n, p=[0.28, 0.72]),
        "JobSatisfaction": rng.integers(1, 5, n),
        "EnvironmentSatisfaction": rng.integers(1, 5, n),
        "WorkLifeBalance": rng.choice([1, 2, 3, 4], n, p=[0.06, 0.23, 0.61, 0.10]),
        "PercentSalaryHike": rng.integers(11, 26, n),
        "TotalWorkingYears": total_years,
        "YearsAtCompany": years_company,
        "YearsSinceLastPromotion": np.clip((years_company * rng.uniform(0, 0.7, n)).astype(int), 0, 15),
    })
    # hidden attrition logic (log-odds)
    z = (-4.6
         + 2.0 * (df.OverTime == "Yes")
         + 0.7 * (4 - df.JobSatisfaction) / 3 * 2
         + 0.5 * (4 - df.EnvironmentSatisfaction) / 3 * 2
         + 1.2 * (df.BusinessTravel == "Travel_Frequently")
         + 1.0 * (df.WorkLifeBalance == 1)
         + 1.2 * (df.MonthlyIncome < 3000)
         + 1.0 * (df.Age < 26)
         + 0.03 * df.DistanceFromHome
         - 0.06 * df.YearsAtCompany
         + 0.4 * (df.Department == "Sales"))
    df["Attrition"] = np.where(rng.random(n) < 1 / (1 + np.exp(-z)), "Yes", "No")
    return df


# ------------------------------------------------------------------------------------- FINANCE
def make_finance(per_month=125):
    shares = {"Operations": 0.28, "Marketing": 0.2, "IT": 0.17, "HR": 0.1, "Admin": 0.08, "Sales": 0.17}
    cats = {"Maintenance": 9000, "Travel": 6000, "Software": 12000, "Utilities": 7000,
            "Marketing": 15000, "Office Supplies": 2500, "Consulting": 20000}
    avg_txn = np.mean(list(cats.values())) * 1.06
    # monthly budget = typical monthly spend with ~45% headroom (IT & Marketing will drift past it)
    depts = {d: round(per_month * p * avg_txn * 1.45, -3) for d, p in shares.items()}
    rows, tid = [], 50001
    for m_i, month in enumerate(MONTHS):
        growth = 1 + 0.012 * m_i                                     # expenses creep up every month
        season = 1 + 0.12 * np.sin(2 * np.pi * (month.month - 3) / 12)
        for _ in range(per_month):
            d = rng.choice(list(shares), p=list(shares.values()))
            c = rng.choice(list(cats))
            drift = 1 + (0.03 * m_i if d in ("IT", "Marketing") else 0)   # these two overspend over time
            amount = cats[c] * rng.lognormal(0, 0.35) * growth * season * drift
            if rng.random() < 0.015:                                  # planted anomaly
                amount *= rng.uniform(4, 9)
            day = int(rng.integers(1, 29))
            rows.append({"TransactionID": f"TXN{tid}", "Date": month.replace(day=day).date(),
                         "Department": d, "Category": c, "Amount": round(amount, 2),
                         "Budget": depts[d], "PaymentType": rng.choice(["Bank Transfer", "Card", "Cheque", "Cash"],
                                                                      p=[0.55, 0.25, 0.12, 0.08])})
            tid += 1
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------- SALES
def make_sales(per_month=230):
    catalog = {"Technology": {"Phones": 520, "Laptops": 900, "Accessories": 120, "Copiers": 1400},
               "Furniture": {"Chairs": 350, "Tables": 600, "Bookcases": 450},
               "Office Supplies": {"Paper": 40, "Binders": 30, "Storage": 160, "Art": 25}}
    regions = ["North", "South", "East", "West", "Central"]
    rows, oid = [], 1
    for m_i, month in enumerate(MONTHS):
        growth = 1 + 0.015 * m_i
        festive = 1.35 if month.month in (10, 11) else 1.15 if month.month == 12 else 1.0
        n = int(per_month * growth * festive)
        for _ in range(n):
            cat = rng.choice(list(catalog), p=[0.35, 0.25, 0.40])
            sub = rng.choice(list(catalog[cat]))
            region = rng.choice(regions)
            months_left = len(MONTHS) - m_i
            if sub == "Tables" and months_left <= 5 and rng.random() < 0.18 * (6 - months_left):
                continue                                            # Tables sales fade out recently
            if region == "East" and months_left <= 4 and rng.random() < 0.15 * (5 - months_left):
                continue                                            # East region declines recently
            qty = int(rng.integers(1, 10))
            price = catalog[cat][sub] * rng.uniform(0.8, 1.2)
            sales = round(qty * price * rng.uniform(0.85, 1.0), 2)
            rows.append({"Order ID": f"ORD-{oid:06d}", "Order Date": month.replace(day=int(rng.integers(1, 29))).date(),
                         "Region": region, "Segment": rng.choice(["Consumer", "Corporate", "Home Office"], p=[0.52, 0.3, 0.18]),
                         "Category": cat, "Sub-Category": sub, "Quantity": qty, "Sales": sales,
                         "Profit": round(sales * rng.normal(0.14, 0.12), 2)})
            oid += 1
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------------- INVENTORY
def make_inventory():
    products = [
        ("P101", "LED Monitor 24in", "Electronics"), ("P102", "Wireless Mouse", "Electronics"),
        ("P103", "USB-C Hub", "Electronics"), ("P104", "Laptop Stand", "Electronics"),
        ("P105", "Office Chair", "Furniture"), ("P106", "Standing Desk", "Furniture"),
        ("P107", "Filing Cabinet", "Furniture"), ("P108", "A4 Paper Ream", "Stationery"),
        ("P109", "Gel Pen Box", "Stationery"), ("P110", "Sticky Notes", "Stationery"),
        ("P111", "Printer Toner", "Consumables"), ("P112", "Hand Sanitiser", "Consumables"),
        ("P113", "Coffee Beans 1kg", "Pantry"), ("P114", "Water Bottles", "Pantry"),
        ("P115", "Webcam HD", "Electronics"), ("P116", "Headset", "Electronics"),
        ("P117", "Whiteboard", "Furniture"), ("P118", "Notebook Pack", "Stationery"),
        ("P119", "Ink Cartridge", "Consumables"), ("P120", "Desk Lamp", "Furniture"),
    ]
    spikes = {"P103": 2.6, "P111": 2.3, "P116": 2.1}           # sudden demand jump in latest month
    warehouses = ["Chennai WH", "Bengaluru WH", "Mumbai WH"]
    rows = []
    for pid, name, cat in products:
        base = rng.integers(60, 400)
        lead = int(rng.integers(5, 25))
        reorder = int(base * (lead / 30) * 1.3)
        # how many months of stock this product is normally kept at (two products are run "lean")
        target_months = rng.uniform(0.75, 0.9) if pid in ("P106", "P117") else rng.uniform(1.4, 2.2)
        stock = int(base * target_months)
        wh = rng.choice(warehouses)
        for m_i, month in enumerate(MONTHS):
            seasonal = 1 + 0.25 * np.sin(2 * np.pi * (month.month - 7) / 12)   # festive peak Oct-Dec
            expected = base * (1 + 0.01 * m_i) * seasonal
            demand = expected * rng.normal(1, 0.06)
            if m_i == len(MONTHS) - 1 and pid in spikes:
                demand *= spikes[pid]
            demand = max(0, int(demand))
            received = max(0, int(expected * target_months * rng.uniform(0.95, 1.05)) - stock + int(expected))
            stock = max(0, stock + received - demand)
            rows.append({"Month": month.date(), "ProductID": pid, "ProductName": name, "Category": cat,
                         "Warehouse": wh, "UnitsSold": demand, "StockOnHand": stock,
                         "ReorderPoint": reorder, "LeadTimeDays": lead, "UnitCost": round(float(rng.uniform(2, 300)), 2)})
    return pd.DataFrame(rows)


def add_mess(df, cols, rate=0.01):
    """Make data realistically messy: a few blanks and a few duplicate rows (cleaned during preprocessing)."""
    df = df.copy()
    for c in cols:
        df.loc[rng.random(len(df)) < rate, c] = np.nan
    return pd.concat([df, df.sample(frac=0.005, random_state=1)], ignore_index=True)


if __name__ == "__main__":
    datasets = {
        "hr_employees.csv": add_mess(make_hr(), ["MonthlyIncome", "DistanceFromHome", "JobSatisfaction"]),
        "finance_transactions.csv": add_mess(make_finance(), ["Amount", "PaymentType"]),
        "sales_orders.csv": add_mess(make_sales(), ["Profit", "Segment"]),
        "inventory_stock.csv": make_inventory(),
    }
    for name, df in datasets.items():
        df.to_csv(OUT / name, index=False)
        print(f"{name:<26} {len(df):>6} rows, {df.shape[1]} columns")
