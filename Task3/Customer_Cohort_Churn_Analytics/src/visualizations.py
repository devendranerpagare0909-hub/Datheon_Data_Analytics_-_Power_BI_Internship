"""Publication-ready Matplotlib/Seaborn charts and offline Plotly interactions."""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import PercentFormatter
import plotly.graph_objects as go

from .churn_analysis import baseline_kpis, dimension_summaries, risk_flag_counts, risk_segments
from .cohort_analysis import cohort_matrix, cohort_summary, retention_pivot
from .config import CHART_FILES, CLEANED_PATH, COHORTS, COLORS, CONTRACT_ORDER, INTERNET_ORDER, PAYMENT_ORDER, TECH_ORDER, VISUALS
from .eda import correlation_matrix

sns.set_theme(style="whitegrid", context="notebook", rc={
    "font.family": "DejaVu Sans", "axes.titlesize": 16, "axes.titleweight": "bold",
    "axes.labelsize": 11, "xtick.labelsize": 10, "ytick.labelsize": 10,
    "figure.facecolor": "white", "axes.facecolor": "white", "grid.color": "#E2E8F0",
    "axes.edgecolor": "#CBD5E1", "text.color": COLORS["navy"], "axes.labelcolor": COLORS["navy"],
})
RETENTION_CMAP = LinearSegmentedColormap.from_list("retention", ["#FDE8E5", "#FAD7A0", "#DDF3EE", "#0F766E"])
CHURN_CMAP = LinearSegmentedColormap.from_list("churn", ["#DDF3EE", "#FAD7A0", "#FDE8E5", "#DC4C3F"])


def _save(fig, path: Path, name: str) -> None:
    path.mkdir(parents=True, exist_ok=True)
    fig.savefig(path / name, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _title(fig, title: str, subtitle: str) -> None:
    fig.suptitle(title, x=.08, y=.98, ha="left", fontsize=20, fontweight="bold", color=COLORS["navy"])
    fig.text(.08, .925, subtitle, ha="left", va="top", fontsize=10.5, color=COLORS["gray"])


def _short(label: str) -> str:
    return str(label).replace("Bank transfer (automatic)", "Bank transfer\n(automatic)").replace("Credit card (automatic)", "Credit card\n(automatic)").replace("No internet service", "No internet\nservice").replace("No phone service", "No phone\nservice")


def _bar_rates(ax, table: pd.DataFrame, column: str, title: str, color: str = COLORS["red"], baseline: float | None = None) -> None:
    labels = [_short(x) for x in table[column]]
    values = table.ChurnRatePct.to_numpy()
    bars = ax.bar(np.arange(len(table)), values, color=color, width=.58, zorder=3)
    ax.set_xticks(np.arange(len(table)), labels)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Churn rate (%)")
    ax.set_title(title, loc="left", fontweight="bold", pad=10)
    ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    for bar, value, n, churned in zip(bars, values, table.Customers, table.Churned):
        x = bar.get_x()+bar.get_width()/2
        ax.text(x, value+2.5, f"{value:.2f}%", ha="center", va="bottom", fontsize=10, fontweight="bold")
        if value >= 8:
            count_y = min(value/2, baseline-8) if baseline is not None and baseline > 8 else value/2
            ax.text(x, count_y, f"{int(churned):,}/{int(n):,}", ha="center", va="center", fontsize=8, color="white", fontweight="bold")
        else:
            ax.text(x, value+8.5, f"{int(churned):,}/{int(n):,}", ha="center", va="bottom", fontsize=8, color=COLORS["gray"])
    if baseline is not None:
        ax.axhline(baseline, color=COLORS["navy"], linestyle="--", linewidth=1.3, label=f"Overall {baseline:.2f}%")
        ax.legend(loc="upper right", frameon=False, fontsize=8)


def _stacked_counts(ax, table: pd.DataFrame, column: str, title: str) -> None:
    labels = [_short(x) for x in table[column]]
    x = np.arange(len(table))
    ax.bar(x, table.Retained, color=COLORS["teal"], label="Retained (No)", width=.58)
    ax.bar(x, table.Churned, bottom=table.Retained, color=COLORS["red"], label="Churned (Yes)", width=.58)
    ax.set_xticks(x, labels)
    ax.set_ylabel("Customers")
    ax.set_title(title, loc="left", fontweight="bold", pad=10)
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, loc="upper right", fontsize=8)
    for i, n in enumerate(table.Customers):
        ax.text(i, n + max(table.Customers)*.025, f"{int(n):,}", ha="center", fontsize=9, fontweight="bold")


def churn_distribution(df: pd.DataFrame, k: dict, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 6))
    fig.subplots_adjust(top=.78, bottom=.12, left=.08, right=.92)
    _title(fig, "Overall churn distribution", "Observed customer status in the supplied snapshot; not a monthly or annual churn rate.")
    values = [k["retained_customers"], k["churned_customers"]]
    wedges, _, autotexts = ax.pie(values, colors=[COLORS["teal"], COLORS["red"]], startangle=90, counterclock=False,
        wedgeprops={"width": .34, "edgecolor": "white", "linewidth": 3}, autopct=lambda p: f"{p:.2f}%", pctdistance=.78, textprops={"color":"white", "weight":"bold", "fontsize":13})
    ax.text(0, 0, f"{k['total_customers']:,}\ncustomers", ha="center", va="center", fontsize=19, fontweight="bold", color=COLORS["navy"])
    ax.legend(wedges, [f"Retained (No): {values[0]:,}", f"Churned (Yes): {values[1]:,}"], loc="center left", bbox_to_anchor=(1.02,.5), frameon=False, fontsize=11)
    ax.set_aspect("equal")
    _save(fig, path, "churn_distribution.png")


def retention_distribution(df: pd.DataFrame, k: dict, cohort: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(11, 6.6))
    fig.subplots_adjust(top=.78, bottom=.13, left=.19, right=.95)
    _title(fig, "Customer retention distribution", "Overall snapshot and tenure-vintage cohorts; retained = Churn = No within each row.")
    labels = ["All customers"] + cohort.TenureCohort.tolist()
    retained = [k["retention_rate_pct"]] + cohort.RetentionRatePct.tolist()
    churned = [k["churn_rate_pct"]] + cohort.ChurnRatePct.tolist()
    y = np.arange(len(labels))
    ax.barh(y, retained, color=COLORS["teal"], label="Retained (No)", height=.62)
    ax.barh(y, churned, left=retained, color=COLORS["red"], label="Churned (Yes)", height=.62)
    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of customers (%)")
    ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.grid(axis="y", visible=False)
    for i, (r, c) in enumerate(zip(retained, churned)):
        ax.text(r/2, i, f"{r:.2f}%", color="white", ha="center", va="center", fontsize=10, fontweight="bold")
        ax.text(r+c/2, i, f"{c:.2f}%", color="white", ha="center", va="center", fontsize=10, fontweight="bold")
    ax.legend(loc="lower right", frameon=False, ncol=2, fontsize=9)
    _save(fig, path, "retention_distribution.png")


def category_chart(table: pd.DataFrame, column: str, title: str, subtitle: str, name: str, path: Path, baseline: float) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 6), gridspec_kw={"width_ratios": [1.1, 1]})
    fig.subplots_adjust(top=.75, bottom=.22, left=.08, right=.96, wspace=.28)
    _title(fig, title, subtitle)
    _bar_rates(axes[0], table, column, "Churn rate by category", baseline=baseline)
    _stacked_counts(axes[1], table, column, "Customer mix by category")
    _save(fig, path, name)


def tenure_analysis(df: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    fig.subplots_adjust(top=.77, bottom=.16, left=.08, right=.96, wspace=.25)
    _title(fig, "Customer tenure and churn", "Tenure is the current recorded tenure, not a historical observation window.")
    sns.histplot(data=df, x="tenure", bins=np.arange(0, 79, 6), color=COLORS["blue"], edgecolor="white", ax=axes[0])
    axes[0].set_title("Tenure distribution (6-month bins)", loc="left", fontweight="bold")
    axes[0].set_xlabel("Tenure (months)"); axes[0].set_ylabel("Customers")
    axes[0].axvline(df.tenure.median(), color=COLORS["red"], linestyle="--", label=f"Median {df.tenure.median():.0f} months")
    axes[0].legend(frameon=False, fontsize=8)
    sns.boxplot(data=df, x="Churn", y="tenure", hue="Churn", order=["No", "Yes"], palette={"No":COLORS["teal"], "Yes":COLORS["red"]}, legend=False, ax=axes[1], width=.52)
    axes[1].set_title("Tenure by churn status", loc="left", fontweight="bold")
    axes[1].set_xlabel("Churn status"); axes[1].set_ylabel("Tenure (months)")
    axes[1].set_xticks([0,1], ["Retained (No)", "Churned (Yes)"])
    for i, label in enumerate(["No", "Yes"]):
        med = df.loc[df.Churn.eq(label), "tenure"].median()
        axes[1].text(i, med+4, f"median {med:.0f}", ha="center", fontsize=9, fontweight="bold", color=COLORS["navy"])
    _save(fig, path, "tenure_analysis.png")


def cohort_churn(cohort: pd.DataFrame, path: Path, baseline: float) -> None:
    fig, ax = plt.subplots(figsize=(11, 6))
    fig.subplots_adjust(top=.77, bottom=.20, left=.10, right=.96)
    _title(fig, "Churn rate by tenure-vintage cohort", "Snapshot comparison only; each denominator is the customers in that tenure band.")
    _bar_rates(ax, cohort, "TenureCohort", "Observed churn rate", baseline=baseline)
    ax.set_xlabel("Tenure cohort (current tenure)")
    _save(fig, path, "cohort_churn.png")


def monthly_charges(df: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    fig.subplots_adjust(top=.77, bottom=.16, left=.08, right=.96, wspace=.25)
    _title(fig, "Monthly charges and churn", "MonthlyCharges is a current charge amount; currency is not specified in the uploaded CSV.")
    sns.histplot(data=df, x="MonthlyCharges", hue="Churn", hue_order=["No", "Yes"], palette={"No":COLORS["teal"], "Yes":COLORS["red"]}, bins=22, alpha=.48, edgecolor="white", ax=axes[0])
    axes[0].set_title("Monthly charge distribution", loc="left", fontweight="bold")
    axes[0].set_xlabel("Monthly charges (dataset units)"); axes[0].set_ylabel("Customers")
    sns.boxplot(data=df, x="Churn", y="MonthlyCharges", hue="Churn", order=["No", "Yes"], palette={"No":COLORS["teal"], "Yes":COLORS["red"]}, legend=False, ax=axes[1], width=.52)
    axes[1].set_title("Monthly charges by churn status", loc="left", fontweight="bold")
    axes[1].set_xlabel("Churn status"); axes[1].set_ylabel("Monthly charges (dataset units)")
    axes[1].set_xticks([0,1], ["Retained (No)", "Churned (Yes)"])
    for i, label in enumerate(["No", "Yes"]):
        med = df.loc[df.Churn.eq(label), "MonthlyCharges"].median()
        axes[1].text(i, med+4, f"median {med:.2f}", ha="center", fontsize=9, fontweight="bold", color=COLORS["navy"])
    _save(fig, path, "monthly_charges_churn.png")


def monthly_bands(table: pd.DataFrame, path: Path, baseline: float) -> None:
    fig, ax = plt.subplots(figsize=(11, 6))
    fig.subplots_adjust(top=.77, bottom=.20, left=.10, right=.96)
    _title(fig, "Monthly charge bands and churn", "Quartiles are fixed from the full dataset; Q4 includes ties at Q3.")
    _bar_rates(ax, table, "MonthlyChargeBand", "Observed churn rate by charge band", baseline=baseline)
    ax.set_xlabel("Monthly charge band")
    _save(fig, path, "monthly_charge_bands.png")


def heatmap(matrix: pd.DataFrame, column: str, order: list[str], title: str, subtitle: str, name: str, path: Path, overall: pd.DataFrame | None = None, overall_label: str = "All", metric: str = "RetentionRatePct", cmap=RETENTION_CMAP) -> None:
    if metric == "RetentionRatePct":
        values, counts = retention_pivot(matrix, column, order, overall, overall_label)
    else:
        values = matrix.pivot(index="TenureCohort", columns=column, values=metric).reindex(index=COHORTS, columns=order)
        counts = matrix.pivot(index="TenureCohort", columns=column, values="Customers").reindex(index=COHORTS, columns=order)
    fig, ax = plt.subplots(figsize=(11, 6.6))
    fig.subplots_adjust(top=.78, bottom=.14, left=.18, right=.93)
    _title(fig, title, subtitle)
    annot = np.empty(values.shape, dtype=object)
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            v, n = values.iloc[i,j], counts.iloc[i,j]
            annot[i,j] = f"{v:.2f}%\nn={int(n):,}" if pd.notna(v) else "n=0"
    sns.heatmap(values, annot=annot, fmt="", cmap=cmap, vmin=0, vmax=100, linewidths=1, linecolor="white", annot_kws={"fontsize":10, "fontweight":"bold"}, cbar_kws={"label": "Retention rate (%)" if metric == "RetentionRatePct" else "Churn rate (%)"}, ax=ax)
    ax.set_xlabel(column); ax.set_ylabel("Tenure cohort (current tenure)")
    ax.set_xticklabels([_short(x) for x in values.columns], rotation=0)
    ax.set_yticklabels(values.index, rotation=0)
    _save(fig, path, name)


def churn_heatmap(matrix: pd.DataFrame, path: Path) -> None:
    values = matrix.pivot(index="Contract", columns="PaymentMethod", values="ChurnRatePct").reindex(index=CONTRACT_ORDER, columns=PAYMENT_ORDER)
    counts = matrix.pivot(index="Contract", columns="PaymentMethod", values="Customers").reindex(index=CONTRACT_ORDER, columns=PAYMENT_ORDER)
    fig, ax = plt.subplots(figsize=(11, 6.4))
    fig.subplots_adjust(top=.78, bottom=.20, left=.18, right=.93)
    _title(fig, "Churn heatmap: contract × payment method", "Cell rates use each cell's customers as denominator; colors are fixed from 0% to 100%.")
    annot = np.empty(values.shape, dtype=object)
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            v, n = values.iloc[i,j], counts.iloc[i,j]
            annot[i,j] = f"{v:.2f}%\nn={int(n):,}" if pd.notna(v) else "n=0"
    sns.heatmap(values, annot=annot, fmt="", cmap=CHURN_CMAP, vmin=0, vmax=100, linewidths=1, linecolor="white", annot_kws={"fontsize":10, "fontweight":"bold"}, cbar_kws={"label":"Churn rate (%)"}, ax=ax)
    ax.set_xlabel("Payment method"); ax.set_ylabel("Contract")
    ax.set_xticklabels([_short(x) for x in values.columns], rotation=0)
    ax.set_yticklabels(values.index, rotation=0)
    _save(fig, path, "churn_heatmap.png")


def high_risk(risk: pd.DataFrame, path: Path, baseline: float) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 7), gridspec_kw={"width_ratios": [1, 1.1]})
    fig.subplots_adjust(top=.78, bottom=.13, left=.25, right=.97, wspace=.65)
    _title(fig, "High-risk customer segmentation", f"Observed churn rates; segments overlap and must not be added together. Dashed line = overall baseline ({baseline:.2f}%).")
    for ax, subset, title in [(axes[0], risk.loc[risk.SegmentType.eq("Individual")], "Individual flags"), (axes[1], risk.loc[~risk.SegmentType.eq("Individual")], "Intersections / composite")]:
        subset = subset.sort_values("ChurnRatePct", ascending=True)
        ax.barh(subset.Segment, subset.ChurnRatePct, color=COLORS["red"], height=.58)
        ax.set_xlim(0, 100); ax.set_xlabel("Churn rate (%)"); ax.set_title(title, loc="left", fontweight="bold", pad=10)
        ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
        ax.axvline(baseline, color=COLORS["navy"], linestyle="--", linewidth=1.3)
        ax.grid(axis="y", visible=False)
        for i, (_, row) in enumerate(subset.iterrows()):
            ax.text(row.ChurnRatePct+1.2, i, f"{row.ChurnRatePct:.2f}%", va="center", fontsize=9, fontweight="bold")
            ax.text(row.ChurnRatePct+1.2, i+.22, f"n={int(row.Customers):,}", va="center", fontsize=7.5, color=COLORS["gray"])
    _save(fig, path, "high_risk_analysis.png")


def _count_panel(ax, df: pd.DataFrame, column: str, title: str, labels: dict | None = None, order: list | None = None) -> None:
    counts = df[column].value_counts().reindex(order) if order else df[column].value_counts()
    names = [labels.get(x, str(x)) if labels else str(x) for x in counts.index]
    ax.bar(names, counts.values, color=[COLORS["blue"], COLORS["teal"], COLORS["amber"], COLORS["red"]][:len(counts)])
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_ylabel("Customers")
    ax.grid(axis="x", visible=False)
    for i, v in enumerate(counts.values):
        ax.text(i, v+max(counts.values)*.02, f"{int(v):,}", ha="center", fontsize=9, fontweight="bold")


def demographics(df: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.subplots_adjust(top=.82, bottom=.10, left=.09, right=.96, hspace=.48, wspace=.28)
    _title(fig, "Customer profile and demographics", "Counts use all valid customer records; senior citizen is a binary source field.")
    _count_panel(axes[0,0], df, "gender", "Gender", order=["Female", "Male"])
    _count_panel(axes[0,1], df, "SeniorCitizen", "Senior citizen", labels={0:"No (0)", 1:"Yes (1)"}, order=[0,1])
    _count_panel(axes[1,0], df, "Partner", "Partner", order=["No", "Yes"])
    _count_panel(axes[1,1], df, "Dependents", "Dependents", order=["No", "Yes"])
    _save(fig, path, "customer_demographics.png")


def numerical_distributions(df: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(14, 6))
    fig.subplots_adjust(top=.76, bottom=.18, left=.07, right=.97, wspace=.28)
    _title(fig, "Numerical feature distributions", "TotalCharges includes the 11 documented zero-tenure imputations; the raw file is unchanged.")
    for ax, col, title, color in zip(axes, ["tenure", "MonthlyCharges", "TotalCharges"], ["Tenure (months)", "Monthly charges (dataset units)", "Total charges (dataset units)"], [COLORS["blue"], COLORS["teal"], COLORS["amber"]]):
        sns.histplot(df[col], bins=24, color=color, edgecolor="white", ax=ax)
        ax.set_title(title, loc="left", fontweight="bold")
        ax.set_xlabel(title); ax.set_ylabel("Customers")
        ax.axvline(df[col].median(), color=COLORS["navy"], linestyle="--", linewidth=1.2, label=f"Median {df[col].median():,.2f}")
        ax.legend(frameon=False, fontsize=8)
    _save(fig, path, "numerical_distributions.png")


def service_distribution(df: pd.DataFrame, path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.subplots_adjust(top=.82, bottom=.12, left=.09, right=.96, hspace=.48, wspace=.28)
    _title(fig, "Service and billing distribution", "'No internet service' is a valid category and is not treated as missing data.")
    _count_panel(axes[0,0], df, "InternetService", "Internet service", order=INTERNET_ORDER)
    _count_panel(axes[0,1], df, "PhoneService", "Phone service", order=["No", "Yes"])
    _count_panel(axes[1,0], df, "OnlineSecurity", "Online security", order=["No", "Yes", "No internet service"])
    _count_panel(axes[1,1], df, "PaperlessBilling", "Paperless billing", order=["No", "Yes"])
    _save(fig, path, "service_distribution.png")


def correlation(df: pd.DataFrame, path: Path) -> None:
    corr = correlation_matrix(df)
    labels = ["Senior citizen", "Tenure", "Monthly charges", "Total charges", "Churn flag"]
    corr.index = labels; corr.columns = labels
    fig, ax = plt.subplots(figsize=(9, 6.5))
    fig.subplots_adjust(top=.78, bottom=.15, left=.18, right=.94)
    _title(fig, "Correlation heatmap", "Pearson correlation; binary ChurnFlag is 1 for Yes. Association is not causation.")
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", vmin=-1, vmax=1, center=0, linewidths=1, linecolor="white", annot_kws={"fontsize":11, "fontweight":"bold"}, cbar_kws={"label":"Pearson r"}, ax=ax)
    ax.set_xticklabels(labels, rotation=25, ha="right"); ax.set_yticklabels(labels, rotation=0)
    _save(fig, path, "correlation_heatmap.png")


def risk_flags(df: pd.DataFrame, path: Path) -> None:
    table = risk_flag_counts(df)
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    fig.subplots_adjust(top=.77, bottom=.18, left=.08, right=.96, wspace=.28)
    _title(fig, "Risk flags and observed churn", "Six transparent flags are counted per customer; this is not a predictive model.")
    axes[0].bar(table.RiskFlagCount, table.Customers, color=COLORS["blue"])
    axes[0].set_title("Customers by flag count", loc="left", fontweight="bold")
    axes[0].set_xlabel("Number of risk flags"); axes[0].set_ylabel("Customers")
    axes[0].set_xticks(table.RiskFlagCount)
    for x, n in zip(table.RiskFlagCount, table.Customers): axes[0].text(x, n+30, f"{int(n):,}", ha="center", fontsize=9)
    axes[1].bar(table.RiskFlagCount, table.ChurnRatePct, color=COLORS["red"])
    axes[1].set_title("Churn rate by flag count", loc="left", fontweight="bold")
    axes[1].set_xlabel("Number of risk flags"); axes[1].set_ylabel("Churn rate (%)"); axes[1].set_ylim(0,100); axes[1].set_xticks(table.RiskFlagCount)
    for x, r in zip(table.RiskFlagCount, table.ChurnRatePct): axes[1].text(x, r+2, f"{r:.2f}%", ha="center", fontsize=9)
    _save(fig, path, "risk_flag_distribution.png")


def interactive_churn(analysis: dict, path: Path) -> None:
    views = [("Contract", analysis["contract"], "Contract"), ("Payment method", analysis["payment"], "PaymentMethod"), ("Internet service", analysis["internet"], "InternetService"), ("Tech support", analysis["tech_support"], "TechSupport"), ("Tenure cohort", analysis["cohort_summary"], "TenureCohort"), ("Monthly charge band", analysis["monthly_charge_bands"], "MonthlyChargeBand")]
    first = views[0]
    fig = go.Figure(go.Bar(x=first[1][first[2]], y=first[1].ChurnRatePct, marker_color=COLORS["red"], text=[f"{v:.2f}%" for v in first[1].ChurnRatePct], textposition="outside", customdata=np.column_stack([first[1].Customers, first[1].Churned]), hovertemplate="%{x}<br>Churn: %{y:.2f}%<br>Customers: %{customdata[0]:,}<br>Churned: %{customdata[1]:,}<extra></extra>"))
    buttons = []
    for label, table, col in views:
        buttons.append({"label": label, "method":"update", "args":[{"x":[table[col].tolist()], "y":[table.ChurnRatePct.tolist()], "text":[[f"{v:.2f}%" for v in table.ChurnRatePct]], "customdata":[np.column_stack([table.Customers, table.Churned]).tolist()]}, {"title":f"Observed churn by {label.lower()}", "xaxis.title":label}]})
    fig.update_layout(title="Observed churn by contract", template="plotly_white", paper_bgcolor="white", plot_bgcolor="white", font={"family":"Arial", "color":COLORS["navy"]}, margin={"t":105,"b":110,"l":70,"r":40}, height=620, yaxis={"title":"Churn rate (%)", "range":[0,100], "ticksuffix":"%"}, xaxis={"title":"Contract"}, updatemenus=[{"buttons":buttons,"direction":"down","showactive":True,"x":0,"xanchor":"left","y":1.18,"yanchor":"top"}])
    fig.add_hline(y=analysis["kpis"]["churn_rate_pct"], line_dash="dash", line_color=COLORS["navy"], annotation_text=f"Overall {analysis['kpis']['churn_rate_pct']:.2f}%", annotation_position="top left")
    fig.write_html(path / "interactive_churn.html", include_plotlyjs=True, full_html=True, config={"displaylogo":False, "responsive":True})


def interactive_cohort(analysis: dict, path: Path) -> None:
    cohort = analysis["cohort_summary"]
    specs = [("Contract", analysis["cohort_retention_matrix"], "Contract", CONTRACT_ORDER, "All contracts"), ("Internet service", analysis["cohort_internet_retention_matrix"], "InternetService", INTERNET_ORDER, "All services")]
    traces = []
    for label, matrix, col, order, overall_label in specs:
        values, counts = retention_pivot(matrix, col, order, cohort, overall_label)
        text = [[f"{v:.2f}%<br>n={int(n):,}" if pd.notna(v) else "n=0" for v,n in zip(row, countrow)] for row,countrow in zip(values.to_numpy(), counts.to_numpy())]
        traces.append(go.Heatmap(z=values.to_numpy(), x=values.columns.tolist(), y=values.index.tolist(), text=text, texttemplate="%{text}", hovertemplate="%{y}<br>%{x}<br>Retention: %{z:.2f}%<extra></extra>", colorscale=[[0,"#FDE8E5"],[.35,"#FAD7A0"],[.65,"#DDF3EE"],[1,"#0F766E"]], zmin=0,zmax=100, colorbar={"title":"Retention (%)"}, visible=len(traces)==0))
    fig = go.Figure(traces)
    fig.update_layout(title="Tenure cohort retention matrix (snapshot)", template="plotly_white", font={"family":"Arial", "color":COLORS["navy"]}, margin={"t":105,"b":80,"l":140,"r":90}, height=620, xaxis={"title":"Contract"}, yaxis={"title":"Tenure cohort", "autorange":"reversed"}, updatemenus=[{"buttons":[{"label":"Contract","method":"update","args":[{"visible":[True,False]},{"xaxis.title":"Contract"}]},{"label":"Internet service","method":"update","args":[{"visible":[False,True]},{"xaxis.title":"Internet service"}]}],"direction":"down","showactive":True,"x":0,"xanchor":"left","y":1.18,"yanchor":"top"}])
    fig.write_html(path / "interactive_cohort.html", include_plotlyjs=True, full_html=True, config={"displaylogo":False,"responsive":True})


def plot_all(df: pd.DataFrame, analysis: dict, path: Path = VISUALS) -> list[str]:
    path = Path(path); path.mkdir(parents=True, exist_ok=True)
    k = analysis["kpis"]; cohort = analysis["cohort_summary"]
    churn_distribution(df, k, path)
    retention_distribution(df, k, cohort, path)
    category_chart(analysis["contract"], "Contract", "Contract-wise churn analysis", "Month-to-month, one-year and two-year contracts; rates use each contract's customer count.", "contract_analysis.png", path, k["churn_rate_pct"])
    category_chart(analysis["payment"], "PaymentMethod", "Payment-method churn analysis", "Payment method is an association in this snapshot; it is not evidence of causality.", "payment_analysis.png", path, k["churn_rate_pct"])
    tenure_analysis(df, path)
    cohort_churn(cohort, path, k["churn_rate_pct"])
    monthly_charges(df, path)
    monthly_bands(analysis["monthly_charge_bands"], path, k["churn_rate_pct"])
    category_chart(analysis["internet"], "InternetService", "Internet service versus churn", "Fiber optic, DSL and no internet service are distinct customer groups.", "internet_service_churn.png", path, k["churn_rate_pct"])
    category_chart(analysis["tech_support"], "TechSupport", "Tech Support versus churn", "Explicit 'No' excludes customers with no internet service; these are not the same segment.", "tech_support_churn.png", path, k["churn_rate_pct"])
    heatmap(analysis["cohort_retention_matrix"], "Contract", CONTRACT_ORDER, "Cohort retention matrix", "Rows = current tenure bands; columns = contract. Cell = retained / customers in that cell.", "cohort_retention_matrix.png", path, cohort, "All contracts")
    heatmap(analysis["cohort_internet_retention_matrix"], "InternetService", INTERNET_ORDER, "Cohort retention by internet service", "Snapshot retention; no historical monthly records or acquisition dates are inferred.", "cohort_internet_retention_heatmap.png", path, cohort, "All services")
    churn_heatmap(analysis["contract_payment_heatmap"], path)
    high_risk(analysis["risk_segments"], path, k["churn_rate_pct"])
    demographics(df, path)
    numerical_distributions(df, path)
    service_distribution(df, path)
    correlation(df, path)
    risk_flags(df, path)
    interactive_churn(analysis, path)
    interactive_cohort(analysis, path)
    return CHART_FILES


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=CLEANED_PATH)
    parser.add_argument("--output", type=Path, default=VISUALS)
    args = parser.parse_args()
    df = pd.read_csv(args.input)
    from .run_analysis import build_analysis
    analysis = build_analysis(df)
    files = plot_all(df, analysis, args.output)
    print(f"Generated {len(files)} visualizations in {args.output}")


if __name__ == "__main__":
    main()
