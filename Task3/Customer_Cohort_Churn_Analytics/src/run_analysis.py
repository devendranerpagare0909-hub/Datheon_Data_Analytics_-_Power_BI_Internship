"""End-to-end reproducible analysis pipeline for DATHON Task 3."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from .build_notebook import build_notebook
from .churn_analysis import baseline_kpis, build_insights, dimension_summaries, heatmap_summary, risk_flag_counts, risk_segments, risk_tier_summary, validate_analysis
from .cohort_analysis import cohort_matrix, cohort_summary, tenure_distribution
from .config import CLEANED_PATH, CONTRACT_ORDER, INTERNET_ORDER, RAW_PATH, REPORTS, ROOT, TABLES, VISUALS
from .data_cleaning import clean_dataset
from .documentation import write_dashboard_docs, write_insights, write_readme, write_recommendations
from .eda import categorical_summary, churn_numeric_summary, correlation_matrix, numeric_summary
from .powerbi import generate_powerbi
from .report import build_excel_workbook, build_report
from .visualizations import plot_all


def build_analysis(df: pd.DataFrame) -> dict:
    analysis={"kpis":baseline_kpis(df), "cohort_summary":cohort_summary(df), "numeric_summary":numeric_summary(df), "categorical_summary":categorical_summary(df), "correlation":correlation_matrix(df), "tenure_distribution":tenure_distribution(df), "risk_segments":risk_segments(df), "risk_flag_counts":risk_flag_counts(df), "risk_tier_summary":risk_tier_summary(df)}
    analysis.update(dimension_summaries(df))
    analysis["cohort_retention_matrix"]=cohort_matrix(df,"Contract",CONTRACT_ORDER)
    analysis["cohort_internet_retention_matrix"]=cohort_matrix(df,"InternetService",INTERNET_ORDER)
    analysis["contract_payment_heatmap"]=heatmap_summary(df,"Contract","PaymentMethod")
    analysis["churn_numeric_summary"]=churn_numeric_summary(df)
    analysis["insights"]=build_insights(df,analysis)
    analysis["checks"]=validate_analysis(df,analysis)
    return analysis


def _json(path: Path, value) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,default=lambda x: float(x) if hasattr(x,"item") else str(x)),encoding="utf-8")


def export_tables(analysis: dict, path: Path = TABLES) -> None:
    path.mkdir(parents=True,exist_ok=True)
    mapping={"cohort_summary":"cohort_summary.csv","cohort_retention_matrix":"cohort_retention_matrix.csv","cohort_internet_retention_matrix":"cohort_internet_retention_matrix.csv","contract":"contract_summary.csv","payment":"payment_summary.csv","internet":"internet_summary.csv","tech_support":"tech_support_summary.csv","monthly_charge_bands":"monthly_charge_bands.csv","risk_segments":"risk_segments.csv","risk_flag_counts":"risk_flag_counts.csv","risk_tier_summary":"risk_tier_summary.csv","contract_payment_heatmap":"contract_payment_heatmap.csv","categorical_summary":"categorical_summary.csv","numeric_summary":"numeric_summary.csv","tenure_distribution":"tenure_distribution.csv"}
    for key,name in mapping.items(): analysis[key].to_csv(path/name,index=False,float_format="%.6f")
    analysis["correlation"].to_csv(path/"correlation_matrix.csv",float_format="%.6f")
    analysis["churn_numeric_summary"].to_csv(path/"churn_numeric_summary.csv",float_format="%.6f")
    pd.DataFrame([analysis["kpis"]]).to_csv(path/"kpis.csv",index=False,float_format="%.6f")
    write_insights(analysis,path/"business_insights.csv")


def run_pipeline(raw_path: Path = RAW_PATH, root: Path = ROOT, execute_notebook: bool = True) -> dict:
    root=Path(root); raw_path=Path(raw_path)
    # The default raw path is the preserved project copy; never download or replace it.
    df,audit=clean_dataset(raw_path,root/"data"/"cleaned_dataset.csv")
    analysis=build_analysis(df)
    export_tables(analysis,root/"reports"/"tables")
    _json(root/"reports"/"data_quality.json",audit)
    unique_rows=[]
    for column in audit["columns"]:
        unique_rows.append({"Column":column,"RawDtype":audit["raw_dtypes"][column],"UniqueCount":audit["unique_counts"][column],"BlankCount":audit["blank_or_whitespace_counts"][column],"CategoriesOrRange":", ".join(audit["categorical_values"][column]) if column in audit["categorical_values"] else (f"{audit['raw_numeric_summary'][column]['min']} to {audit['raw_numeric_summary'][column]['max']}" if column in audit["raw_numeric_summary"] else "Unique identifier")})
    pd.DataFrame(unique_rows).to_csv(root/"reports"/"tables"/"unique_values.csv",index=False)
    _json(root/"reports"/"analysis_summary.json",{"kpis":analysis["kpis"],"insights":analysis["insights"],"checks":analysis["checks"],"cohort_methodology":"Current tenure bands; retained / customers within each band; snapshot only; no historical monthly records or acquisition dates."})
    plot_all(df,analysis,root/"visualizations")
    generate_powerbi(df,analysis,root/"powerbi")
    write_dashboard_docs(analysis,root/"powerbi"/"documentation.md")
    write_readme(analysis,audit,root)
    write_recommendations(analysis,root/"reports"/"Strategic_Customer_Retention_Recommendations.md")
    build_report(analysis,audit,root/"reports"/"Customer_Churn_Analysis_Report.pdf",root/"visualizations")
    build_excel_workbook(df,analysis,audit,root/"reports"/"Customer_Churn_Analysis.xlsx")
    build_notebook(root/"notebooks"/"customer_churn_analysis.ipynb",execute=execute_notebook)
    return {"data":df,"audit":audit,"analysis":analysis}


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=RAW_PATH)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--skip-notebook-execution",action="store_true",help="Build notebook but do not execute (not recommended for final validation).")
    args=parser.parse_args()
    result=run_pipeline(args.input,args.root,execute_notebook=not args.skip_notebook_execution)
    print(json.dumps(result["analysis"]["kpis"],indent=2))
    print("Pipeline completed; run python -m src.validate_project and python -m pytest -q.")


if __name__ == "__main__":
    main()
