"""DATHON Task 3 Dash application: six analytical sections, no unrelated modules."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from dash import Dash, Input, Output, dcc, html
from flask import send_file

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.churn_analysis import baseline_kpis, dimension_summaries, risk_segments, summarize
from src.cohort_analysis import cohort_summary
from src.config import COHORTS, CONTRACT_ORDER, INTERNET_ORDER, PAYMENT_ORDER, RAW_PATH
from src.data_cleaning import clean_dataset
from src.run_analysis import build_analysis
from .charts import cohort_churn_bar, cohort_heatmap, churn_heatmap, donut, monthly_box, rate_bar, risk_bar

DATA, AUDIT = clean_dataset(RAW_PATH, output_path=None)
ANALYSIS = build_analysis(DATA)
GLOBAL_KPIS = ANALYSIS["kpis"]
GLOBAL_BASELINE = GLOBAL_KPIS["churn_rate_pct"]

app = Dash(
    __name__, assets_folder=str(Path(__file__).parent / "assets"), suppress_callback_exceptions=True,
    title="DATHON | Customer Cohort & Churn Analytics", update_title=None,
    meta_tags=[{"name":"viewport","content":"width=device-width, initial-scale=1"}],
)
server = app.server

NAV_ITEMS = [
    {"path":"/","label":"Customer Churn Overview","icon":"overview","number":"01","subtitle":"Baseline churn, retention and dataset quality from the uploaded Telco CSV."},
    {"path":"/cohorts","label":"Customer Cohort Analysis","icon":"cohort","number":"02","subtitle":"Tenure-vintage cohorts and a retention matrix based on current tenure."},
    {"path":"/contracts-payments","label":"Contract and Payment Analysis","icon":"contract","number":"03","subtitle":"Compare churn and retention across contract types and payment methods."},
    {"path":"/risk","label":"High-Risk Customer Analysis","icon":"risk","number":"04","subtitle":"Observed churn probability for individual flags and overlapping intersections."},
    {"path":"/visualizations","label":"Churn Visualization","icon":"chart","number":"05","subtitle":"Interactive cohort, churn, charge and risk visualizations from actual records."},
    {"path":"/insights","label":"Business Insights and Recommendations","icon":"insights","number":"06","subtitle":"Evidence-linked retention actions and a controlled 90-day pilot plan."},
]
PATHS = {i["path"]:i for i in NAV_ITEMS}
GRAPH_CONFIG = {"displayModeBar":"hover","displaylogo":False,"responsive":True,"toImageButtonOptions":{"format":"png","filename":"dathon_task3","scale":2}}


def icon(name: str, class_name: str = "icon"):
    return html.Img(src=app.get_asset_url(f"icons/{name}.svg"), alt="", className=class_name)


def nav_links(active: str):
    return [dcc.Link([icon(item["icon"]),html.Span(item["label"]),html.Span(item["number"],className="nav-number")],href=item["path"],className="nav-link active" if active==item["path"] else "nav-link") for item in NAV_ITEMS]


def filter_data(df: pd.DataFrame, contract=None, payment=None, cohort=None, internet=None) -> pd.DataFrame:
    mask=pd.Series(True,index=df.index)
    if contract: mask &= df.Contract.eq(contract)
    if payment: mask &= df.PaymentMethod.eq(payment)
    if cohort: mask &= df.TenureCohort.eq(cohort)
    if internet: mask &= df.InternetService.eq(internet)
    return df.loc[mask].copy()


def safe_kpis(df: pd.DataFrame) -> dict:
    if df.empty:
        return {"total_customers":0,"churned_customers":0,"retained_customers":0,"churn_rate":None,"retention_rate":None,"churn_rate_pct":None,"retention_rate_pct":None}
    return baseline_kpis(df)


def pct(value) -> str:
    return "—" if value is None or pd.isna(value) else f"{value:.2f}%"


def rate_pill(value, kind="churn"):
    if value is None or pd.isna(value): return html.Span("—",className="rate-pill neutral")
    if kind=="retention": tone="good" if value>=80 else "warn" if value>=60 else "bad"
    else: tone="bad" if value>=40 else "warn" if value>=25 else "good"
    return html.Span(f"{value:.2f}%",className=f"rate-pill {tone}")


def kpi_card(label: str, value: str, footnote: str, tone: str = "blue", symbol: str = "#"):
    return html.Div([html.Div([html.Span(symbol,className=f"kpi-symbol {tone}"),html.Span(label,className="kpi-label")],className="kpi-top"),html.Div(value,className="kpi-value"),html.Div(footnote,className="kpi-foot")],className="kpi-card")


def kpi_grid(df: pd.DataFrame):
    k=safe_kpis(df)
    return html.Div([
        kpi_card("Total customers",f"{k['total_customers']:,}","Valid records in selection","blue","#"),
        kpi_card("Churned customers",f"{k['churned_customers']:,}","Churn = Yes","red","↗"),
        kpi_card("Retained customers",f"{k['retained_customers']:,}","Churn = No","teal","✓"),
        kpi_card("Churn rate",pct(k["churn_rate_pct"]),"Churned / total customers","red","%"),
        kpi_card("Retention rate",pct(k["retention_rate_pct"]),"Retained / total customers","teal","↺"),
    ],className="kpi-grid")


def card(title: str, subtitle: str, body, action=None, class_name: str = ""):
    return html.Section([html.Div([html.Div([html.H3(title),html.P(subtitle)],className="card-heading"),action],className="card-header"),html.Div(body,className="card-body")],className=f"card {class_name}")


def graph(figure, graph_id: str | None = None):
    return dcc.Graph(id=graph_id,figure=figure,config=GRAPH_CONFIG,className="chart")


def table(headers: list[str], rows: list[list], numeric_cols: list[int] | None = None):
    numeric_cols=numeric_cols or []
    return html.Div(html.Table([
        html.Thead(html.Tr([html.Th(h,className="num" if i in numeric_cols else "") for i,h in enumerate(headers)])),
        html.Tbody([html.Tr([html.Td(v,className="num" if i in numeric_cols else "") for i,v in enumerate(row)]) for row in rows]),
    ],className="data-table"),className="table-wrap")


def complete_summary(df: pd.DataFrame, column: str, order: list[str]) -> pd.DataFrame:
    if df.empty: return pd.DataFrame(columns=[column,"Customers","Churned","Retained","ChurnRatePct","RetentionRatePct"])
    result=summarize(df,[column],order).set_index(column)
    rows=[]
    for label in order:
        if label in result.index:
            r=result.loc[label]; rows.append({column:label,"Customers":int(r.Customers),"Churned":int(r.Churned),"Retained":int(r.Retained),"ChurnRatePct":float(r.ChurnRatePct),"RetentionRatePct":float(r.RetentionRatePct)})
        else: rows.append({column:label,"Customers":0,"Churned":0,"Retained":0,"ChurnRatePct":np.nan,"RetentionRatePct":np.nan})
    return pd.DataFrame(rows)


def summary_rows(table: pd.DataFrame, column: str):
    return [[r[column],f"{int(r.Customers):,}",f"{int(r.Churned):,}",f"{int(r.Retained):,}",rate_pill(r.ChurnRatePct),rate_pill(r.RetentionRatePct,"retention")] for _,r in table.iterrows()]


def cohort_rows(df: pd.DataFrame):
    return summary_rows(complete_summary(df,"TenureCohort",COHORTS),"TenureCohort")


def note(title: str, text: str, tone: str = "info"):
    return html.Div([html.Span("i",className="note-icon"),html.Div([html.Strong(title),html.P(text)])],className=f"note {tone}")


def empty_state():
    return html.Div([html.Div("∅",className="empty-symbol"),html.H3("No customers match these filters"),html.P("Clear one or more filters to continue exploring the dataset.")],className="empty-state")


def insight_list(items: list[dict], limit: int = 3):
    return html.Div([html.Div([html.Span(i["priority"],className=f"priority {i['priority'].lower()}"),html.Div([html.H4(i["title"]),html.P(i["evidence"])])],className="signal") for i in items[:limit]],className="signal-list")


def overview_page(df: pd.DataFrame):
    k=safe_kpis(df)
    if df.empty: return html.Div([kpi_grid(df),empty_state()])
    dims=dimension_summaries(df)
    dynamic=[]
    if not dims["contract"].empty:
        row=dims["contract"].sort_values("ChurnRatePct",ascending=False).iloc[0]
        dynamic.append({"priority":"P1","title":f"{row.Contract} has the highest contract churn","evidence":f"{row.ChurnRatePct:.2f}% ({int(row.Churned):,}/{int(row.Customers):,}) in the current selection."})
    if not dims["payment"].empty:
        row=dims["payment"].sort_values("ChurnRatePct",ascending=False).iloc[0]
        dynamic.append({"priority":"P1","title":f"{row.PaymentMethod} is the highest-churn payment method","evidence":f"{row.ChurnRatePct:.2f}% ({int(row.Churned):,}/{int(row.Customers):,}) in the current selection."})
    dynamic.append({"priority":"DATA","title":"Source quality verified","evidence":f"{AUDIT['shape'][0]:,} rows, {AUDIT['shape'][1]} columns, {AUDIT['duplicate_rows']} duplicate rows; {AUDIT['blank_total_charges']} zero-tenure TotalCharges blanks imputed to 0 and flagged."})
    return html.Div([
        kpi_grid(df),
        html.Div([
            card("Customer status distribution","Retained and churned customers in the current selection",graph(donut(k),"overview-donut")),
            card("Contract churn comparison",f"Fixed 0–100% scale; dashed line = global baseline {GLOBAL_BASELINE:.2f}%",graph(rate_bar(dims["contract"],"Contract",GLOBAL_BASELINE),"overview-contract")),
        ],className="grid two"),
        html.Div([
            card("Tenure cohort snapshot","Counts and rates use the current selection",table(["Cohort","Customers","Churned","Retained","Churn","Retention"],cohort_rows(df),[1,2,3,4,5])),
            card("Key signals","Computed from the current selection; source quality is full-dataset",insight_list(dynamic,3)),
        ],className="grid two"),
        note("Snapshot methodology","Current tenure is grouped into six vintage bands. No acquisition dates or historical monthly retention records are inferred.","info"),
    ])


def cohort_page(df: pd.DataFrame):
    if df.empty: return empty_state()
    cohort=cohort_summary(df).set_index("TenureCohort")
    early=cohort.loc[COHORTS[0]] if COHORTS[0] in cohort.index else None
    late=cohort.loc[COHORTS[-1]] if COHORTS[-1] in cohort.index else None
    return html.Div([
        html.Div([
            kpi_card("Cohorts","6","Fixed tenure bands","blue","▦"),
            kpi_card("0–12 month churn",pct(early.ChurnRatePct if early is not None else None),"Early-tenure risk","red","↗"),
            kpi_card("61–72 month retention",pct(late.RetentionRatePct if late is not None else None),"Longest observed vintage","teal","✓"),
        ],className="kpi-grid three"),
        card("Cohort retention matrix","Retention = Churn = No / customers in each cohort × contract cell",graph(cohort_heatmap(df),"cohort-matrix"),html.A([icon("download"),"Download PNG"],href="/download/cohort-matrix",className="button ghost",target="_blank")),
        card("Cohort counts and rates","Each row uses its own customer denominator",table(["Cohort","Customers","Churned","Retained","Churn","Retention"],cohort_rows(df),[1,2,3,4,5])),
        note("Why this is a valid cohort analysis","Tenure is current/observed tenure. The matrix compares customer status across tenure bands; it is not a survival curve or a historical month-by-month retention record."),
    ])


def contract_payment_page(df: pd.DataFrame):
    if df.empty: return empty_state()
    dims=dimension_summaries(df); contract=complete_summary(df,"Contract",CONTRACT_ORDER); payment=complete_summary(df,"PaymentMethod",PAYMENT_ORDER)
    return html.Div([
        html.Div([
            card("Contract-wise churn",f"Month-to-month, one-year and two-year; dashed line = global {GLOBAL_BASELINE:.2f}%",[graph(rate_bar(dims["contract"],"Contract",GLOBAL_BASELINE),"contract-chart"),table(["Contract","Customers","Churned","Retained","Churn","Retention"],summary_rows(contract,"Contract"),[1,2,3,4,5])]),
            card("Payment-method churn",f"Electronic, mailed, bank and credit card; dashed line = global {GLOBAL_BASELINE:.2f}%",[graph(rate_bar(dims["payment"],"PaymentMethod",GLOBAL_BASELINE,horizontal=True),"payment-chart"),table(["Payment method","Customers","Churned","Retained","Churn","Retention"],summary_rows(payment,"PaymentMethod"),[1,2,3,4,5])]),
        ],className="grid two"),
        note("Association, not causation","Contract and payment differences are observed associations. They may reflect tenure, service mix or customer characteristics; test interventions with controls before rollout."),
    ])


def risk_data(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty: return pd.DataFrame()
    risk=risk_segments(df)
    risk["LiftVsBaselinePp"]=(risk.ChurnRate-GLOBAL_KPIS["churn_rate"])*100
    return risk


def risk_page(df: pd.DataFrame):
    if df.empty: return empty_state()
    risk=risk_data(df); indexed=risk.set_index("SegmentKey")
    four=indexed.loc["FOUR_PLUS"]; fiber_support=indexed.loc["FIBER_NO_SUPPORT"]
    priority_keys=["FIBER_SHORT","MTM_ECHECK_SHORT","FIBER_NO_SUPPORT"]
    priority_cards=[]
    for key in priority_keys:
        r=indexed.loc[key]
        priority_cards.append(html.Div([html.Div([html.Span("P1",className="priority p1"),html.H4(r.Segment)]),html.Div(pct(r.ChurnRatePct),className="priority-rate"),html.P(f"{int(r.Churned):,} churned / {int(r.Customers):,} customers" if int(r.Customers) else "No customers in selection")],className="priority-card"))
    return html.Div([
        html.Div([
            kpi_card("4+ risk flags",f"{int(four.Customers):,}","Unique customers in this group","red","⚑"),
            kpi_card("4+ flags churn",pct(four.ChurnRatePct),"Observed segment probability","red","%"),
            kpi_card("Fiber + no Tech Support",pct(fiber_support.ChurnRatePct),f"{int(fiber_support.Churned):,}/{int(fiber_support.Customers):,} churned" if int(fiber_support.Customers) else "No customers in selection","amber","↗"),
        ],className="kpi-grid three"),
        html.Div([
            card("High-risk segment comparison",f"Observed churn probability; dashed line = global baseline {GLOBAL_BASELINE:.2f}%",graph(risk_bar(risk,GLOBAL_BASELINE),"risk-chart"),class_name="wide"),
            card("Priority retention groups","Highest-impact intersections for controlled outreach",html.Div(priority_cards,className="priority-list")),
        ],className="grid risk-grid"),
        card("Segment calculations","Lift is percentage points versus the full-dataset baseline",table(["Segment","Customers","Churned","Churn","Lift vs baseline","Type"],[[r.Segment,f"{int(r.Customers):,}",f"{int(r.Churned):,}",rate_pill(r.ChurnRatePct),"—" if pd.isna(r.LiftVsBaselinePp) else f"{r.LiftVsBaselinePp:+.2f} pp",r.SegmentType] for _,r in risk.iterrows()],[1,2,3,4])),
        note("Definitions",f"High monthly charges = MonthlyCharges >= full-dataset Q3 ({GLOBAL_KPIS['monthly_charges_q3']:.2f}; ties included). Explicit TechSupport = No excludes No internet service. Risk flags are descriptive, not a trained predictive model."),
    ])


def visualization_page(df: pd.DataFrame):
    if df.empty: return empty_state()
    risk=risk_data(df)
    return html.Div([
        html.Div([
            card("Cohort retention heatmap","Tenure × contract; fixed 0–100% retention scale",graph(cohort_heatmap(df,height=340),"viz-cohort")),
            card("Contract × payment churn heatmap","Cell denominator = customers in that combination",graph(churn_heatmap(df,height=340),"viz-cross")),
            card("Monthly charges by churn status","Box plots show distribution; currency is unspecified",graph(monthly_box(df),"viz-monthly")),
            card("High-risk segment visualization",f"Observed churn probability; dashed line = global baseline {GLOBAL_BASELINE:.2f}%",graph(risk_bar(risk,GLOBAL_BASELINE,height=340),"viz-risk")),
        ],className="grid two"),
        card("Tenure cohort churn",f"Snapshot comparison, not a historical trend; dashed line = global {GLOBAL_BASELINE:.2f}%",graph(cohort_churn_bar(df,GLOBAL_BASELINE),"viz-tenure")),
    ])


def insights_page():
    cards=[]
    for item in ANALYSIS["insights"]:
        if item["id"]=="baseline": continue
        cards.append(html.Div([
            html.Div([html.Span(item["priority"],className=f"priority {item['priority'].lower()}"),html.H3(item["title"])],className="insight-title"),
            html.Div([html.Span("EVIDENCE",className="eyebrow"),html.P(item["evidence"])],className="insight-block"),
            html.Div([html.Span("ACTION",className="eyebrow"),html.P(item["recommendation"])],className="insight-block"),
            html.Div([html.Span("MONITOR",className="eyebrow"),html.P(item["metric"])],className="insight-block monitor"),
        ],className="insight-card"))
    return html.Div([
        note("Full-dataset recommendations",f"These findings and actions use all {GLOBAL_KPIS['total_customers']:,} customers. Filters are intentionally hidden on this narrative page; analytical pages remain filter-responsive."),
        html.Div(cards,className="grid two insight-grid"),
        card("90-day action plan","Test interventions with controls before scaling",html.Ol([
            html.Li("Days 1–14: validate eligibility, deduplicate customers, define holdouts and outreach caps."),
            html.Li("Days 15–45: pilot onboarding, contract migration, payment experience and fiber/support actions."),
            html.Li("Days 46–90: compare churn, engagement, opt-outs and incentive margin versus control."),
        ],className="action-plan")),
        html.Div([
            html.A([icon("download"),"Download recommendations"],href="/download/recommendations",className="button primary",target="_blank"),
            html.A([icon("download"),"Download PDF report"],href="/download/report",className="button ghost",target="_blank"),
        ],className="download-row"),
    ])


def render_page(path: str, df: pd.DataFrame):
    meta=PATHS.get(path,PATHS["/"])
    if path=="/cohorts": body=cohort_page(df)
    elif path=="/contracts-payments": body=contract_payment_page(df)
    elif path=="/risk": body=risk_page(df)
    elif path=="/visualizations": body=visualization_page(df)
    elif path=="/insights": body=insights_page()
    else: body=overview_page(df)
    return html.Div([
        html.Div([html.Div([html.Span(f"SECTION {meta['number']} / 06",className="eyebrow"),html.H1(meta["label"]),html.P(meta["subtitle"])],className="page-title"),html.Span("TASK 3",className="task-badge")],className="page-heading"),
        body,
    ])


def dropdown(dropdown_id: str, label: str, options: list[str], placeholder: str):
    return html.Div([html.Label(label,htmlFor=dropdown_id),dcc.Dropdown(id=dropdown_id,options=[{"label":x,"value":x} for x in options],value=None,placeholder=placeholder,clearable=True,className="filter-dropdown")],className="filter-field")


sidebar=html.Aside([
    html.Div([html.Div("D",className="logo-mark"),html.Div([html.Strong("DATHON"),html.Span("Retention intelligence")])],className="brand"),
    html.Div("ANALYTICS WORKSPACE",className="nav-label"),
    html.Nav(id="nav-links",children=nav_links("/"),className="nav-links"),
    html.Div([html.Div([html.Span(className="status-dot"),html.Strong("IBM Telco dataset")],className="dataset-title"),html.P(f"{len(DATA):,} customers • {AUDIT['shape'][1]} columns"),html.Span("Source verified • no synthetic data",className="dataset-note")],className="dataset-card"),
    html.Div("DATHON INTERNSHIP • TASK 3",className="sidebar-footer"),
],className="sidebar")

app.layout=html.Div([
    dcc.Location(id="url",refresh=False),sidebar,
    html.Main([
        html.Header([
            html.Div([html.Span("Analytics",className="crumb-root"),html.Span("/",className="crumb-separator"),html.Span("Customer Churn Overview",id="breadcrumb-current")],className="breadcrumbs"),
            html.Div([
                html.Span([html.Span(className="status-dot"),"Dataset verified"],className="verified-badge"),
                html.A([icon("download"),"PDF report"],href="/download/report",className="button ghost",target="_blank"),
                html.A([icon("download"),"Excel"],href="/download/workbook",className="button primary",target="_blank"),
            ],className="top-actions"),
        ],className="topbar"),
        html.Div([
            html.Div([icon("filter"),html.Strong("Filter customers"),html.Span(id="selection-summary",className="selection-summary")],className="filter-title"),
            html.Div([
                dropdown("filter-contract","Contract",CONTRACT_ORDER,"All contracts"),
                dropdown("filter-payment","Payment method",PAYMENT_ORDER,"All payment methods"),
                dropdown("filter-cohort","Tenure cohort",COHORTS,"All tenure cohorts"),
                dropdown("filter-internet","Internet service",INTERNET_ORDER,"All internet services"),
                html.Button([icon("reset"),"Reset"],id="reset-filters",n_clicks=0,className="reset-button"),
            ],className="filter-grid"),
        ],id="filter-card",className="filter-card"),
        html.Div(id="page-content",children=render_page("/",DATA)),
        html.Footer([html.Span("DATHON Internship • Task 3"),html.Span("Snapshot analytics • No historical retention inferred")],className="footer"),
    ],className="main"),
],className="app-shell")


@app.callback(
    Output("nav-links","children"),Output("breadcrumb-current","children"),Output("page-content","children"),Output("selection-summary","children"),Output("filter-card","style"),
    Input("url","pathname"),Input("filter-contract","value"),Input("filter-payment","value"),Input("filter-cohort","value"),Input("filter-internet","value"),
)
def update_page(pathname,contract,payment,cohort,internet):
    path=pathname if pathname in PATHS else "/"
    filtered=filter_data(DATA,contract,payment,cohort,internet)
    active=any([contract,payment,cohort,internet])
    summary=f"{len(filtered):,} of {len(DATA):,} customers" if active else f"{len(DATA):,} customers • all filters"
    return nav_links(path),PATHS[path]["label"],render_page(path,filtered),summary,{"display":"none"} if path=="/insights" else {}


@app.callback(Output("filter-contract","value"),Output("filter-payment","value"),Output("filter-cohort","value"),Output("filter-internet","value"),Input("reset-filters","n_clicks"),prevent_initial_call=True)
def reset_filters(_):
    return None,None,None,None


@server.get("/download/report")
def download_report():
    return send_file(ROOT/"reports"/"Customer_Churn_Analysis_Report.pdf",as_attachment=True,download_name="Customer_Churn_Analysis_Report.pdf")


@server.get("/download/workbook")
def download_workbook():
    return send_file(ROOT/"reports"/"Customer_Churn_Analysis.xlsx",as_attachment=True,download_name="Customer_Churn_Analysis.xlsx")


@server.get("/download/cohort-matrix")
def download_matrix():
    return send_file(ROOT/"visualizations"/"cohort_retention_matrix.png",as_attachment=True,download_name="cohort_retention_matrix.png")


@server.get("/download/recommendations")
def download_recommendations():
    return send_file(ROOT/"reports"/"Strategic_Customer_Retention_Recommendations.md",as_attachment=True,download_name="Strategic_Customer_Retention_Recommendations.md")


if __name__ == "__main__":
    app.run(host="0.0.0.0",port=int(os.getenv("PORT","8050")),debug=False)
