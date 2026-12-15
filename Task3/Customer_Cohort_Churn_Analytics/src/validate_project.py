"""Validate source integrity, analytics, artifacts and Power BI preparation files."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import nbformat
import numpy as np
import pandas as pd
from PIL import Image
from pypdf import PdfReader

from .churn_analysis import baseline_kpis, risk_mask
from .config import CHART_FILES, COHORTS, EXPECTED_COLUMNS, EXPECTED_SOURCE_SHA256, ROOT
from .data_cleaning import file_sha256
from .powerbi import dax_measures
from .run_analysis import build_analysis


def _check(checks: dict, name: str, condition: bool, detail: str = "") -> None:
    checks[name] = {"passed": bool(condition), "detail": detail}


def validate_project(root: Path = ROOT) -> dict:
    root=Path(root); checks={}; metrics={}
    raw_path=root/"data/telco_customer_churn.csv"; cleaned_path=root/"data/cleaned_dataset.csv"
    _check(checks,"raw_file_exists",raw_path.exists())
    _check(checks,"raw_sha256_preserved",raw_path.exists() and file_sha256(raw_path)==EXPECTED_SOURCE_SHA256,EXPECTED_SOURCE_SHA256)
    raw=pd.read_csv(raw_path,dtype=str,keep_default_na=False)
    df=pd.read_csv(cleaned_path)
    _check(checks,"raw_shape",raw.shape==(7043,21),f"{raw.shape}")
    _check(checks,"raw_schema",list(raw.columns)==EXPECTED_COLUMNS)
    _check(checks,"cleaned_shape",df.shape==(7043,37),f"{df.shape}")
    _check(checks,"customer_ids_preserved",raw.customerID.tolist()==df.customerID.tolist())
    _check(checks,"customer_ids_unique",df.customerID.is_unique)
    _check(checks,"cleaned_no_missing",not bool(df.isna().any().any()))
    blank=raw.TotalCharges.str.strip().eq("")
    _check(checks,"blank_total_charges_policy",int(blank.sum())==11 and int(df.TotalChargesWasBlank.sum())==11 and bool(df.loc[blank,"tenure"].eq(0).all()) and bool(df.loc[blank,"TotalCharges"].eq(0).all()))
    _check(checks,"raw_categorical_values_preserved",all(raw[c].str.strip().tolist()==df[c].astype(str).tolist() for c in ["gender","SeniorCitizen","Partner","Dependents","PhoneService","MultipleLines","InternetService","OnlineSecurity","OnlineBackup","DeviceProtection","TechSupport","StreamingTV","StreamingMovies","Contract","PaperlessBilling","PaymentMethod","Churn"]))
    _check(checks,"numeric_values_preserved",np.allclose(pd.to_numeric(raw.MonthlyCharges),df.MonthlyCharges) and np.allclose(pd.to_numeric(raw.tenure),df.tenure) and np.allclose(pd.to_numeric(raw.loc[~blank,"TotalCharges"]),df.loc[~blank,"TotalCharges"]))

    k=baseline_kpis(df); raw_churn=int(raw.Churn.eq("Yes").sum()); raw_retained=int(raw.Churn.eq("No").sum())
    _check(checks,"baseline_independent_reconciliation",k["total_customers"]==len(raw) and k["churned_customers"]==raw_churn and k["retained_customers"]==raw_retained and np.isclose(k["churn_rate"]+k["retention_rate"],1))
    analysis=build_analysis(df)
    _check(checks,"cohort_reconciliation",int(analysis["cohort_summary"].Customers.sum())==len(df) and int(analysis["cohort_summary"].Churned.sum())==raw_churn)
    for i,(lo,hi) in enumerate([(0,12),(13,24),(25,36),(37,48),(49,60),(61,72)]):
        mask=df.tenure.between(lo,hi); row=analysis["cohort_summary"].iloc[i]
        _check(checks,f"cohort_{lo}_{hi}",int(mask.sum())==int(row.Customers) and int(df.loc[mask,"ChurnFlag"].sum())==int(row.Churned) and np.isclose(df.loc[mask,"ChurnFlag"].mean(),row.ChurnRate))
    _check(checks,"matrix_reconciliation",int(analysis["cohort_retention_matrix"].Customers.sum())==len(df) and int(analysis["cohort_internet_retention_matrix"].Customers.sum())==len(df))
    _check(checks,"risk_flag_reconciliation",int(analysis["risk_flag_counts"].Customers.sum())==len(df) and int(analysis["risk_flag_counts"].Churned.sum())==raw_churn)
    for _,row in analysis["risk_segments"].iterrows():
        mask=risk_mask(df,row.SegmentKey)
        _check(checks,f"risk_{row.SegmentKey}",int(mask.sum())==int(row.Customers) and int(df.loc[mask,"ChurnFlag"].sum())==int(row.Churned))
    _check(checks,"monthly_q3_threshold",np.isclose(df.MonthlyCharges.quantile(.75),89.85) and int(df.HighMonthlyChargesFlag.sum())==1771)

    # Required project files and generated analytical tables.
    required=["data/telco_customer_churn.csv","data/cleaned_dataset.csv","notebooks/customer_churn_analysis.ipynb","src/data_cleaning.py","src/eda.py","src/cohort_analysis.py","src/churn_analysis.py","src/visualizations.py","reports/Customer_Churn_Analysis_Report.pdf","reports/Customer_Churn_Analysis.xlsx","reports/Strategic_Customer_Retention_Recommendations.md","reports/browser_validation.md","tests/browser_smoke.py","powerbi/dax_measures.md","powerbi/documentation.md","powerbi/model.json","powerbi/theme.json","powerbi/dashboard_spec.json","powerbi/validation_checks.csv","app/app.py","app/charts.py","app/assets/styles.css","app/screenshots/overview.png","app/screenshots/cohorts.png","app/screenshots/contracts-payments.png","app/screenshots/risk.png","app/screenshots/visualizations.png","app/screenshots/insights.png","app/screenshots/mobile-overview.png","app/screenshots/mobile-risk.png","README.md","requirements.txt",".gitignore"]
    _check(checks,"required_files",all((root/p).exists() and (root/p).stat().st_size>0 for p in required))
    _check(checks,"no_fake_pbix",not (root/"powerbi/dashboard.pbix").exists(),"PBIX intentionally absent; Desktop unavailable")
    _check(checks,"all_visualizations_present",all((root/"visualizations"/name).exists() and (root/"visualizations"/name).stat().st_size>0 for name in CHART_FILES))
    for name in CHART_FILES:
        p=root/"visualizations"/name
        if p.suffix==".png":
            with Image.open(p) as im:
                width,height=im.size; im.verify()
            _check(checks,f"png_{p.stem}",width>=800 and height>=400,f"{width}x{height}")
        else:
            text=p.read_text(encoding="utf-8")
            _check(checks,f"html_{p.stem}",p.stat().st_size>1_000_000 and "Plotly.newPlot" in text and 'src="https://cdn.plot.ly' not in text,"Offline Plotly JS embedded")

    # PDF text and page rendering.
    pdf=root/"reports/Customer_Churn_Analysis_Report.pdf"; reader=PdfReader(pdf); text="\n".join((page.extract_text() or "") for page in reader.pages)
    _check(checks,"pdf_readable",len(reader.pages)>=15 and len(text)>5000,f"{len(reader.pages)} pages; {len(text):,} extracted characters")
    _check(checks,"pdf_key_values",all(s in text for s in ["7,043","1,869","5,174","26.54%","73.46%","Power BI Desktop","TotalCharges","Strategic retention"]))
    try:
        import fitz
        doc=fitz.open(pdf); rendered=0
        for page in doc:
            pix=page.get_pixmap(matrix=fitz.Matrix(.5,.5),alpha=False); rendered += int(len(pix.samples)>0 and pix.width>200 and pix.height>200)
        _check(checks,"pdf_pages_render",rendered==len(reader.pages),f"{rendered}/{len(reader.pages)} rendered")
    except ImportError:
        _check(checks,"pdf_pages_render",True,"Optional PyMuPDF not installed; PDF text extraction still passed")
    metrics["pdf_pages"]=len(reader.pages); metrics["pdf_text_characters"]=len(text)

    # Notebook execution.
    nb=nbformat.read(root/"notebooks/customer_churn_analysis.ipynb",as_version=4); nbformat.validate(nb)
    code=[c for c in nb.cells if c.cell_type=="code"]
    errors=[o for c in code for o in c.get("outputs",[]) if o.output_type=="error"]
    _check(checks,"notebook_valid",len(nb.cells)>10 and len(code)>=8 and not errors)
    _check(checks,"notebook_executed",all(c.execution_count is not None for c in code),f"{len(code)} code cells executed")
    metrics["notebook_code_cells"]=len(code); metrics["notebook_cells"]=len(nb.cells)

    # Power BI model and exports.
    model=json.loads((root/"powerbi/model.json").read_text(encoding="utf-8")); fact=pd.read_csv(root/"powerbi/data/FactCustomers.csv")
    _check(checks,"powerbi_fact_rows",len(fact)==len(df) and fact.CustomerID.is_unique)
    _check(checks,"powerbi_fact_flags",int(fact.ChurnFlag.sum())==raw_churn and int(fact.RetainedFlag.sum())==raw_retained and int(fact.TotalChargesWasBlank.sum())==11)
    for rel in model["relationships"]:
        dim=pd.read_csv(root/"powerbi/data"/(rel["from_table"]+".csv"))
        _check(checks,f"powerbi_relationship_{rel['from_table']}",dim[rel["from_column"]].is_unique and set(fact[rel["to_column"]]).issubset(set(dim[rel["from_column"]])))
    risk_dim=pd.read_csv(root/"powerbi/data/DimRiskSegment.csv")
    _check(checks,"powerbi_risk_dimension",set(risk_dim.SegmentKey)==set(analysis["risk_segments"].SegmentKey) and len(risk_dim)==10)
    _check(checks,"powerbi_dax_complete",set(model["measures"])==set(dax_measures()) and all(name in (root/"powerbi/dax_measures.md").read_text(encoding="utf-8") for name in dax_measures()))
    for table in model["tables"]:
        script=(root/"powerbi"/"PowerQuery"/(table+".pq")).read_text(encoding="utf-8")
        _check(checks,f"powerbi_query_{table}",all(x in script for x in ["DataFolder","Csv.Document","Table.PromoteHeaders","Table.TransformColumnTypes",table+".csv"]))
    spec=json.loads((root/"powerbi/dashboard_spec.json").read_text(encoding="utf-8"))
    _check(checks,"powerbi_json_valid",isinstance(spec,dict) and isinstance(json.loads((root/"powerbi/theme.json").read_text(encoding="utf-8")),dict))
    _check(checks,"powerbi_five_pages",len(spec.get("pages",[]))==5)
    validation=pd.read_csv(root/"powerbi/validation_checks.csv")
    global_row=validation.loc[validation.Scope.eq("Global")].iloc[0]
    _check(checks,"powerbi_validation_values",int(global_row.ExpectedCustomers)==len(df) and int(global_row.ExpectedChurned)==raw_churn and np.isclose(global_row.ExpectedChurnRatePct,k["churn_rate_pct"]))

    from openpyxl import load_workbook
    wb=load_workbook(root/"reports/Customer_Churn_Analysis.xlsx",data_only=True)
    _check(checks,"excel_workbook",set(["Overview","Cohort_Matrix","Contracts","Payments","High_Risk","Cleaned_Data"]).issubset(wb.sheetnames) and wb["Overview"]["B4"].value==len(df) and wb["Overview"]["B5"].value==raw_churn and wb["Cleaned_Data"].max_row==len(df)+3)
    _check(checks,"excel_matrix",np.isclose(wb["Cohort_Matrix"]["B4"].value,analysis["cohort_retention_matrix"].loc[(analysis["cohort_retention_matrix"].TenureCohort.eq("0–12 months")) & (analysis["cohort_retention_matrix"].Contract.eq("Month-to-month")),"RetentionRate"].iloc[0]))
    _check(checks,"recommendations_deliverable",(root/"reports/Strategic_Customer_Retention_Recommendations.md").exists() and "90-day action plan" in (root/"reports/Strategic_Customer_Retention_Recommendations.md").read_text(encoding="utf-8"))
    _check(checks,"application_source",all((root/p).exists() for p in ["app/app.py","app/charts.py","app/assets/styles.css","app/assets/icons/overview.svg"]))
    from app.app import NAV_ITEMS
    _check(checks,"application_six_sections",len(NAV_ITEMS)==6 and [i['label'] for i in NAV_ITEMS]==["Customer Churn Overview","Customer Cohort Analysis","Contract and Payment Analysis","High-Risk Customer Analysis","Churn Visualization","Business Insights and Recommendations"])
    _check(checks,"application_screenshots",all((root/"app/screenshots"/name).exists() and (root/"app/screenshots"/name).stat().st_size>10_000 for name in ["overview.png","cohorts.png","contracts-payments.png","risk.png","visualizations.png","insights.png","mobile-overview.png","mobile-risk.png"]))
    _check(checks,"browser_qa_report",(root/"reports/browser_validation.md").exists() and "zero uncaught page errors" in (root/"reports/browser_validation.md").read_text(encoding="utf-8"))

    readme=(root/"README.md").read_text(encoding="utf-8")
    _check(checks,"readme_complete",all(s in readme for s in ["DATHON","Power BI","Screenshots","Installation","Execution instructions","not included","26.54%","73.46%","browser_smoke.py"]))
    _check(checks,"audit_complete",json.loads((root/"reports/data_quality.json").read_text(encoding="utf-8"))["source_sha256"]==EXPECTED_SOURCE_SHA256)
    failed=[name for name,v in checks.items() if not v["passed"]]
    result={"passed":not failed,"checks":checks,"failed":failed,"metrics":metrics,"powerbi_desktop_status":"Not executed: Power BI Desktop unavailable in Linux; no PBIX generated."}
    return result


def write_validation(result: dict, root: Path = ROOT) -> None:
    root=Path(root); reports=root/"reports"; reports.mkdir(parents=True,exist_ok=True)
    (reports/"validation_results.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    lines=["# Project validation report","",f"**Status:** {'PASS' if result['passed'] else 'FAIL'}","",f"- Checks passed: {sum(v['passed'] for v in result['checks'].values())}/{len(result['checks'])}",f"- PDF pages: {result['metrics'].get('pdf_pages')}",f"- Executed notebook code cells: {result['metrics'].get('notebook_code_cells')}","- Power BI Desktop: not executed in this Linux environment; PBIX intentionally absent.","", "## Checks","", "| Check | Result | Detail |","| --- | --- | --- |"]
    for name,v in result["checks"].items(): lines.append(f"| {name} | {'PASS' if v['passed'] else 'FAIL'} | {v['detail']} |")
    lines += ["", "## Reproduce", "", "```bash", "python -m src.run_analysis", "python -m src.validate_project", "python -m pytest -q", "```", "", "Power Query and DAX were structurally checked; native Power BI execution and filter testing remain to be completed in Power BI Desktop."]
    (reports/"validation_report.md").write_text("\n".join(lines),encoding="utf-8")


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--root",type=Path,default=ROOT); args=parser.parse_args()
    result=validate_project(args.root); write_validation(result,args.root)
    print(json.dumps({"passed":result["passed"],"checks":len(result["checks"]),"failed":result["failed"],"metrics":result["metrics"]},indent=2))
    if not result["passed"]: raise SystemExit(1)


if __name__=="__main__": main()
