"""
schemas.py - what columns each department's dataset must have.

Different companies name columns differently ("Amount", "amt", "Transaction Amount"...), so each
column lists ALIASES. During upload we map whatever the file uses onto our standard names
(this is the "column mapping and validation" step).

type: "id" | "date" | "num" | "cat"
"""

DEPARTMENTS = {
    "hr": {"name": "HR Analysis", "short": "HR", "icon": "people", "entity": "employees",
           "techniques": ["Random Forest", "Logistic Regression", "Correlation analysis"]},
    "finance": {"name": "Finance Analysis", "short": "Finance", "icon": "cash-coin", "entity": "transactions",
                "techniques": ["Isolation Forest", "Linear Regression", "Robust z-score"]},
    "sales": {"name": "Sales Analysis", "short": "Sales", "icon": "graph-up-arrow", "entity": "orders",
              "techniques": ["Linear Regression", "Seasonality", "Decline detection"]},
    "inventory": {"name": "Inventory Analysis", "short": "Inventory", "icon": "box-seam", "entity": "stock records",
                  "techniques": ["Random Forest Regressor", "Z-score anomaly", "Days-of-cover"]},
}

SCHEMAS = {
    "hr": {
        "required": {
            "EmployeeNumber": ("id", ["employeeid", "empid", "employeeno", "employeecode", "id"]),
            "Age": ("num", []),
            "Department": ("cat", ["dept"]),
            "OverTime": ("cat", ["overtime"]),
            "JobSatisfaction": ("num", ["satisfaction", "jobsatisfactionscore"]),
            "MonthlyIncome": ("num", ["salary", "monthlysalary", "income"]),
            "YearsAtCompany": ("num", ["experienceatcompany", "tenure", "tenureyears"]),
            "Attrition": ("cat", ["left", "attrited", "resigned", "exited"]),
        },
        "optional": {
            "Gender": ("cat", []), "JobRole": ("cat", ["role", "designation"]),
            "BusinessTravel": ("cat", ["travel"]), "DistanceFromHome": ("num", ["distance"]),
            "EnvironmentSatisfaction": ("num", []), "WorkLifeBalance": ("num", ["wlb"]),
            "PercentSalaryHike": ("num", ["salaryhike", "hikepercent"]),
            "TotalWorkingYears": ("num", ["experience", "totalexperience", "workingyears"]),
            "YearsSinceLastPromotion": ("num", ["yearssincepromotion"]),
        },
    },
    "finance": {
        "required": {
            "Date": ("date", ["transactiondate", "txndate", "expensedate"]),
            "Department": ("cat", ["dept", "costcentre", "costcenter"]),
            "Category": ("cat", ["expensecategory", "expensetype", "type"]),
            "Amount": ("num", ["amt", "transactionamount", "expense", "value"]),
        },
        "optional": {
            "TransactionID": ("id", ["txnid", "id", "transactionno"]),
            "Budget": ("num", ["monthlybudget", "budgetamount"]),
            "PaymentType": ("cat", ["paymentmode", "paymentmethod", "mode"]),
        },
    },
    "sales": {
        "required": {
            "Order Date": ("date", ["orderdate", "date", "salesdate", "invoicedate"]),
            "Sales": ("num", ["revenue", "amount", "salesamount", "total"]),
        },
        "optional": {
            "Order ID": ("id", ["orderid", "invoiceno", "invoiceid"]),
            "Region": ("cat", ["zone", "area"]), "Segment": ("cat", ["customertype", "customersegment"]),
            "Category": ("cat", ["productcategory"]),
            "Sub-Category": ("cat", ["subcategory", "product", "productname", "item"]),
            "Quantity": ("num", ["qty", "units", "unitssold"]), "Profit": ("num", []),
        },
    },
    "inventory": {
        "required": {
            "Month": ("date", ["date", "period", "stockdate"]),
            "ProductID": ("cat", ["productcode", "sku", "itemid", "itemcode"]),
            "UnitsSold": ("num", ["demand", "monthlydemand", "quantitysold", "unitsout", "sold"]),
            "StockOnHand": ("num", ["availablequantity", "stock", "closingstock", "quantityavailable", "onhand"]),
        },
        "optional": {
            "ProductName": ("cat", ["name", "itemname", "product"]), "Category": ("cat", []),
            "Warehouse": ("cat", ["location", "store"]), "ReorderPoint": ("num", ["reorderlevel"]),
            "LeadTimeDays": ("num", ["leadtime", "supplierdeliverytime", "deliverydays"]),
            "UnitCost": ("num", ["cost", "price"]),
        },
    },
}

SAMPLE_FILES = {
    "hr": ("Employee records (sample)", "hr_employees.csv"),
    "finance": ("Expense transactions (sample)", "finance_transactions.csv"),
    "sales": ("Sales orders (sample)", "sales_orders.csv"),
    "inventory": ("Monthly stock records (sample)", "inventory_stock.csv"),
}
