"""Generate GitHub, recommendations and Power BI documentation from actual results."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import POWERBI, ROOT


def _table(headers: list[str], rows: list[list]) -> str:
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"]*len(headers)) + " |"] + ["| " + " | ".join(str(v).replace("|", "\\|") for v in row) + " |" for row in rows])


def write_insights(analysis: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([{"Priority":i["priority"],"Finding":i["title"],"Evidence":i["evidence"],"Recommendation":i["recommendation"],"Metric":i["metric"]} for i in analysis["insights"]]).to_csv(path,index=False)


def write_recommendations(analysis: dict, path: Path) -> Path:
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    rows=[[i["priority"],i["title"],i["evidence"],i["recommendation"],i["metric"]] for i in analysis["insights"] if i["id"]!="baseline"]
    text="# Strategic Customer Retention Recommendations\n\n## DATHON Internship — Task 3\n\nThese recommendations are evidence-linked to the uploaded Telco dataset. They are hypotheses for controlled retention pilots, not causal claims.\n\n" + _table(["Priority","Finding","Evidence","Recommended action","Measure"],rows) + "\n\n## 90-day action plan\n\n1. **Days 1–14:** validate eligibility, deduplicate customer IDs, define holdout/control groups and outreach caps.\n2. **Days 15–45:** pilot early-tenure onboarding, contract migration, payment experience and fiber/support interventions.\n3. **Days 46–90:** compare churn, engagement, opt-outs and incentive margin versus control; scale only if lift and economics are acceptable.\n\n## Guardrails\n\n- Segment flags overlap; never add segment customer counts together.\n- High monthly charges means MonthlyCharges >= the fixed full-dataset Q3; ties are included.\n- Explicit `TechSupport = No` excludes `No internet service`.\n- No causal effect, revenue saving or forecast is claimed.\n"
    path.write_text(text,encoding="utf-8"); return path


def write_readme(analysis: dict, audit: dict, root: Path = ROOT) -> Path:
    k=analysis["kpis"]; cohort=analysis["cohort_summary"]; contract=analysis["contract"]; payment=analysis["payment"]; risk=analysis["risk_segments"]
    cohort_rows=[[r.TenureCohort,f"{int(r.Customers):,}",f"{int(r.Churned):,}",f"{r.ChurnRatePct:.2f}%",f"{r.RetentionRatePct:.2f}%"] for _,r in cohort.iterrows()]
    risk_rows=[[r.Segment,f"{int(r.Customers):,}",f"{int(r.Churned):,}",f"{r.ChurnRatePct:.2f}%",f"{r.LiftVsBaselinePp:+.2f} pp"] for _,r in risk.iterrows()]
    text=f'''# Customer Cohort & Churn Analytics

**DATHON Internship — Task 3 | Professional analytics application**

A functional Dash application and reproducible analysis built exclusively from the uploaded `telco_customer_churn.csv`. No synthetic customer records, acquisition dates, historical monthly snapshots, or fabricated findings are used.

## Executive snapshot

| KPI | Actual result |
| --- | ---: |
| Total customers | {k['total_customers']:,} |
| Churned customers | {k['churned_customers']:,} |
| Retained customers | {k['retained_customers']:,} |
| Churn rate | {k['churn_rate_pct']:.2f}% |
| Retention rate | {k['retention_rate_pct']:.2f}% |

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

- Verified shape: **{audit['shape'][0]:,} rows × {audit['shape'][1]} columns**.
- Source SHA-256: `{audit['source_sha256']}`.
- `customerID` is unique and valid; no duplicate rows or IDs were found.
- `TotalCharges` has **{audit['blank_total_charges']} blanks**, all at tenure 0 and all retained. They are imputed to numeric 0.0 and flagged with `TotalChargesWasBlank`.
- No rows were removed; the original CSV is preserved byte-for-byte.
- Categorical domains and service dependencies are validated. `No internet service` is a valid category, not missing data.
- High monthly charges means `MonthlyCharges >= {k['monthly_charges_q3']:.2f}` (full-dataset Q3; ties included).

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
.venv\\Scripts\\activate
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

{_table(['Tenure cohort','Customers','Churned','Churn rate','Retention rate'],cohort_rows)}

- Month-to-month churn: **{contract.loc[contract.Contract.eq('Month-to-month'),'ChurnRatePct'].iloc[0]:.2f}%**; two-year: **{contract.loc[contract.Contract.eq('Two year'),'ChurnRatePct'].iloc[0]:.2f}%**.
- Electronic check churn: **{payment.loc[payment.PaymentMethod.eq('Electronic check'),'ChurnRatePct'].iloc[0]:.2f}%**; credit card (automatic): **{payment.loc[payment.PaymentMethod.eq('Credit card (automatic)'),'ChurnRatePct'].iloc[0]:.2f}%**.
- Fiber optic + short tenure: **{risk.loc[risk.SegmentKey.eq('FIBER_SHORT'),'ChurnRatePct'].iloc[0]:.2f}%** observed churn.
- Month-to-month + Electronic check + short tenure: **{risk.loc[risk.SegmentKey.eq('MTM_ECHECK_SHORT'),'ChurnRatePct'].iloc[0]:.2f}%** observed churn.

### High-risk segment comparison

{_table(['Segment','Customers','Churned','Churn rate','Lift vs global baseline'],risk_rows)}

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
'''
    out=Path(root)/"README.md"; out.write_text(text,encoding="utf-8"); return out


def write_dashboard_docs(analysis: dict, path: Path = POWERBI / "documentation.md") -> Path:
    k=analysis["kpis"]
    mtm=analysis["contract"].loc[analysis["contract"].Contract.eq("Month-to-month")].iloc[0]
    echeck=analysis["payment"].loc[analysis["payment"].PaymentMethod.eq("Electronic check")].iloc[0]
    early=analysis["cohort_summary"].iloc[0]
    text=f'''# Power BI implementation documentation

## Status

A genuine `dashboard.pbix` is **not included**. Power BI Desktop is unavailable in this Linux environment. The files in this folder are real preparation artifacts, not screenshots or mockups.

## Import and model

1. Open Power BI Desktop on Windows and create a blank report.
2. Create a Text parameter named `DataFolder` pointing to this project's `powerbi/data` folder.
3. Create a blank query for each `.pq` file in `PowerQuery/`, name it after the file and paste its contents into Advanced Editor.
4. Load the fact and dimension tables. `FactCustomers` has {k['total_customers']:,} rows, one per `CustomerID`.
5. Create the one-to-many, single-direction relationships listed in `model.json`.
6. Keep `DimRiskSegment` disconnected; its segment measures use `SELECTEDVALUE` and fact flag filters.
7. Apply `theme.json` and the sort-by columns in `model.json`.

## DAX

Create each measure from `dax_measures.md` in `FactCustomers`. Rates return 0–1 and should be formatted as percentages with 2 decimals. The global baseline is {k['churn_rate_pct']:.2f}%; retention is {k['retention_rate_pct']:.2f}%.

## Five Power BI dashboard pages

1. **Customer Churn Overview:** KPI cards, churn donut, contract overview, data-quality note.
2. **Customer Cohort Analysis:** cohort × contract retention matrix, cohort × internet heatmap, cohort churn and tenure distribution.
3. **Contract and Payment Analysis:** contract and payment churn bars, comparison tables and cross heatmap.
4. **High-Risk Customer Analysis:** disconnected risk-segment axis, segment counts/rates and lift versus global baseline.
5. **Business Insights and Recommendations:** static evidence-linked narrative and action plan.

The separate sixth **Churn Visualization** section belongs to the Dash application. In Power BI, its cohort, contract/payment and risk charts are distributed across pages 2–4; an optional monthly-charge box plot can be added to page 4. Use `dashboard_spec.json` for field mappings and visual layout. Sync Contract, PaymentMethod, TenureCohort and InternetService slicers across analytical pages 1–4. The insights narrative on page 5 is explicitly full-dataset and static.

## Validation

- Global: {k['total_customers']:,} customers; {k['churned_customers']:,} churned; {k['retained_customers']:,} retained.
- Month-to-month: {int(mtm.Customers):,} customers; {int(mtm.Churned):,} churned; {mtm.ChurnRatePct:.2f}% churn.
- Electronic check: {int(echeck.Customers):,} customers; {int(echeck.Churned):,} churned; {echeck.ChurnRatePct:.2f}% churn.
- 0–12 months: {int(early.Customers):,} customers; {int(early.Churned):,} churned; {early.ChurnRatePct:.2f}% churn.
- Reconcile all values with `validation_checks.csv` after import.

## Remaining Desktop steps

Build the five pages, validate slicer and cross-filter behavior in Power BI Desktop, then save as `powerbi/dashboard.pbix`. The Power Query and DAX artifacts were structurally checked in Python but were not executed in Desktop.
'''
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(text,encoding="utf-8"); return path
