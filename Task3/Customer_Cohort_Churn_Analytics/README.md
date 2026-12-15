# Customer Cohort & Churn Analytics

**DATHON Internship — Task 3 | Professional analytics application**

A functional Dash application and reproducible analysis built exclusively from the uploaded `telco_customer_churn.csv`. No synthetic customer records, acquisition dates, historical monthly snapshots, or fabricated findings are used.

## Executive snapshot

| KPI | Actual result |
| --- | ---: |
| Total customers | 7,043 |
| Churned customers | 1,869 |
| Retained customers | 5,174 |
| Churn rate | 26.54% |
| Retention rate | 73.46% |

These are snapshot proportions, not monthly or annual churn rates. The dataset contains current tenure, not observation dates or monthly customer snapshots.

## Application sections

The application contains exactly these six sections:

1. **Customer Churn Overview** — baseline KPIs, churn distribution, data quality and key signals.
2. **Customer Cohort Analysis** — six tenure cohorts, retention matrix and cohort table.
3. **Contract and Payment Analysis** — counts, churn and retention comparisons.
4. **High-Risk Customer Analysis** — individual flags, intersections and observed churn probability.
5. **Churn Visualization** — interactive cohort, contract/payment, monthly-charge and risk charts.
6. **Business Insights and Recommendations** — evidence-linked actions and a 90-day pilot plan.

Global filters for contract, payment method, tenure cohort and internet service update analytical charts and KPIs. The recommendations page is explicitly based on the full dataset.

## Official deliverables

1. **Cohort Retention Matrix Visualization:** `visualizations/cohort_retention_matrix.png` and the interactive cohort page.
2. **Customer Churn Analysis Report:** `reports/Customer_Churn_Analysis_Report.pdf`.
3. **Strategic Customer Retention Recommendations:** `reports/Strategic_Customer_Retention_Recommendations.md`, the PDF and the application insights page.

Additional related outputs include an Excel workbook, analytical CSVs, an executed notebook and Power BI preparation files.

## Dataset and cleaning

- Verified shape: **7,043 rows × 21 columns**.
- Source SHA-256: `16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91`.
- `customerID` is unique and valid; no duplicate rows or IDs were found.
- `TotalCharges` has **11 blanks**, all at tenure 0 and all retained. They are imputed to numeric 0.0 and flagged with `TotalChargesWasBlank`.
- No rows were removed; the original CSV is preserved byte-for-byte.
- Categorical domains and service dependencies are validated. `No internet service` is a valid category, not missing data.
- High monthly charges means `MonthlyCharges >= 89.85` (full-dataset Q3; ties included).

## Technologies

- **Application:** Python 3.11+, Dash, Plotly, Pandas, NumPy.
- **Static visualizations:** Matplotlib and Seaborn.
- **Reporting:** ReportLab PDF, Pypdf validation, Pillow.
- **Excel:** OpenPyXL workbook with summary sheets, cohort matrix and native charts.
- **Notebook:** Jupyter / nbclient (executed notebook included).
- **Power BI:** Desktop, Power Query and DAX preparation files; native PBIX is not generated in this Linux environment.

## Project structure

```text
Customer_Cohort_Churn_Analytics/
├── app/
│   ├── app.py
│   ├── charts.py
│   ├── assets/
│   └── screenshots/
├── data/
│   ├── telco_customer_churn.csv
│   └── cleaned_dataset.csv
├── src/
│   ├── data_cleaning.py
│   ├── churn_analysis.py
│   ├── cohort_analysis.py
│   ├── visualizations.py
│   ├── report.py
│   ├── run_analysis.py
│   └── validate_project.py
├── visualizations/
│   ├── cohort_retention_matrix.png
│   ├── churn_heatmap.png
│   ├── contract_analysis.png
│   ├── payment_analysis.png
│   └── high_risk_analysis.png
├── reports/
│   ├── Customer_Churn_Analysis_Report.pdf
│   ├── Customer_Churn_Analysis.xlsx
│   ├── Strategic_Customer_Retention_Recommendations.md
│   ├── validation_report.md
│   ├── browser_validation.md
│   └── tables/
├── powerbi/
│   ├── documentation.md
│   ├── dax_measures.md
│   ├── dashboard_spec.json
│   ├── model.json
│   ├── theme.json
│   ├── validation_checks.csv
│   ├── data/
│   └── PowerQuery/
├── notebooks/
├── tests/
├── README.md
├── requirements.txt
└── .gitignore
```

## Installation

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
pip install -r requirements.txt
```

## Execution instructions

Run the application from the project root:

```bash
python -m app.app
```

Open `http://localhost:8050` locally. The server binds to `0.0.0.0`; set `PORT` to use another port.

Regenerate all analytical deliverables and run validation:

```bash
python -m src.run_analysis
python -m src.validate_project
python -m pytest -q
```

The application reads the uploaded dataset through the validated cleaning pipeline. It does not call external APIs or require credentials.

Optional real-browser checks (start the application first):

```bash
pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py --screenshots
```

If Chromium is already installed, pass `--executable /path/to/chromium`. The script checks navigation, filters, reset, empty selections, Plotly hover, downloads and mobile layout; it writes `reports/browser_validation.md`.

## Analytical methodology

- **Baseline:** churn = Yes / total; retention = No / total.
- **Cohorts:** 0–12, 13–24, 25–36, 37–48, 49–60 and 61–72 months, based on current tenure.
- **Retention matrix:** cohort × contract; each cell is retained / customers in that cell. The overall column is a weighted cohort summary, not an average of contract rates.
- **Contract/payment heatmap:** churn rate within each contract/payment cell, fixed 0–100% scale.
- **Risk flags:** Fiber optic, explicit No Tech Support, Month-to-month, high monthly charges, short tenure and Electronic check. Intersections overlap and must not be summed.
- **Observed churn probability:** churned / customers in a segment. This is descriptive, not a trained predictive model.

## Key findings

| Tenure cohort | Customers | Churned | Churn rate | Retention rate |
| --- | --- | --- | --- | --- |
| 0–12 months | 2,186 | 1,037 | 47.44% | 52.56% |
| 13–24 months | 1,024 | 294 | 28.71% | 71.29% |
| 25–36 months | 832 | 180 | 21.63% | 78.37% |
| 37–48 months | 762 | 145 | 19.03% | 80.97% |
| 49–60 months | 832 | 120 | 14.42% | 85.58% |
| 61–72 months | 1,407 | 93 | 6.61% | 93.39% |

- Month-to-month churn: **42.71%**; two-year: **2.83%**.
- Electronic check churn: **45.29%**; credit card (automatic): **15.24%**.
- Fiber optic + short tenure: **69.88%** observed churn.
- Month-to-month + Electronic check + short tenure: **63.10%** observed churn.

### High-risk segment comparison

| Segment | Customers | Churned | Churn rate | Lift vs global baseline |
| --- | --- | --- | --- | --- |
| Fiber optic | 3,096 | 1,297 | 41.89% | +15.36 pp |
| No Tech Support | 3,473 | 1,446 | 41.64% | +15.10 pp |
| Month-to-month | 3,875 | 1,655 | 42.71% | +16.17 pp |
| High monthly charges | 1,771 | 580 | 32.75% | +6.21 pp |
| Short tenure (0–12) | 2,186 | 1,037 | 47.44% | +20.90 pp |
| Electronic check | 2,365 | 1,071 | 45.29% | +18.75 pp |
| MTM + e-check + short tenure | 954 | 602 | 63.10% | +36.57 pp |
| Fiber optic + no Tech Support | 2,230 | 1,101 | 49.37% | +22.84 pp |
| 4+ risk flags | 2,083 | 1,183 | 56.79% | +30.26 pp |
| Fiber optic + short tenure | 923 | 645 | 69.88% | +43.34 pp |

## Strategic recommendations

- **P1:** 30/60/90-day onboarding for short-tenure customers.
- **P1:** transparent long-term contract incentives and renewal reminders.
- **P1:** payment-journey audit, opt-in autopay and clear reminders.
- **P1:** fiber activation/reliability checks and targeted technical support.
- **P1:** deduplicated campaigns for overlapping risk groups; cap outreach frequency.
- **P3:** plan-value review for high monthly-charge customers.

Every recommendation is tied to a measured association. Use holdout/control groups and evaluate churn, engagement, opt-outs and incentive margin before rollout.

## Power BI status

A genuine `powerbi/dashboard.pbix` is **not included** because Power BI Desktop is unavailable in this Linux environment. No screenshot or mockup is presented as a PBIX.

The fallback includes star-schema CSVs, typed Power Query scripts, DAX measures, theme, model relationships, a five-page Power BI dashboard specification and Python validation values. The web application has six sections; Power BI distributes the visualization charts across its analytical pages. Follow `powerbi/documentation.md` to import, build, validate and save `powerbi/dashboard.pbix` on Windows.

## Screenshots

Actual screenshots of the functional Dash application:

![Customer Churn Overview](app/screenshots/overview.png)

![Customer Cohort Analysis](app/screenshots/cohorts.png)

![Contract and Payment Analysis](app/screenshots/contracts-payments.png)

![High-Risk Customer Analysis](app/screenshots/risk.png)

![Churn Visualization](app/screenshots/visualizations.png)

![Business Insights and Recommendations](app/screenshots/insights.png)

Mobile captures at 390 pixels wide are also available: [mobile overview](app/screenshots/mobile-overview.png) and [mobile risk](app/screenshots/mobile-risk.png).

## Validation and GitHub submission

- `python -m src.validate_project` checks source integrity, calculations, charts, PDF, notebook, Excel and Power BI model exports.
- `python -m pytest -q` tests analytical logic and application routes.
- The repository is ready to upload to a **public GitHub repository**; publishing requires your GitHub account.

```bash
git init
git add .
git commit -m "DATHON Task 3: customer cohort and churn analytics"
git branch -M main
git remote add origin <your-repository-url>
git push -u origin main
```

Do not commit passwords, credentials, virtual environments or caches. `.gitignore` excludes generated caches. Review dataset redistribution terms before public publishing if required by your organization.
