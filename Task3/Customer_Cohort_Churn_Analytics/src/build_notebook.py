"""Build and execute the project notebook without external data or hidden state."""
from __future__ import annotations

from pathlib import Path

import nbformat
from nbclient import NotebookClient

from .config import ROOT


def build_notebook(path: Path = ROOT / "notebooks" / "customer_churn_analysis.ipynb", execute: bool = True) -> Path:
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    nb=nbformat.v4.new_notebook(metadata={"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python","version":"3"}})
    def md(text): nb.cells.append(nbformat.v4.new_markdown_cell(text))
    def code(text): nb.cells.append(nbformat.v4.new_code_cell(text))
    md("# DATHON Internship — Task 3\n## Customer Cohort & Churn Analytics\n\n**Source:** uploaded `telco_customer_churn.csv` only. This notebook preserves the raw file, documents cleaning, computes actual KPIs, and builds tenure-vintage cohorts. No acquisition dates or historical monthly snapshots are fabricated.")
    code("from pathlib import Path\nimport json\nimport pandas as pd\nimport numpy as np\nfrom IPython.display import display, Image\n\nROOT = Path.cwd()\nif not (ROOT / 'data' / 'telco_customer_churn.csv').exists():\n    ROOT = ROOT.parent\nimport sys\nif str(ROOT) not in sys.path:\n    sys.path.insert(0, str(ROOT))\nfrom src.data_cleaning import clean_dataset\nfrom src.run_analysis import build_analysis\nfrom src.config import RAW_PATH, CLEANED_PATH, VISUALS\nprint('Project root:', ROOT)")
    md("## 1. Dataset inspection and cleaning\n\nThe raw CSV is read without modification. Blank `TotalCharges` values are imputed to 0 only when tenure is 0; those rows are flagged. Duplicate IDs, invalid categories and inconsistent service values are rejected rather than silently removed.")
    code("df, audit = clean_dataset(ROOT / 'data' / 'telco_customer_churn.csv', ROOT / 'data' / 'cleaned_dataset.csv')\nprint('Shape:', audit['shape'])\nprint('Raw dtypes:', audit['raw_dtypes'])\nprint('Blank TotalCharges:', audit['blank_total_charges'])\nprint('Duplicate rows / IDs:', audit['duplicate_rows'], audit['duplicate_customer_ids'])\nprint('Rows removed:', audit['rows_removed'])\ndisplay(pd.DataFrame({'column': audit['columns'], 'unique': [audit['unique_counts'][c] for c in audit['columns']]}))")
    md("## 2. Baseline KPIs and EDA\n\nChurn and retention are snapshot proportions. The denominator is all valid customer records.")
    code("analysis = build_analysis(df)\nk = analysis['kpis']\ndisplay(pd.DataFrame([{'Total customers':k['total_customers'], 'Churned':k['churned_customers'], 'Retained':k['retained_customers'], 'Churn rate %':round(k['churn_rate_pct'],2), 'Retention rate %':round(k['retention_rate_pct'],2)}]))\ndisplay(analysis['numeric_summary'])\ndisplay(analysis['churn_numeric_summary'])\ndisplay(analysis['categorical_summary'].query(\"Feature in ['gender','SeniorCitizen','InternetService','Contract','PaymentMethod']\"))")
    code("display(Image(filename=str(ROOT / 'visualizations' / 'churn_distribution.png')))\ndisplay(Image(filename=str(ROOT / 'visualizations' / 'customer_demographics.png')))")
    md("## 3. Tenure-vintage cohort analysis\n\nCohorts use current tenure: 0–12, 13–24, 25–36, 37–48, 49–60 and 61–72 months. Retention is `Churn = No` / customers in that cohort. This is not a survival curve or historical monthly retention record.")
    code("display(analysis['cohort_summary'][['TenureCohort','Customers','Churned','Retained','ChurnRatePct','RetentionRatePct']])\ndisplay(Image(filename=str(ROOT / 'visualizations' / 'cohort_retention_matrix.png')))")
    md("## 4. Contract and payment analysis\n\nRates are computed within each category. Counts are shown to avoid comparing raw volumes as if they were rates.")
    code("display(analysis['contract'][['Contract','Customers','Churned','ChurnRatePct','RetentionRatePct']])\ndisplay(analysis['payment'][['PaymentMethod','Customers','Churned','ChurnRatePct','RetentionRatePct']])\ndisplay(Image(filename=str(ROOT / 'visualizations' / 'churn_heatmap.png')))")
    md("## 5. High-risk segmentation\n\nSix transparent flags: Fiber optic, explicit No Tech Support, Month-to-month, high monthly charges (>= full-dataset Q3), short tenure (0–12), and Electronic check. Segments overlap; do not sum them as unique customers. `No internet service` is distinct from explicit `No` Tech Support.")
    code("display(analysis['risk_segments'][['Segment','SegmentType','Customers','Churned','ChurnRatePct','LiftVsBaselinePp']])\ndisplay(Image(filename=str(ROOT / 'visualizations' / 'high_risk_analysis.png')))")
    md("## 6. Business insights and recommendations\n\nEvery recommendation is tied to a measured association. Use controlled pilots; do not infer causality from this snapshot.")
    code("for item in analysis['insights']:\n    print(f\"{item['priority']} | {item['title']}\")\n    print('Evidence:', item['evidence'])\n    print('Action:', item['recommendation'])\n    print('Monitor:', item['metric'])\n    print()")
    md("## 7. Validation and Power BI handoff\n\nThe Python pipeline validates reconciliation and model integrity. Power BI Desktop is unavailable in this Linux environment, so a genuine `.pbix` is not included. The project supplies typed Power Query scripts, DAX, theme, model and five-page implementation documentation in `powerbi/`.")
    code("from src.churn_analysis import validate_analysis\nchecks = validate_analysis(df, analysis)\nprint(json.dumps(checks, indent=2))\nassert all(checks.values())\nassert df.customerID.is_unique\nassert df.TotalChargesWasBlank.sum() == audit['blank_total_charges']\nassert df.ChurnFlag.sum() == k['churned_customers']\nprint('Validation passed.')")
    nbformat.validate(nb)
    if execute:
        # Ensure chart artifacts exist before display cells run.
        project_root = path.resolve().parents[1]
        if not (project_root / 'visualizations' / 'churn_distribution.png').exists():
            from src.visualizations import plot_all
            from src.data_cleaning import clean_dataset
            from src.run_analysis import build_analysis
            frame, _ = clean_dataset(project_root / 'data' / 'telco_customer_churn.csv', project_root / 'data' / 'cleaned_dataset.csv')
            plot_all(frame, build_analysis(frame), project_root / 'visualizations')
        client=NotebookClient(nb,timeout=240,kernel_name='python3',resources={'metadata':{'path':str(project_root)}})
        client.execute()
        nbformat.validate(nb)
    nbformat.write(nb,path)
    return path
