"""Application and deliverable tests for the six-section Dash app."""
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook

from app.app import ANALYSIS, DATA, GLOBAL_KPIS, NAV_ITEMS, app, filter_data, render_page, reset_filters, safe_kpis, update_page
from app.charts import cohort_heatmap, churn_heatmap, donut, monthly_box, risk_bar
from src.config import ROOT


def test_six_sections():
    assert len(NAV_ITEMS)==6
    assert [i["path"] for i in NAV_ITEMS]==["/","/cohorts","/contracts-payments","/risk","/visualizations","/insights"]


def test_routes_and_assets():
    with app.server.test_client() as client:
        for path in ["/","/cohorts","/contracts-payments","/risk","/visualizations","/insights","/_dash-layout","/_dash-dependencies","/assets/styles.css","/assets/icons/overview.svg"]:
            response=client.get(path)
            assert response.status_code==200, path


def test_download_routes():
    with app.server.test_client() as client:
        for path in ["/download/report","/download/workbook","/download/cohort-matrix","/download/recommendations"]:
            response=client.get(path)
            assert response.status_code==200, path
            assert len(response.data)>1000
            assert "attachment" in response.headers.get("Content-Disposition","")


def test_all_page_renderers():
    for item in NAV_ITEMS:
        rendered=render_page(item["path"],DATA)
        assert rendered.children[0].children[0].children[1].children==item["label"]


def test_callback_filters_and_reset():
    nav,breadcrumb,page,summary,style=update_page("/","Month-to-month","Electronic check","0–12 months",None)
    assert summary=="954 of 7,043 customers"
    assert page.children[1].children[0].children[0].children[1].children=="954"
    assert reset_filters(1)==(None,None,None,None)
    assert update_page("/",None,None,None,None)[3]=="7,043 customers • all filters"
    assert update_page("/insights",None,None,None,None)[4]=={"display":"none"}


def test_filters_use_actual_records():
    assert len(filter_data(DATA,contract="Month-to-month"))==3875
    assert filter_data(DATA,contract="Month-to-month").ChurnFlag.sum()==1655
    assert len(filter_data(DATA,payment="Electronic check"))==2365
    assert filter_data(DATA,payment="Electronic check").ChurnFlag.sum()==1071
    combo=filter_data(DATA,contract="Month-to-month",payment="Electronic check",cohort="0–12 months")
    assert len(combo)==954 and combo.ChurnFlag.sum()==602
    assert filter_data(DATA,contract="Not a real contract").empty


def test_empty_filter_state():
    empty=filter_data(DATA,contract="Not a real contract")
    assert safe_kpis(empty)["total_customers"]==0
    assert safe_kpis(empty)["churn_rate_pct"] is None
    for item in NAV_ITEMS[:-1]:
        rendered=render_page(item["path"],empty)
        assert rendered is not None
        assert "No customers match these filters" in str(rendered)
    assert render_page("/insights",empty) is not None


def test_plotly_figures():
    assert len(donut(GLOBAL_KPIS).data)==1
    assert cohort_heatmap(DATA).data[0].zmin==0
    assert cohort_heatmap(DATA).data[0].zmax==100
    assert churn_heatmap(DATA).data[0].zmin==0
    assert churn_heatmap(DATA).data[0].zmax==100
    assert len(monthly_box(DATA).data)==2
    assert len(risk_bar(ANALYSIS["risk_segments"],GLOBAL_KPIS["churn_rate_pct"]).data)==1


def test_excel_deliverable():
    wb=load_workbook(ROOT/"reports/Customer_Churn_Analysis.xlsx",data_only=True)
    assert wb["Overview"]["B4"].value==7043
    assert wb["Overview"]["B5"].value==1869
    assert np.isclose(wb["Overview"]["B7"].value,1869/7043)
    assert wb["Cleaned_Data"].max_row==7046
    assert "Cohort_Matrix" in wb.sheetnames


def test_required_application_files():
    for path in ["app/app.py","app/charts.py","app/assets/styles.css","app/screenshots/overview.png","app/screenshots/cohorts.png","app/screenshots/contracts-payments.png","app/screenshots/risk.png","app/screenshots/visualizations.png","app/screenshots/insights.png","app/screenshots/mobile-overview.png","app/screenshots/mobile-risk.png","reports/Strategic_Customer_Retention_Recommendations.md","reports/browser_validation.md","tests/browser_smoke.py"]:
        assert (ROOT/path).exists() and (ROOT/path).stat().st_size>0
