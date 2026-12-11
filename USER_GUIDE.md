# EnterpriseScope – User Guide

A step-by-step guide to installing, running and using every part of EnterpriseScope.
For a quick reference see [README.md](README.md). For how the project works internally (algorithms,
architecture, viva questions) see [GUIDE.md](GUIDE.md).

---

## Contents

1. [Install (first time only)](#1-install-first-time-only)
2. [Start and stop the app](#2-start-and-stop-the-app)
3. [Sign in and understand roles](#3-sign-in-and-understand-roles)
4. [Overview dashboard](#4-overview-dashboard)
5. [HR Analysis](#5-hr-analysis)
6. [Finance Analysis](#6-finance-analysis)
7. [Sales Analysis](#7-sales-analysis)
8. [Inventory Analysis](#8-inventory-analysis)
9. [Model Performance](#9-model-performance)
10. [Risk & Alerts](#10-risk--alerts)
11. [Email Alerts](#11-email-alerts)
12. [Datasets – upload and manage data](#12-datasets--upload-and-manage-data)
13. [Reports and Executive Summary PDF](#13-reports-and-executive-summary-pdf)
14. [User Management (admin)](#14-user-management-admin)
15. [Maintenance tasks](#15-maintenance-tasks)
16. [Suggested demonstration order](#16-suggested-demonstration-order)

---

## 1. Install (first time only)

### Step 1: Install Python
1. Go to <https://www.python.org/downloads/> and download **Python 3.12 or newer**.
2. Run the installer. On the first screen, **tick "Add python.exe to PATH"**, then click **Install Now**.
3. Open a new PowerShell window and check the version:
   ```powershell
   python --version
   ```
   It should print `Python 3.12.x` or newer.

### Step 2: Get the project
- **Download:** on the GitHub page click **Code → Download ZIP**. Right-click the ZIP and choose **Extract All**.
- **Or clone with Git:**
  ```powershell
  git clone https://github.com/vishnukumar1802/EnterpriseScope.git
  ```

Put the folder somewhere simple, such as `D:\EnterpriseScope`. Make sure `START.bat` is directly inside the folder you open.

### Step 3: First run
Double-click **`START.bat`**. You need internet for this run, and it takes about 3–5 minutes. It creates the
Python environment, installs the libraries, creates the database and demo users, analyses the 4 sample
datasets and opens the browser.

> **macOS / Linux:** there is no `START.bat`. Follow the manual commands in [README.md](README.md#installation--manual-windows--macos--linux).

---

## 2. Start and stop the app

| Action | How |
|---|---|
| Start | Double-click `START.bat`. The browser opens <http://127.0.0.1:8000/> |
| Keep running | Leave the black window open while you work |
| Stop | Close the black window (or press `Ctrl + C` in it) |
| Open again later | Double-click `START.bat` again. It starts in seconds and doesn't need internet |

The app runs only on your own computer (`127.0.0.1`). Your data is not sent anywhere.

---

## 3. Sign in and understand roles

Sign in with one of the demo accounts:

| Username | Password | Role | Can see |
|---|---|---|---|
| `admin` | `Admin@2026` | Administrator | Everything; can upload/delete data and manage users |
| `manager` | `Manager@2026` | Executive | All four departments (read and simulate) |
| `hr_head` | `HrHead@2026` | Manager – HR | HR only |
| `finance_head` | `Finance@2026` | Manager – Finance | Finance only |
| `sales_head` | `SalesHead@2026` | Manager – Sales | Sales only |
| `inventory_head` | `Inventory@2026` | Manager – Inventory | Inventory only |

- The sidebar shows only the pages your role allows.
- If a user opens a restricted page directly (for example `hr_head` typing the Finance address), the app shows
  **"Access restricted"** (HTTP 403).
- Click your name or **Logout** at the top to sign out.

---

## 4. Overview dashboard

The first page after you sign in. It gives the health of the whole organisation on one screen.

| Section | What it shows | How to read it |
|---|---|---|
| **Enterprise Risk Index** | One score from 0 to 100 | Average of the department scores. Below 25 is Low, 25–49 Medium, 50+ High |
| **Department cards** | Score, level and key number for HR, Finance, Sales and Inventory | Click a card to open that department |
| **Risk Trend** | Risk score of each department over the last 6 months | A falling line means things are improving |
| **Cross-Department Insights** | Correlations between revenue, expenses and demand; hotspots | A *hotspot* is a business unit flagged by two or more modules |
| **AI Predictions / Business Pulse** | Next-month forecasts and key movements | Quick summary of what is expected |
| **Recent Risk Alerts** | Newest High and Medium alerts | Click **View all** to open Risk & Alerts |

---

## 5. HR Analysis

**Purpose:** find employees likely to resign, understand why, and test ways to keep them.

### 5.1 Read the page
- **KPIs:** total employees, attrition rate, number of high-risk employees, and model accuracy.
- **Why employees leave:** the factors that matter most across all employees.
- **Attrition by department / by overtime / by job satisfaction / by business travel:** where leaving is most common.
- **Employees at highest attrition risk:** current employees sorted by their predicted probability of leaving
  (High is 60% or more, Medium is 35–60%).

### 5.2 See why one employee is at risk
1. In **Employees at highest attrition risk**, click **Why?** next to an employee.
2. A pop-up shows a bar chart:
   - **Base value:** the average risk across employees (about 34%).
   - **Red bars:** factors that increase this employee's risk.
   - **Green bars:** factors that reduce it.
   - The base value plus all the bars equals the employee's predicted risk.

### 5.3 What-if: one employee
1. Open **What-if simulator → One employee**.
2. Choose an **Employee**. Their current values are loaded.
3. Change any of these: overtime, business travel, job satisfaction, environment satisfaction, work-life balance,
   monthly income, salary hike %, years since last promotion, or distance from home.
4. Click **Run what-if**. You'll see the risk before and after, the new level, and a new explanation.

*Example:* removing overtime and raising satisfaction for employee #1677 lowers their risk from 76.9% to 34%.

### 5.4 What-if: company policy
1. Open **What-if simulator → Company policy**.
2. Set any combination of:
   - **Remove overtime for** a percentage of employees
   - **Extra salary hike** in %
   - **Improve job satisfaction by** a number of points
   - **Promote employees waiting 5+ years**
3. Click **Simulate policy**. The result shows expected resignations before and after, the number prevented, and how the high-risk count changes.

---

## 6. Finance Analysis

**Purpose:** catch unusual expenses and see whether departments will overspend their budget.

| Section | Meaning |
|---|---|
| **KPIs** | Total spend, number of anomalies, departments at risk, forecast accuracy |
| **Monthly expenditure & forecast** | Past spending plus the next months' forecast, with a confidence band |
| **Expense breakdown** | Spending by category and department |
| **Unusual transactions** | Transactions flagged by Isolation Forest **and** the robust z-score, each with a reason such as "4.2× the usual amount" |
| **Department budget outlook / Budget vs forecast (next month)** | Forecast spend as a % of budget. Over 100% is High, 90–100% is Medium |

### Budget what-if
1. Go to **Budget what-if**.
2. Move the slider next to a department to change its spending (from −30% to +20%).
3. The budget usage and risk level update instantly. Click **Reset** to go back.

---

## 7. Sales Analysis

**Purpose:** forecast sales and spot products or regions that are slowing down.

| Section | Meaning |
|---|---|
| **KPIs** | Total revenue, growth, next-month forecast, profit |
| **Forecast chart** | Actual monthly sales, the fitted trend and seasonality, and the next months' forecast with a 95% band |
| **By region / category** | Where sales come from |
| **Declining segments** | Each category, sub-category and region: last 3 months vs the previous 3. A fall of 20% or more is High; 8% or more is Medium |
| **Unusual months** | Months far above or below the expected pattern |

---

## 8. Inventory Analysis

**Purpose:** predict demand and warn before stock runs out.

| Section | Meaning |
|---|---|
| **KPIs** | Number of products, products at risk, total forecast demand, forecast accuracy |
| **Total demand: actual vs forecast** | Company-wide demand history and forecast |
| **Days of stock left vs supplier lead time** | If the stock runs out before a new delivery can arrive, the product is High risk |
| **Replenishment summary** | For each product: stock, forecast, days of cover, expected stock-out date and suggested **reorder quantity** |

### Reorder what-if
1. Go to **Reorder what-if**.
2. Choose a **Product**. Enter an **Order quantity (units)** and **Delivery in (days)**.
3. The result says whether stock runs out before the delivery arrives, and how many units of demand would be lost.

---

## 9. Model Performance

This page shows how accurate each AI model is, so the results can be trusted.

| Department | What is shown |
|---|---|
| HR | Comparison of Logistic Regression and Random Forest (accuracy, precision, recall, F1, ROC-AUC), confusion matrix, ROC curve |
| Finance / Sales | Last 3 months hidden from the model: actual vs predicted, and the error (MAPE) |
| Inventory | Random Forest vs the simple "same as last month" method on the last 3 months |

Click **Retrain** on a department to re-run its model on the current dataset. Do this after the data changes.

---

## 10. Risk & Alerts

- Lists every **High** and **Medium** alert with its department, reason and evidence.
- Use the **Open / Resolved / All** filters, and the department and risk-level drop-downs.
- Click **Resolve** once a problem has been handled. It moves to *Resolved* and the alert count drops.
  Click **Reopen** to bring it back.
- The red badge in the top bar shows how many High alerts are open.

---

## 11. Email Alerts

- After each analysis, High alerts are written to the **Outbox** for every user who:
  - can access that department, and
  - has email alerts turned on.
- By default emails are **saved only**, so you can still see them here.
- To send real emails through Gmail, follow [README – Sending real email alerts](README.md#sending-real-email-alerts-optional).
  The page then shows "Real email is ON".

---

## 12. Datasets – upload and manage data

Only the **admin** can upload, activate and delete datasets.

### 12.1 Upload a file
1. Go to **Datasets → Upload a dataset**.
2. Enter a **Dataset name** and choose the **Department**.
3. Select a `.csv`, `.xlsx` or `.xls` file and submit.
4. The system cleans and analyses the file, which takes a few seconds. You then land on the dataset page, which shows:
   - **Data quality score:** 0–100 and a grade from A to D, made up of completeness, validity, uniqueness and coverage.
   - **Data processing report:** columns renamed, duplicates removed, blanks filled and invalid rows removed.
   - **Raw data preview.**
5. The new dataset becomes **active**, and every page for that department now uses it.

### 12.2 Required columns
Open **Required format** on the Datasets page, or download the department's **template**. In summary:

| Department | Required columns |
|---|---|
| HR | EmployeeNumber, Age, Department, OverTime, JobSatisfaction, MonthlyIncome, YearsAtCompany, Attrition |
| Finance | Date, Department, Category, Amount (add **Budget** to get budget-overrun predictions) |
| Sales | Order Date, Sales |
| Inventory | Month, ProductID, UnitsSold, StockOnHand (add **LeadTimeDays** for accurate stock-out risk) |

Similar column names are recognised automatically (for example `Salary`, `Dept`, `Left`, `SKU`, `Qty`).
A file needs at least 30 rows. Time-based modules work best with 12 or more months of data.

### 12.3 Manage versions
| Action | Effect |
|---|---|
| **Open** | View the quality score, processing report and preview |
| **Activate** | Re-analyse that version and make it the one shown on the dashboards |
| **Delete** | Remove the file, its results and alerts. If it was active, the previous version becomes active |

If an upload fails (missing columns, too few rows, wrong file type), a clear error is shown and the
existing analysis stays unchanged.

---

## 13. Reports and Executive Summary PDF

| Report | How |
|---|---|
| **Executive Summary** | Shown on the Reports page. It covers the risk index, what changed, the main risks and a recommended action for each. Click **Download PDF** |
| **Department report** | Click **Printable report** for a department, then press `Ctrl + P` → *Save as PDF* |
| **CSV export** | Download the analysed data of a department (for example every employee with their risk), to open in Excel |

---

## 14. User Management (admin)

Open **User Management** in the sidebar (it uses the Django admin site).

### Add a user
1. Click **Add user**, enter a username and password, and click **Save**.
2. On the next page:
   - Enter their **email address** (needed for email alerts).
   - In **EnterpriseScope access (role and department)**, set the **Role**:
     - *Admin*: full access.
     - *Executive*: can see every department.
     - *Manager*: can see one department. Choose it under **Department**.
   - Tick or untick **Receive alerts**.
3. Click **Save**.

### Other tasks
- **Change a password:** open the user, then click the *password* form link.
- **Disable a user:** untick **Active**.
- **Delete a user:** select the user, choose *Delete*, then confirm.

---

## 15. Maintenance tasks

Run these in PowerShell inside the project folder.

| Task | Command |
|---|---|
| Reset the demo users and reload the sample data | `.\.venv\Scripts\python manage.py setup_demo` |
| Run the automated tests (12 should pass) | `.\.venv\Scripts\python manage.py test core` |
| Create a new admin account | `.\.venv\Scripts\python manage.py createsuperuser` |
| Use another port if 8000 is busy | `.\.venv\Scripts\python manage.py runserver 8080` |
| Back up your data | Copy `db.sqlite3` and the `media` folder |
| Start completely fresh | Delete `db.sqlite3`, `media\` and `.secret_key`, then run `START.bat` |

---

## 16. Suggested demonstration order

1. Sign in as **admin** and open **Overview**: show the risk index, trend and cross-department insights.
2. Go to **HR**: show the high-risk table, then click **Why?** and explain the bars.
3. Run the **employee what-if**, then the **company policy** simulator.
4. Go to **Finance**: show the unusual transactions and their reasons, the budget outlook and the budget what-if.
5. Go to **Sales**: show the forecast band and declining segments.
6. Go to **Inventory**: show the stock-out dates and the reorder what-if.
7. Open **Model Performance**: show the confusion matrix, ROC curve and holdout accuracy.
8. Open **Datasets**: upload a file and show the quality score.
9. Open **Risk & Alerts** and **Email Alerts**: resolve an alert.
10. Open **Reports**: download the Executive Summary PDF.
11. Log out, sign in as **hr_head**, and show that Finance is *Access restricted*.
