# EnterpriseScope

**AI-Based Multi-Department Risk Analysis and Prediction System**

EnterpriseScope is a web dashboard that analyses an organisation's **HR, Finance, Sales and Inventory**
data with machine learning. It cleans uploaded data, detects unusual activity, predicts future risks,
explains every prediction, lets managers test decisions with what-if simulators, and raises risk alerts
by email and in a downloadable executive summary.

Built with Django, scikit-learn and SHAP. Uses only free, open-source libraries and works offline after installation.

---

## Contents

1. [Features](#features)
2. [Technology stack](#technology-stack)
3. [Requirements](#requirements)
4. [Installation – Windows (one click)](#installation--windows-one-click)
5. [Installation – manual (Windows / macOS / Linux)](#installation--manual-windows--macos--linux)
6. [Running the app every day](#running-the-app-every-day)
7. [Demo logins](#demo-logins)
8. [How to use – quick tour](#how-to-use--quick-tour)
9. [Uploading your own data](#uploading-your-own-data)
10. [Sending real email alerts (optional)](#sending-real-email-alerts-optional)
11. [Useful commands](#useful-commands)
12. [Troubleshooting](#troubleshooting)
13. [Project structure](#project-structure)
14. [Documentation](#documentation)

---

## Features

| Module | What it does | Algorithm |
|---|---|---|
| **HR** | Predicts which employees are likely to resign, and why | Logistic Regression vs Random Forest (best by F1) + SHAP |
| **Finance** | Flags unusual expenses; forecasts spending and budget overruns | Isolation Forest + robust z-score, Linear Regression |
| **Sales** | Forecasts sales; detects declining products and regions | Linear Regression with seasonality |
| **Inventory** | Forecasts demand, predicts stock-outs, suggests reorder quantities | Random Forest Regressor, days of cover |
| **Overview** | Enterprise Risk Index, 6-month risk trend, cross-department insights | Weighted risk scoring, backtesting, Pearson correlation |
| **Explainable AI** | **Why?** button shows the reasons behind each high-risk prediction | SHAP (Shapley values) |
| **What-if simulator** | Test a change to one employee, an HR policy, a budget cut or a reorder plan | Model re-prediction |
| **Data quality score** | Grades every upload on completeness, validity, uniqueness and coverage | Weighted score, graded A–D |
| **Model performance** | Confusion matrix, ROC curve, holdout accuracy, **Retrain** button | — |
| **Role-based access** | Department heads see only their own department | Django auth + user profiles |
| **Alerts & email** | High/Medium alerts, resolve/reopen, email outbox, optional sending through Gmail | — |
| **Reports** | Printable department reports, CSV export, executive summary PDF | reportlab |

## Technology stack

| Layer | Technology |
|---|---|
| Backend / web | Python 3.12+, Django 6.1 |
| Database | SQLite |
| Data & ML | pandas, NumPy, scikit-learn, SHAP, joblib |
| Files & reports | openpyxl (Excel input), reportlab (PDF) |
| Frontend | HTML templates, Bootstrap 5, Bootstrap Icons, Chart.js (all bundled, so no internet is needed) |

Exact versions are pinned in [`requirements.txt`](requirements.txt).

---

## Requirements

- **Python 3.12 or newer** from <https://www.python.org/downloads/>
  - On Windows, tick **"Add python.exe to PATH"** on the first screen of the installer.
- 4 GB RAM (8 GB recommended) and about 2 GB of free disk space
- Internet **only for the first installation**, to download the libraries
- A modern browser (Chrome, Edge or Firefox)

To check your Python version:

```powershell
python --version
```

---

## Installation – Windows (one click)

1. **Get the project.** Either:
   - on GitHub, click **Code → Download ZIP**, then right-click the ZIP and choose **Extract All**, or
   - with Git, run `git clone https://github.com/vishnukumar1802/EnterpriseScope.git`.
2. Put the folder somewhere simple, for example `D:\EnterpriseScope`. Run it from the extracted folder, not from inside the ZIP.
3. **Double-click `START.bat`.**

The first run takes about 3–5 minutes. It automatically:

| Step | What happens |
|---|---|
| 1 | Checks that Python 3.12+ is installed |
| 2 | Creates a private Python environment in `.venv` |
| 3 | Installs all libraries listed in `requirements.txt` |
| 4 | Creates the database (`db.sqlite3`) and a unique secret key |
| 5 | Creates the 6 demo users and analyses the 4 sample datasets |
| 6 | Opens <http://127.0.0.1:8000/> in your browser |

> Keep the black window open while you use the app, because it is the server. Close it to stop the app.

## Installation – manual (Windows / macOS / Linux)

Use this method on macOS or Linux, or if you prefer the terminal.

**Windows (PowerShell)**

```powershell
cd D:\EnterpriseScope
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py setup_demo
.\.venv\Scripts\python manage.py runserver
```

**macOS / Linux (Terminal)**

```bash
cd ~/EnterpriseScope
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py setup_demo
python manage.py runserver
```

Then open <http://127.0.0.1:8000/> in your browser.

## Running the app every day

- **Windows:** double-click `START.bat`. It starts in a few seconds, works offline and keeps your uploaded data.
- **macOS / Linux:**
  ```bash
  cd ~/EnterpriseScope && source .venv/bin/activate && python manage.py runserver
  ```
- **To stop:** close the server window, or press `Ctrl + C` in the terminal.

---

## Demo logins

| Role | Sees | Username | Password |
|---|---|---|---|
| Administrator | Everything, plus User Management | `admin` | `Admin@2026` |
| Top Management (executive) | All four departments | `manager` | `Manager@2026` |
| HR Head | HR only | `hr_head` | `HrHead@2026` |
| Finance Head | Finance only | `finance_head` | `Finance@2026` |
| Sales Head | Sales only | `sales_head` | `SalesHead@2026` |
| Inventory Head | Inventory only | `inventory_head` | `Inventory@2026` |

`python manage.py setup_demo` creates these demo accounts. Their emails use the reserved `example.com`
domain. **Change the passwords** in User Management before you use the system with real data.

---

## How to use – quick tour

| Page (sidebar) | What to do |
|---|---|
| **Overview** | See the Enterprise Risk Index, the 4 department cards, the 6-month risk trend, cross-department insights and the latest alerts. |
| **HR Analysis** | See attrition KPIs and the main reasons people leave. In the high-risk table, click **Why?** to see the reasons for one employee. Use the **employee what-if** and the **HR policy simulator** to test changes. |
| **Finance Analysis** | Review unusual transactions and their reasons, the spending forecast, and budget usage per department. Try the **budget what-if**. |
| **Sales Analysis** | View the sales forecast with its confidence band, performance by region and category, and declining segments. |
| **Inventory Analysis** | See demand forecasts, days of stock cover, expected stock-out dates and reorder quantities. Try the **reorder what-if**. |
| **Model Performance** | See the confusion matrix, ROC curve and holdout accuracy of every model. **Retrain** re-runs a model on its current data. |
| **Risk & Alerts** | See all High and Medium alerts with their reasons and evidence. Filter them, **Resolve** them or **Reopen** them. |
| **Email Alerts** | See the outbox of alert emails, both sent and only saved. |
| **Datasets** | Upload CSV or Excel files, view the quality score and cleaning report, **Activate** an older version, **Delete** a dataset, or download column templates. |
| **Reports** | Get a printable report per department, a CSV export, and the **Executive Summary PDF**. |
| **User Management** (admin) | Add users and set their role (admin, executive or manager), department and email-alert preference. |

**[USER_GUIDE.md](USER_GUIDE.md)** walks through every page step by step.

---

## Uploading your own data

Go to **Datasets → Upload**, choose the department and select a `.csv`, `.xlsx` or `.xls` file.

The file needs the **required columns** below and **at least 30 rows**. Column names don't have to match
exactly, because common alternatives are recognised (for example `Salary` → MonthlyIncome, `SKU` → ProductID).
You can download a ready-made template from the **Datasets** page.

| Department | Required columns | Useful optional columns |
|---|---|---|
| HR | EmployeeNumber, Age, Department, OverTime (Yes/No), JobSatisfaction (1–4), MonthlyIncome, YearsAtCompany, Attrition (Yes/No) | Gender, JobRole, BusinessTravel, DistanceFromHome, EnvironmentSatisfaction, WorkLifeBalance, PercentSalaryHike, TotalWorkingYears, YearsSinceLastPromotion |
| Finance | Date, Department, Category, Amount | TransactionID, Budget (monthly), PaymentType |
| Sales | Order Date, Sales | Order ID, Region, Segment, Category, Sub-Category, Quantity, Profit |
| Inventory | Month, ProductID, UnitsSold, StockOnHand | ProductName, Category, Warehouse, ReorderPoint, LeadTimeDays, UnitCost |

Tips:
- Sales, Finance and Inventory need dates. At least **12 months** of history gives good forecasts.
- Inventory needs at least 6 months of history per product.
- The public **IBM HR Analytics Employee Attrition** dataset (on Kaggle) works directly in the HR module.

---

## Sending real email alerts (optional)

By default, alert emails are only saved in the **Email Alerts** outbox. To send them with a free Gmail account:

1. Turn on 2-Step Verification for the Gmail account and create an **App Password**
   (Google Account → Security → App passwords).
2. Give each user a real email address in **User Management**.
3. Start the server with your details. They are not stored in any file.

**Windows (PowerShell)**

```powershell
$env:ES_EMAIL_USER="yourname@gmail.com"; $env:ES_EMAIL_PASSWORD="your-app-password"; .\START.bat
```

**macOS / Linux**

```bash
ES_EMAIL_USER="yourname@gmail.com" ES_EMAIL_PASSWORD="your-app-password" python manage.py runserver
```

The Email Alerts page then shows "Real email is ON", and new High-risk alerts are emailed.

---

## Useful commands

Run these inside the project folder. On macOS or Linux, activate the environment first and use `python` instead of
`.\.venv\Scripts\python`.

| Task | Command |
|---|---|
| Start the server | `.\.venv\Scripts\python manage.py runserver` |
| Start on another port | `.\.venv\Scripts\python manage.py runserver 8080` |
| Reset the demo users and reload the sample data | `.\.venv\Scripts\python manage.py setup_demo` |
| Run the 12 automated tests | `.\.venv\Scripts\python manage.py test core` |
| Create your own admin account | `.\.venv\Scripts\python manage.py createsuperuser` |
| Apply database updates | `.\.venv\Scripts\python manage.py migrate` |
| Regenerate the sample CSV files | `.\.venv\Scripts\python sample_data\generate_samples.py`, then `setup_demo` |
| Start completely fresh | Delete `db.sqlite3`, the `media\` folder and `.secret_key`, then run `START.bat` |

---

## Troubleshooting

| Problem | Solution |
|---|---|
| "Python is not installed", or the Microsoft Store opens | Install Python 3.12+ and tick **Add python.exe to PATH**. Or turn off *Settings → Apps → Advanced app settings → App execution aliases → python.exe / python3.exe*. Then reopen the terminal. |
| "Your Python version is too old" | Install Python 3.12 or newer. |
| Library installation fails | Check the internet connection and run `START.bat` again. It continues from where it stopped. |
| "The Python environment is broken" | This happens after the folder is moved. `START.bat` rebuilds the environment automatically. |
| "That port is already in use" | Another server window is still open. Close it, or use `runserver 8080`. |
| The browser did not open | Open <http://127.0.0.1:8000/> yourself. |
| Upload error "missing column" | Rename the column to the required name (see the table above), or start from the downloaded template. |
| Upload error "too few rows" | The file needs at least 30 rows of data. |
| Forgot the admin password | Run `setup_demo` to reset the demo users, or `createsuperuser` to make a new admin. |
| Page says "Access restricted" | That user's role doesn't include the department. Log in as `admin`, or change the user's role. |

---

## Project structure

```
EnterpriseScope/
├── START.bat                 one-click install + run (Windows)
├── manage.py                 Django command tool
├── requirements.txt          pinned library versions
├── README.md                 this file
├── USER_GUIDE.md             step-by-step usage of every page
├── GUIDE.md                  full project explanation (concepts, algorithms, viva)
├── enterprisescope/          Django project settings and root URLs
├── core/                     the application
│   ├── models.py             database tables
│   ├── views.py, urls.py     pages and APIs
│   ├── services.py           runs analysis, saves results, alerts, risk trend
│   ├── access.py             role-based access control
│   ├── notify.py             email alerts
│   ├── exec_report.py        executive summary + PDF
│   ├── tests.py              automated tests
│   ├── analytics/            AI engine: preprocess, engine, hr, finance, sales,
│   │                         inventory, explain (SHAP), simulate, cross
│   ├── management/commands/  setup_demo command
│   ├── templates/core/       HTML pages
│   └── static/core/          CSS, JavaScript, Bootstrap, Chart.js
└── sample_data/              4 sample datasets + generator script
```

These are created automatically when the app runs and are not in the repository: `.venv/`, `db.sqlite3`, `media/`, `.secret_key`.

---

## Documentation

- **[USER_GUIDE.md](USER_GUIDE.md)**: how to use every page, step by step
- **[GUIDE.md](GUIDE.md)**: a complete beginner's explanation of the project (the problem, architecture,
  algorithms, a file-by-file walkthrough, test cases and viva questions)

## Note

The sample datasets are synthetic. They are modelled on public datasets (IBM HR Analytics Attrition and
Superstore Sales) and are included for demonstration only. This is an academic project. Before deploying it
on a public server, turn off debug mode (`DJANGO_DEBUG=False`), set `ALLOWED_HOSTS` and change every password.
