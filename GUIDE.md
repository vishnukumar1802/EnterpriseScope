# EnterpriseScope: Complete Beginner's Guide

**AI-Powered Enterprise Analysis and Prediction Dashboard**
*(Django + Machine Learning · HR, Finance, Sales, Inventory)*

Read this in order. It assumes you know nothing about AI/ML or Django.

---

## Part 1: The 60-second explanation (memorise this)

> "Companies have problems hidden in their data: employees about to resign, unusual expenses, falling sales,
> products about to run out of stock. Normally managers find these late, by reading separate reports.
>
> **EnterpriseScope** is a central AI dashboard. An organisation uploads its HR, Finance, Sales and Inventory
> data (CSV or Excel). The system **cleans** the data, **analyses** patterns, **detects anomalies** (unusual
> activity), **predicts** future problems with machine learning, and shows everything on one dashboard with
> **explained risk alerts** and **downloadable reports**."

It answers four questions about the business:

| Question | Technique | Example |
|---|---|---|
| What is happening? | Data analysis | Monthly expenses, attrition rate |
| What looks unusual? | **Anomaly detection** | A ₹3.4L consulting bill, 13.7× the normal amount |
| Why is it happening? | **Pattern analysis** | Overtime workers leave 3× more often |
| What may happen next? | **Prediction (ML)** | Next month's sales, products about to run out |

---

## Part 2: How to run it

1. Double-click **`START.bat`** in the project folder.
2. The first time, it installs everything (a few minutes, needs internet).
3. The browser opens **http://127.0.0.1:8000/**. Sign in with the demo login in **README.md**.
4. Keep the black window open while you use the app. Close it to stop.

> The dashboard already contains 4 **sample datasets** (Option A: preloaded samples + upload your own),
> so it is ready to demo straight away.

---

## Part 3: The modules (what each screen does)

| # | Module | Sidebar item | What it does |
|---|---|---|---|
| 1 | Login & User Management | (login page), User Management | Only authorised users can enter. The admin adds and removes users. |
| 2 | **Central Dashboard** | Overview | Enterprise Risk Index, anomalies count, open alerts, AI predictions, department health, recent alerts |
| 3 | Dataset Management | Datasets | Upload CSV/Excel, see all datasets, cleaning report, raw preview, re-analyse, delete, download templates |
| 4 | Data Preprocessing | (runs automatically on upload) | Column mapping, validation, duplicates, missing values, invalid values |
| 5 | **HR Analytics** | HR Analysis | Attrition patterns + predicts which employees may leave, with reasons |
| 6 | **Finance Analytics** | Finance Analysis | Unusual transactions + expenditure forecast + budget overrun prediction |
| 7 | **Sales Analytics** | Sales Analysis | Sales forecast + declining products/regions + unusual months |
| 8 | **Inventory Analytics** | Inventory Analysis | Demand forecast + stock-shortage prediction + suggested order quantity |
| 9 | Risk & Alert Management | Risk & Alerts | Every problem found, with department, level (High/Medium/Low), reason and evidence; resolve/reopen |
| 10 | Reports | Reports | Printable report per department (Save as PDF) + CSV export of all predictions |

---

## Part 4: System architecture

```
      Browser (Manager / Admin)
               │  HTTP
               ▼
┌──────────────────────────── PRESENTATION ───────────────────────────┐
│  Django templates + Bootstrap 5 + Chart.js  (core/templates/…)       │
└──────────────────────────────┬──────────────────────────────────────┘
                               ▼
┌──────────────────────────── APPLICATION ────────────────────────────┐
│  Django views (core/views.py) · login · upload · alerts · reports   │
│  services.py → runs the AI engine and saves results                 │
└──────────────────────────────┬──────────────────────────────────────┘
                               ▼
┌──────────────────────────── AI / ML ENGINE ─────────────────────────┐
│  preprocess.py → hr.py · finance.py · sales.py · inventory.py       │
│  (pandas, NumPy, scikit-learn)                                       │
└──────────────────────────────┬──────────────────────────────────────┘
                               ▼
┌──────────────────────────── DATA ───────────────────────────────────┐
│  SQLite database: Users, Dataset, AnalysisResult, Alert             │
│  media/ folder: uploaded files + exported results                    │
└─────────────────────────────────────────────────────────────────────┘
```

**Flow when a file is uploaded:**
Upload → save file → **preprocess** (clean + validate) → **department analysis** (ML) → save result
(JSON) + create **alerts** → make it the department's **active** dataset → dashboard shows it.

---

## Part 5: Technology stack

| Technology | Purpose | Why |
|---|---|---|
| **Python** | Main language | The standard language for ML |
| **Django** | Web backend | Built-in login, admin panel, database handling, security (CSRF) |
| **HTML, CSS, Bootstrap 5** | Dashboard design | Responsive, modern layout; works on laptop and phone |
| **JavaScript + Chart.js** | Interactive charts | Hover tooltips, forecasts, donuts, bars |
| **pandas, NumPy** | Data processing | Cleaning and grouping tables |
| **scikit-learn** | Machine learning | Random Forest, Logistic/Linear Regression, Isolation Forest, metrics |
| **SQLite** | Database | Built into Python, so no separate installation is needed |
| **openpyxl** | Excel support | Reads .xlsx uploads |

---

## Part 6: Folder structure (what each file is)

```
EnterpriseScope/
├── START.bat                 ← double-click to run
├── README.md                 ← how to run + demo login
├── GUIDE.md                  ← this guide
├── manage.py                 ← Django's command tool
├── requirements.txt          ← list of Python libraries
├── db.sqlite3                ← the database (created on first run)
├── enterprisescope/          ← Django project settings
│   ├── settings.py           ← configuration (apps, database, login rules)
│   └── urls.py               ← top-level web addresses (/admin, everything else → core)
├── core/                     ← OUR APPLICATION
│   ├── models.py             ← database tables: Dataset, AnalysisResult, Alert, Profile (roles),
│   │                           RiskSnapshot (trend), EmailNotification (outbox)
│   ├── views.py              ← one function per page (+ what-if API)
│   ├── urls.py               ← web address → view mapping
│   ├── forms.py              ← upload form (+ only .csv/.xlsx allowed)
│   ├── services.py           ← runs the AI engine; saves results, model, alerts, risk history
│   ├── access.py             ← role-based access (who can see which department)
│   ├── notify.py             ← email alerts + outbox
│   ├── exec_report.py        ← auto-written executive summary + PDF
│   ├── signals.py            ← gives every new user a role profile
│   ├── tests.py              ← 12 automated tests (python manage.py test core)
│   ├── analytics/            ← ★ THE AI / ML ENGINE ★
│   │   ├── schemas.py        ← required columns per department + name aliases
│   │   ├── preprocess.py     ← data cleaning, validation + data quality score
│   │   ├── common.py         ← forecasting function, risk score, ₹ formatting
│   │   ├── hr.py             ← attrition prediction
│   │   ├── finance.py        ← anomaly detection + expense forecast + budget risk
│   │   ├── sales.py          ← sales forecast + decline detection
│   │   ├── inventory.py      ← demand forecast + shortage prediction
│   │   ├── explain.py        ← explainable AI (SHAP "Why?")
│   │   ├── simulate.py       ← what-if simulator (employee + company policy)
│   │   ├── cross.py          ← cross-department insights
│   │   └── engine.py         ← runs: read → clean → analyse (+ monthly risk history)
│   ├── templates/core/       ← HTML pages (overview, dept_hr, models, emails, reports…)
│   ├── static/core/          ← style.css (design) + app.js (charts) + vendor/ (offline libraries)
│   └── management/commands/setup_demo.py  ← creates demo users + loads samples
├── sample_data/              ← 4 sample CSV files + generate_samples.py
└── media/                    ← uploaded datasets and exported results
```

**If an examiner asks "show me the ML code"** → open `core/analytics/hr.py` (or finance, sales, inventory).

---

## Part 7: AI/ML basics you need

| Word | Meaning | Example here |
|---|---|---|
| Machine Learning | Computer learns patterns from examples instead of hand-written rules | Learns from 1,470 past employees who left or stayed |
| Supervised learning | Learning from examples that have the answer | `Attrition` = Yes/No is known for past employees |
| **Classification** | Predict a category | Will this employee leave? Yes/No |
| **Regression** | Predict a number | Next month's sales in ₹, next month's demand in units |
| **Anomaly detection** | Find records that don't fit the normal pattern (no answers needed = *unsupervised*) | Abnormally large expenses |
| Feature | An input column | Overtime, JobSatisfaction, MonthlyIncome |
| Train / test split | Learn on 80% of data, check on the 20% the model never saw | HR: train 1,176 · test 294 |
| Overfitting | Memorising instead of learning; it fails on new data | Avoided by testing on unseen data |

---

## Part 8: Data processing (preprocess.py)

Every upload goes through these steps, and the **Dataset page shows a report** of what was done:

1. **Read** CSV or Excel.
2. **Column mapping**: different companies use different names. "Salary" → `MonthlyIncome`,
   "Employee ID" → `EmployeeNumber`, "Amt" → `Amount`. (Aliases are listed in `schemas.py`.)
3. **Validation**: if a required column is missing, the user gets a clear message and nothing breaks.
4. **Remove duplicates** (same ID twice).
5. **Fix types**: text → dates and numbers. Rows with impossible values (bad date, negative amount, missing ID)
   are removed.
6. **Fill blanks**: numbers → **median** (not affected by extreme values), text → most common value.

Sample HR file result: 1,477 rows in → 7 duplicates removed → 39 blanks filled → **1,470 clean rows**.

---

## Part 9: The AI in each department (explained simply)

### 9.1 HR: Employee attrition prediction (`hr.py`)
- **Pattern analysis**: attrition rate by department, overtime, job satisfaction and business travel, plus
  correlation of each factor with leaving.
- **Prediction**: two classification algorithms are trained and compared, and the better F1-score wins:
  - *Logistic Regression*: gives each factor a weight, adds them up, and turns the total into a probability.
  - *Random Forest*: 300 decision trees each vote, and the majority wins.
- Every **current** employee gets a probability of leaving: **≥ 60% High, ≥ 35% Medium, else Low**.
- **Explanation**: *feature importance* (shuffle one column; if accuracy drops a lot, it matters) and
  *warning signs* per employee ("Works overtime", "No promotion in 5+ years").
- **Ethics**: Gender is **not** used as an input. Predictions are probabilities, not certainties.

**Results (sample data):** Random Forest chosen. Accuracy **81.3%**, ROC-AUC **0.88**, Recall 75.5%.
Overtime is the biggest driver: overtime workers leave **3× more** (32% vs 10.5%). Sales has the highest
attrition (21.6% vs 16.8% average). **66 employees** are flagged high risk.

### 9.2 Finance: Anomalies + forecast + budget (`finance.py`)
- **Anomaly detection: Isolation Forest.** It builds random trees that split the data. *Unusual points get
  isolated in very few splits*, so they're easy to separate. A transaction is flagged when the Isolation
  Forest marks it **and** it is more than 3 "robust standard deviations" above the usual amount for its
  category (robust z-score).
- **Forecasting: Linear Regression** on *time trend + seasonality* (sine/cosine of the month) gives the next
  3 months of spending.
- **Budget overrun**: each department's last 6 months (excluding one-off anomalies) are projected 1 month ahead
  and compared with its budget: **> 100% High, > 90% Medium**.

**Results:** **59 unusual transactions** (2%) worth ₹51L; the largest is 13.7× normal. Forecast accuracy **95.3%**
(MAPE 4.7%). **IT** is forecast at **132%** of budget and Operations at 105%.

### 9.3 Sales: Forecast + decline detection (`sales.py`)
- **Forecast**: the same Linear Regression (trend + seasonality) on monthly revenue → next 3 months.
- **Decline detection**: for every product line and region, compare the **last 3 months with the 3 months
  before**: **≤ −20% High, ≤ −8% Medium**.
- **Unusual months**: months where actual revenue is more than 2 standard deviations away from what the model
  expected.

**Results:** Forecast accuracy **91.8%**. **Tables −79%** and **East region −40%** are flagged High; South −10% is
Medium. Nov 2025 was an unusual (festive) month, +22.7% vs expected.

### 9.4 Inventory: Demand forecast + shortage (`inventory.py`)
- **Forecast: Random Forest Regressor** predicts next month's demand for every product from its last 3 months
  and the season. It predicts the *ratio to the recent average*, so one model works for small and large
  products.
- **Shortage risk**: *days of stock left* = stock ÷ predicted daily demand.
  **High** = stock runs out before a new delivery can arrive (days left < supplier lead time).
  **Medium** = less than 10 days of safety margin.
- **Suggested order** = enough for lead time + 30 days + safety stock − current stock.
- **Unusual demand**: latest month vs the product's own history (z-score > 2.5).

**Results:** The AI forecast error is **43.9 units vs 50.2 units** for the simple "same as last month" guess, so
it is **13% more accurate**. Accuracy is **92.1%**. **USB-C Hub is out of stock**; **Printer Toner** has 9.3 days
left against a 21-day lead time. 4 demand spikes were detected.

### 9.5 Risk scores
- Every assessed item (employee, department budget, product line/region, product) gets **Low=0, Medium=50,
  High=100** points.
- **Department risk score** = average points (0–100). Bands: < 25 Low, < 50 Medium, ≥ 50 High.
- **Enterprise Risk Index** = average of the 4 department scores. Sample: HR 15, Finance 43, Sales 16,
  Inventory 15 → **22 (Low overall)**, with Finance the area to watch.

---

## Part 10: Feeding and managing data

| You want to… | Do this |
|---|---|
| Analyse new data | **Datasets → Upload a dataset** → choose department, name, file → *Upload & analyse* |
| See the expected format | **Datasets → Template** link for each department (download the sample CSV) |
| See what cleaning did | Click a dataset name → *Data processing report* + raw preview |
| Switch back to an older dataset | Open it → **Analyse & make active** |
| Remove data | Open it → **Delete** (the previous dataset becomes active again) |
| Handle a problem | **Risk & Alerts** → read the reason → **Resolve** once acted on |
| Get results out | **Reports** → Printable report (Save as PDF) or **Download results (CSV)** |
| Add a user | **User Management** (admin only) → Add user |

**Real public datasets you can upload** (Kaggle, free):
- **HR**: *IBM HR Analytics Employee Attrition*. It works directly; our columns use the same names.
- **Sales**: *Superstore Sales*. It works directly (Order Date, Sales, Region, Category, Sub-Category…).

---

## Part 11: Demo script for your presentation (about 4 minutes)

1. **Login page**: "Secure access with Django authentication."
2. **Overview**: "Enterprise Risk Index is 22, Low overall, but Finance is Medium at 43. The AI found 64
   anomalies and raised 17 alerts. Here are the predictions for next month."
3. **HR**: "Overtime is the biggest attrition driver. The Random Forest beat Logistic Regression. Here are the
   employees most likely to leave, with the reasons."
4. **Finance**: "The red triangles are transactions the Isolation Forest flagged. IT is forecast to spend 132%
   of its budget next month."
5. **Sales**: "The Tables product line dropped 79%, and the East region is declining."
6. **Inventory**: "USB-C Hub is out of stock and Printer Toner will run out before the supplier can deliver.
   Here's the suggested order quantity."
7. **Datasets**: upload a CSV live, show the cleaning report, then show the analysis updating.
8. **Risk & Alerts → Reports**: resolve an alert and print a PDF report.

---

## Part 12: Viva questions and answers

**Project**
1. *What is EnterpriseScope?* Part 1.
2. *How is it different from a normal dashboard?* A normal dashboard only **shows** past data. Ours **analyses**
   it, **detects anomalies**, **predicts** the future and **explains** alerts: descriptive + diagnostic +
   predictive.
3. *Why a dashboard and not an application?* Managers need one central view across all departments, with
   drill-down, not separate tools.
4. *Who are the users?* Admin (manages users and data) and Managers (view analysis, upload data, resolve alerts).

**Data**
5. *Where is the data from?* Preloaded realistic sample datasets (company data is confidential), plus upload of
   any organisation's CSV/Excel. Column names match public Kaggle datasets (IBM HR, Superstore).
6. *How do you handle different column names?* Column mapping with aliases (`schemas.py`), then validation.
7. *How do you handle missing values?* Median for numbers, most frequent value for text; rows missing a key ID
   are removed.
8. *Why the median and not the mean?* The median is not pulled by extreme values.
9. *What if someone uploads a wrong file?* Validation stops it and shows which columns are missing; the
   previous analysis stays active.

**Machine learning**
10. *Which algorithms and where?* HR: Random Forest vs Logistic Regression (classification). Finance: Isolation
    Forest (anomaly) + Linear Regression (forecast). Sales: Linear Regression + decline detection. Inventory:
    Random Forest Regressor + z-score.
11. *Supervised or unsupervised?* Attrition and the forecasts are supervised; Isolation Forest is unsupervised.
12. *Explain Random Forest.* Many decision trees trained on random samples vote; averaging reduces overfitting.
13. *Explain Isolation Forest.* Random splits isolate unusual points quickly; fewer splits needed means more
    unusual.
14. *Why Linear Regression for forecasting?* Simple, explainable, and it captures trend + seasonality.
    Accuracy 92–95% here.
15. *What is train/test split?* 80% to learn, 20% unseen to check honestly. For forecasts, we hide the last 3
    months and predict them.
16. *Why compare two models in HR?* No single algorithm is always best; we pick by F1-score automatically.
17. *Why is HR precision lower (46%)?* Only ~17% of employees leave (imbalanced data). We favour **recall**
    (75%), because missing someone who leaves costs more than a false alarm. ROC-AUC 0.88 shows good ranking.
18. *What is ROC-AUC?* The probability that the model ranks a random leaver above a random stayer (0.5 = guess,
    1 = perfect).
19. *What is MAPE?* Mean Absolute Percentage Error, the average % the forecast was off. Lower is better.
20. *How do you know the inventory model is useful?* It beats the naive "same as last month" guess (MAE 43.9 vs
    50.2).
21. *How are alerts explained?* Each alert states the reason, the numbers and the technique that produced it
    (the "evidence" line).
22. *Is the prediction guaranteed?* No. These are likelihoods based on historical patterns, and the dashboard
    says so.
23. *Why not use Gender in HR prediction?* Fairness: decisions must not be based on gender.

**Django / web**
24. *Why Django?* Built-in authentication, admin panel, ORM (database without writing SQL), and security
    features (CSRF protection, password hashing).
25. *What is MVT?* Model (database tables in `models.py`), View (logic in `views.py`), Template (HTML pages).
26. *What tables are in the database?* User (built-in), Dataset, AnalysisResult (AI output stored as JSON), Alert.
27. *How is login protected?* `@login_required` on every page; passwords are hashed by Django.
28. *Why SQLite?* No installation needed, which is perfect for a project. It can switch to MySQL/PostgreSQL by
    changing `settings.py`.
29. *How are charts drawn?* The view sends JSON to the template; Chart.js draws it in the browser.
30. *How are reports generated?* A printable HTML report (browser → Save as PDF) and a CSV export of all
    predictions.

**Wrap-up**
31. *Limitations?* Part 13.
32. *Future scope?* Part 13.

---

## Part 13: Limitations and future enhancements

**Limitations:** sample data is synthetic; cross-department insights work on monthly totals only (HR data
has no dates, so it has no trend); analysis runs during the upload (large files take longer, about 10–20 s
including the risk history); it is a single organisation, not multi-company.

**Future:** an **AI chat assistant** ("Ask EnterpriseScope" in plain English, needs a paid language-model
API); connect to real systems (ERP, CRM, HRMS) via APIs; SMS / WhatsApp alerts; advanced time-series
models (Prophet, LSTM); background task queue for big files; cloud deployment.

---

## Part 14: Development phases (for your report)

| Phase | Work | Output in this project |
|---|---|---|
| 1. Requirements | Problem, objectives, modules | Parts 1, 3 |
| 2. Design | Architecture, database, UI | Part 4, `models.py`, templates |
| 3. Frontend | Login, dashboard, department pages | `templates/`, `style.css`, `app.js` |
| 4. Backend | Django setup, auth, dataset management | `views.py`, `urls.py`, `forms.py` |
| 5. Data processing | Upload, validation, cleaning | `preprocess.py`, `schemas.py` |
| 6. Machine learning | Anomaly + prediction models | `hr.py`, `finance.py`, `sales.py`, `inventory.py` |
| 7. Integration | ML results → dashboard, alerts, reports | `services.py`, `engine.py` |
| 8. Testing | Correct file, wrong file, Excel, all pages, mobile view | Part 15 |

## Part 15: Test cases (for your report)

| # | Test | Expected | Result |
|---|---|---|---|
| 1 | Open any page without logging in | Redirect to login | Pass |
| 2 | Wrong password | "Incorrect username or password" | Pass |
| 3 | Upload Excel HR file with columns "Employee ID", "Salary", "Dept", "Left" | Columns mapped automatically, analysed | Pass |
| 4 | Upload CSV missing required columns | Clear error listing missing columns; old analysis kept | Pass |
| 5 | Upload a .txt/.pdf file | Rejected (only .csv/.xlsx/.xls) | Pass |
| 6 | Sample data with duplicates and blanks | Duplicates removed, blanks filled, report shown | Pass |
| 7 | Resolve an alert | Moves to Resolved, count decreases | Pass |
| 8 | Delete the active dataset | Previous dataset becomes active again | Pass |
| 9 | Print report / export CSV | PDF-ready page and CSV download | Pass |
| 10 | Open on a phone-sized screen | Layout adapts, no sideways scrolling | Pass |
| 11 | HR head opens the Finance page | "Access restricted" page (HTTP 403) | Pass |
| 12 | Click "Why?" on a high-risk employee | Bar chart of reasons; contributions add up to the risk | Pass |
| 13 | What-if: raise satisfaction and income for employee #1677 | Risk falls from 76.9% to 34% (High → Low) | Pass |
| 14 | Policy: cut overtime 30%, +5% hike, +1 satisfaction, promote overdue | 17 resignations prevented; high-risk 66 → 32 | Pass |
| 15 | Upload a dataset | Data quality score and grade shown with its 4 checks | Pass |
| 16 | Download executive summary | One-page PDF with risk index, changes, actions | Pass |
| 17 | Call the what-if API without the security token | Rejected (CSRF protection) | Pass |
| 18 | Run `python manage.py test core` | 12 automated tests pass | Pass |

---

## Part 16: Advanced features (what makes the project stand out)

All of these use free, open-source libraries and run offline. Learn the one-line explanation for each.

### 16.1 Explainable AI: the "Why?" button (HR)
- **What:** for every high-risk employee, a bar chart shows *why* the model gave that risk.
- **How:** **SHAP** (SHapley Additive exPlanations, from game theory). It splits
  *"this employee's risk − average risk"* into a contribution from each factor.
  Red bars add risk; green bars reduce it. Example: average 33.9% → employee #1080 83.5%, mainly
  because of age 19 (+13 points) and low income (+11 points).
- **File:** `core/analytics/explain.py`
- **Say:** "Our model is not a black box. Every prediction comes with its reasons."

### 16.2 What-if simulator (prescriptive analytics)
- **One employee (HR):** change overtime, satisfaction, salary and so on, and the saved model re-scores instantly.
- **Company policy (HR):** e.g. "remove overtime for 30% of overtime workers + 5% hike + promote overdue
  employees", which gives about **17 resignations prevented** on the sample data.
- **Budget what-if (Finance):** slide a department's spending down and see who stays within budget.
- **Reorder what-if (Inventory):** enter an order quantity and delivery time and see whether stock runs out first.
- **Files:** `core/analytics/simulate.py`, the HR/Finance/Inventory page templates
- **Say:** "Descriptive analytics says what happened, predictive says what will happen, and
  **prescriptive** says what to do about it. The what-if simulator is our prescriptive layer."

### 16.3 Data quality score
- Every upload gets a score out of 100 and a grade (A–D) from 4 checks:
  completeness 35%, validity 25%, uniqueness 20%, coverage of optional columns 20%.
- **File:** `quality_score()` in `core/analytics/preprocess.py`
- **Say:** "Garbage in, garbage out, so we measure data quality before trusting the analysis."

### 16.4 Risk trend over time (backtesting)
- The same models are re-run on the data *as it was* at the end of each of the previous 6 months.
  The overview shows how each department's risk moved (e.g. Finance 64 → 43).
- **Files:** `history()` in `core/analytics/engine.py`; the `RiskSnapshot` table
- **Say:** "This is called backtesting. We don't invent history; we recompute it from the data."

### 16.5 Cross-department insights
- **Correlation** of monthly expenses, revenue and inventory demand (e.g. revenue and demand r = +0.64).
- **Growth gap:** are expenses growing faster than revenue?
- **Hotspots:** the same department flagged by two modules (e.g. Sales: high attrition **and** declining sales).
- **File:** `core/analytics/cross.py`

### 16.6 Model performance page
- Confusion matrix (correct / false alarm / missed / caught), ROC curve, algorithm comparison, and
  actual-vs-predicted for the 3 held-out months. A **Retrain** button re-runs the analysis.
- **Say:** "Every model is tested on data it never saw during training."

### 16.7 Role-based access control
- **Administrator** (everything + users), **Top Management** (all departments), **Department Head**
  (only their department). Enforced on every page, the API and the downloads (HTTP 403 otherwise).
- **Files:** `core/access.py`, `Profile` model. Roles are set in User Management.

### 16.8 Email alerts
- When an analysis raises **High** alerts, each user who can see that department gets one summary email.
- Always stored in the **Email Alerts** outbox; really sent through Gmail (free, App Password) when
  `ES_EMAIL_USER` / `ES_EMAIL_PASSWORD` are set (see README). Passwords are never stored in files.
- **File:** `core/notify.py`

### 16.9 Auto-written executive summary (PDF)
- The Reports page writes a plain-English summary (risk index, what changed, cross-department findings,
  recommended action per alert) and exports it as a PDF with **reportlab**.
- Sentences come from **rules**, not from an AI chatbot, so they are predictable and explainable.
- **File:** `core/exec_report.py`

### 16.10 Viva questions on the new features
1. *What is SHAP?* A method from game theory that fairly splits a prediction into the contribution of each
   input factor. The contributions add up to "this prediction − average prediction".
2. *Why is explainability important?* Managers must trust and verify the AI before acting, and it helps
   detect unfair or wrong reasons.
3. *What is prescriptive analytics?* Recommending or testing actions ("what should we do?"). Our what-if
   simulator and recommended actions do this.
4. *Does the what-if simulator retrain the model?* No. The saved model re-scores the changed data, which
   takes under a second.
5. *How is the data quality score calculated?* A weighted average of completeness, validity, uniqueness
   and coverage (35/25/20/20).
6. *What is backtesting?* Re-running the model on past cut-off dates to see what it would have said then.
7. *What does a correlation of +0.64 mean?* The two series tend to rise and fall together (moderately
   strong). Correlation does not prove one causes the other.
8. *What is a confusion matrix?* A 2×2 table of predicted vs actual: correct, false alarms, missed, caught.
9. *What is a ROC curve / ROC-AUC?* It shows how many leavers are caught versus false alarms at every
   threshold. AUC 0.88 means good ranking (0.5 = random).
10. *How is access control enforced?* Every view checks the user's role and department on the server
    (`access.py`); hiding menu items alone is not security.
11. *How do you protect the what-if API?* Login required, role check, and Django CSRF tokens on POST requests.
12. *Why not an AI chatbot?* It needs a paid API and internet; it is planned as a future enhancement.
