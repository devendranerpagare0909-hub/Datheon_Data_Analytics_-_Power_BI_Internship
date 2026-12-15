"""Interactive Plotly figures for the six-section Dash application."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from src.churn_analysis import heatmap_summary, summarize
from src.cohort_analysis import cohort_matrix, cohort_summary, retention_pivot
from src.config import COHORTS, CONTRACT_ORDER, INTERNET_ORDER, PAYMENT_ORDER

NAVY = "#101827"
TEAL = "#0F766E"
RED = "#E55353"
BLUE = "#2563EB"
AMBER = "#F59E0B"
GRAY = "#64748B"
GRID = "#E8EDF4"
FONT = "Inter, Segoe UI, Arial, sans-serif"


def _layout(fig: go.Figure, height: int = 320, margin: dict | None = None) -> go.Figure:
    fig.update_layout(
        template="plotly_white", height=height, paper_bgcolor="white", plot_bgcolor="white",
        font={"family":FONT,"size":12,"color":NAVY},
        margin=margin or {"l":55,"r":24,"t":24,"b":55},
        hoverlabel={"bgcolor":NAVY,"font_size":12,"font_family":FONT,"font_color":"white"},
        legend={"orientation":"h","yanchor":"bottom","y":-0.18,"xanchor":"center","x":0.5},
        uirevision="dathon-task3",
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=GRID, tickfont={"size":11})
    fig.update_yaxes(gridcolor=GRID, zeroline=False, linecolor=GRID, tickfont={"size":11})
    return fig


def empty_figure(message: str = "No customers match the current filters") -> go.Figure:
    fig=go.Figure(); fig.add_annotation(text=message,x=.5,y=.5,xref="paper",yref="paper",showarrow=False,font={"size":14,"color":GRAY})
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return _layout(fig,320)


def donut(kpis: dict) -> go.Figure:
    if not kpis["total_customers"]: return empty_figure()
    fig=go.Figure(go.Pie(labels=["Retained","Churned"],values=[kpis["retained_customers"],kpis["churned_customers"]],hole=.72,sort=False,
        marker={"colors":[TEAL,RED],"line":{"color":"white","width":3}},textinfo="percent",texttemplate="%{percent:.2%}",textfont={"size":15,"color":"white"},
        hovertemplate="%{label}<br>%{value:,} customers<br>%{percent}<extra></extra>"))
    fig.add_annotation(text=f"<b>{kpis['total_customers']:,}</b><br><span style='font-size:12px;color:#64748B'>customers</span>",x=.5,y=.5,showarrow=False,font={"size":24,"color":NAVY})
    return _layout(fig,320,{"l":18,"r":18,"t":18,"b":45})


def rate_bar(table: pd.DataFrame, column: str, baseline: float | None = None, horizontal: bool = False, height: int = 320) -> go.Figure:
    if table.empty: return empty_figure()
    labels=table[column].astype(str).tolist(); values=table.ChurnRatePct.tolist(); custom=np.column_stack([table.Customers,table.Churned,table.Retained])
    if horizontal:
        fig=go.Figure(go.Bar(y=labels,x=values,orientation="h",marker_color=RED,text=[f"{v:.2f}%" for v in values],textposition="outside",customdata=custom,
            hovertemplate="%{y}<br>Churn: %{x:.2f}%<br>Customers: %{customdata[0]:,}<br>Churned: %{customdata[1]:,}<br>Retained: %{customdata[2]:,}<extra></extra>"))
        fig.update_xaxes(range=[0,100],ticksuffix="%",title="Churn rate (%)"); fig.update_yaxes(title=None,autorange="reversed")
        if baseline is not None: fig.add_vline(x=baseline,line_dash="dash",line_color=NAVY,line_width=1.5,layer="below")
        if column=="PaymentMethod":
            fig.update_yaxes(tickvals=labels,ticktext=[{"Bank transfer (automatic)":"Bank transfer<br>(automatic)","Credit card (automatic)":"Credit card<br>(automatic)"}.get(x,x) for x in labels])
        margin={"l":145,"r":45,"t":28,"b":50}
    else:
        fig=go.Figure(go.Bar(x=labels,y=values,marker_color=RED,text=[f"{v:.2f}%" for v in values],textposition="outside",customdata=custom,
            hovertemplate="%{x}<br>Churn: %{y:.2f}%<br>Customers: %{customdata[0]:,}<br>Churned: %{customdata[1]:,}<br>Retained: %{customdata[2]:,}<extra></extra>"))
        fig.update_yaxes(range=[0,100],ticksuffix="%",title="Churn rate (%)")
        if baseline is not None: fig.add_hline(y=baseline,line_dash="dash",line_color=NAVY,line_width=1.5,layer="below")
        margin={"l":55,"r":24,"t":28,"b":70}
    return _layout(fig,height,margin)


def cohort_heatmap(df: pd.DataFrame, column: str = "Contract", order: list[str] | None = None, overall_label: str = "All contracts", height: int = 370) -> go.Figure:
    if df.empty: return empty_figure()
    order=order or CONTRACT_ORDER
    matrix=cohort_matrix(df,column,order); cohort=cohort_summary(df)
    values,counts=retention_pivot(matrix,column,order,cohort,overall_label)
    z=[[None if pd.isna(v) else float(v) for v in row] for row in values.to_numpy()]
    text=[["No data" if pd.isna(v) else f"{v:.2f}%<br>n={int(n):,}" for v,n in zip(row,countrow)] for row,countrow in zip(values.to_numpy(),counts.to_numpy())]
    fig=go.Figure(go.Heatmap(z=z,x=values.columns.tolist(),y=values.index.tolist(),text=text,texttemplate="%{text}",textfont={"size":10},
        colorscale=[[0,"#FDE8E5"],[.5,"#FAD7A0"],[1,TEAL]],zmin=0,zmax=100,colorbar={"title":"Retention (%)","ticksuffix":"%","len":.8},
        hovertemplate="%{y}<br>%{x}<br>Retention: %{z:.2f}%<extra></extra>",xgap=3,ygap=3))
    fig.update_yaxes(autorange="reversed",title="Tenure cohort"); fig.update_xaxes(title=column,side="bottom")
    if column=="Contract": fig.update_xaxes(tickvals=values.columns.tolist(),ticktext=[{"Month-to-month":"Month-to-<br>month","All contracts":"All<br>contracts"}.get(x,x) for x in values.columns])
    return _layout(fig,height,{"l":105,"r":60,"t":24,"b":70})


def churn_heatmap(df: pd.DataFrame, height: int = 360) -> go.Figure:
    if df.empty: return empty_figure()
    matrix=heatmap_summary(df,"Contract","PaymentMethod")
    values=matrix.pivot(index="Contract",columns="PaymentMethod",values="ChurnRatePct").reindex(index=CONTRACT_ORDER,columns=PAYMENT_ORDER)
    counts=matrix.pivot(index="Contract",columns="PaymentMethod",values="Customers").reindex(index=CONTRACT_ORDER,columns=PAYMENT_ORDER)
    z=[[None if pd.isna(v) else float(v) for v in row] for row in values.to_numpy()]
    text=[["No data" if pd.isna(v) else f"{v:.2f}%<br>n={int(n):,}" for v,n in zip(row,countrow)] for row,countrow in zip(values.to_numpy(),counts.to_numpy())]
    fig=go.Figure(go.Heatmap(z=z,x=values.columns.tolist(),y=values.index.tolist(),text=text,texttemplate="%{text}",textfont={"size":10},
        colorscale=[[0,"#DDF3EE"],[.5,"#FAD7A0"],[1,RED]],zmin=0,zmax=100,colorbar={"title":"Churn (%)","ticksuffix":"%","len":.8},
        hovertemplate="%{y}<br>%{x}<br>Churn: %{z:.2f}%<extra></extra>",xgap=3,ygap=3))
    fig.update_yaxes(autorange="reversed",title="Contract",tickvals=CONTRACT_ORDER,ticktext=["Month-to-<br>month","One year","Two year"]); fig.update_xaxes(title="Payment method",tickvals=PAYMENT_ORDER,ticktext=["Electronic<br>check","Mailed<br>check","Bank transfer<br>(automatic)","Credit card<br>(automatic)"])
    return _layout(fig,height,{"l":105,"r":60,"t":24,"b":85})


def risk_bar(risk: pd.DataFrame, baseline: float, height: int = 430) -> go.Figure:
    risk=risk.loc[risk.Customers.gt(0)].sort_values("ChurnRatePct",ascending=True)
    if risk.empty: return empty_figure()
    colors=[RED if r>=40 else AMBER if r>=25 else BLUE for r in risk.ChurnRatePct]
    fig=go.Figure(go.Bar(y=risk.Segment,x=risk.ChurnRatePct,orientation="h",marker_color=colors,text=[f"{v:.2f}%" for v in risk.ChurnRatePct],textposition="outside",
        customdata=np.column_stack([risk.Customers,risk.Churned]),hovertemplate="%{y}<br>Observed churn: %{x:.2f}%<br>Customers: %{customdata[0]:,}<br>Churned: %{customdata[1]:,}<extra></extra>"))
    fig.update_xaxes(range=[0,100],ticksuffix="%",title="Observed churn probability (%)")
    fig.add_vline(x=baseline,line_dash="dash",line_color=NAVY,line_width=1.5,layer="below")
    short={"Fiber optic + short tenure":"Fiber optic +<br>short tenure","MTM + e-check + short tenure":"MTM + e-check +<br>short tenure","Fiber optic + no Tech Support":"Fiber optic +<br>no Tech Support","Short tenure (0–12)":"Short tenure<br>(0–12)"}
    fig.update_yaxes(tickvals=risk.Segment.tolist(),ticktext=[short.get(x,x) for x in risk.Segment])
    return _layout(fig,height,{"l":155,"r":45,"t":28,"b":50})


def monthly_box(df: pd.DataFrame, height: int = 320) -> go.Figure:
    if df.empty: return empty_figure()
    fig=go.Figure()
    for label,color,name in [("No",TEAL,"Retained"),("Yes",RED,"Churned")]:
        values=df.loc[df.Churn.eq(label),"MonthlyCharges"]
        if len(values): fig.add_trace(go.Box(y=values,name=name,marker_color=color,boxmean=True,boxpoints=False,hovertemplate=f"{name}<br>Monthly charges: %{{y:.2f}}<extra></extra>"))
    fig.update_yaxes(title="Monthly charges (dataset units)",range=[0,125]); fig.update_xaxes(title="Customer status"); fig.update_layout(showlegend=False)
    return _layout(fig,height,{"l":65,"r":24,"t":24,"b":55})


def cohort_churn_bar(df: pd.DataFrame, baseline: float, height: int = 320) -> go.Figure:
    if df.empty: return empty_figure()
    table=cohort_summary(df)
    return rate_bar(table,"TenureCohort",baseline=baseline,height=height)
