"""Reusable churn KPIs, segment summaries and data-derived business insights."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CLEANED_PATH, CONTRACT_ORDER, INTERNET_ORDER, MONTHLY_BANDS, PAYMENT_ORDER, RISK_DEFINITIONS, RISK_FLAG_COLUMNS, RISK_TIERS, TECH_ORDER


def summarize(df: pd.DataFrame, group_cols: list[str] | None = None, order: list[str] | None = None) -> pd.DataFrame:
    """Return counts and rates; rate columns are fractions (0–1), Pct columns are 0–100."""
    if group_cols:
        grouped = df.groupby(group_cols, observed=True, sort=False)
        result = grouped.agg(Customers=("customerID", "size"), Churned=("ChurnFlag", "sum"), Retained=("RetainedFlag", "sum")).reset_index()
        if order is not None and len(group_cols) == 1:
            result[group_cols[0]] = pd.Categorical(result[group_cols[0]], categories=order, ordered=True)
            result = result.sort_values(group_cols[0]).reset_index(drop=True)
            result[group_cols[0]] = result[group_cols[0]].astype(str)
    else:
        result = pd.DataFrame([{"Customers": int(len(df)), "Churned": int(df.ChurnFlag.sum()), "Retained": int(df.RetainedFlag.sum())}])
    denominator = result.Customers.where(result.Customers.ne(0))
    result["ChurnRate"] = result.Churned.div(denominator)
    result["RetentionRate"] = result.Retained.div(denominator)
    result["ChurnRatePct"] = result.ChurnRate * 100
    result["RetentionRatePct"] = result.RetentionRate * 100
    result["CustomerShare"] = result.Customers / len(df) if len(df) else np.nan
    result["ChurnShare"] = result.Churned / df.ChurnFlag.sum() if df.ChurnFlag.sum() else np.nan
    result["CustomerSharePct"] = result.CustomerShare * 100
    result["ChurnSharePct"] = result.ChurnShare * 100
    return result


def baseline_kpis(df: pd.DataFrame) -> dict:
    total = int(len(df))
    churned = int(df.Churn.eq("Yes").sum())
    retained = int(df.Churn.eq("No").sum())
    if not total or churned + retained != total:
        raise ValueError("Churn status must partition all valid customers.")
    if not np.isclose(churned / total + retained / total, 1):
        raise ValueError("Churn and retention rates do not sum to 1.")
    return {
        "total_customers": total, "churned_customers": churned, "retained_customers": retained,
        "churn_rate": churned / total, "retention_rate": retained / total,
        "churn_rate_pct": churned / total * 100, "retention_rate_pct": retained / total * 100,
        "customer_ids_unique": bool(df.customerID.is_unique),
        "churn_flag_sum": int(df.ChurnFlag.sum()), "retained_flag_sum": int(df.RetainedFlag.sum()),
        "monthly_charges_q1": float(df.MonthlyCharges.quantile(.25)),
        "monthly_charges_median": float(df.MonthlyCharges.median()),
        "monthly_charges_q3": float(df.MonthlyCharges.quantile(.75)),
    }


def risk_mask(df: pd.DataFrame, segment_key: str) -> pd.Series:
    flags = {
        "FIBER": df.FiberOpticFlag.eq(1), "NO_SUPPORT": df.NoTechSupportFlag.eq(1),
        "MTM": df.MonthToMonthFlag.eq(1), "HIGH_MONTHLY": df.HighMonthlyChargesFlag.eq(1),
        "SHORT": df.ShortTenureFlag.eq(1), "ECHECK": df.ElectronicCheckFlag.eq(1),
        "MTM_ECHECK_SHORT": df.MonthToMonthFlag.eq(1) & df.ElectronicCheckFlag.eq(1) & df.ShortTenureFlag.eq(1),
        "FIBER_NO_SUPPORT": df.FiberOpticFlag.eq(1) & df.NoTechSupportFlag.eq(1),
        "FOUR_PLUS": df.RiskFlagCount.ge(4),
        "FIBER_SHORT": df.FiberOpticFlag.eq(1) & df.ShortTenureFlag.eq(1),
    }
    if segment_key not in flags:
        raise ValueError(f"Unknown risk segment: {segment_key}")
    return flags[segment_key]


def risk_segments(df: pd.DataFrame) -> pd.DataFrame:
    base = baseline_kpis(df)["churn_rate"]
    rows = []
    for item in RISK_DEFINITIONS:
        mask = risk_mask(df, item["SegmentKey"])
        sub = df.loc[mask]
        counts = summarize(sub).iloc[0]
        rows.append({
            **item, "Customers": int(counts.Customers), "Churned": int(counts.Churned), "Retained": int(counts.Retained),
            "ChurnRate": float(counts.ChurnRate), "RetentionRate": float(counts.RetentionRate),
            "ChurnRatePct": float(counts.ChurnRatePct), "RetentionRatePct": float(counts.RetentionRatePct),
            "LiftVsBaselinePp": float((counts.ChurnRate - base) * 100) if int(counts.Customers) else np.nan,
            "ChurnSharePct": float(counts.Churned / df.ChurnFlag.sum() * 100) if df.ChurnFlag.sum() else 0.0,
        })
    return pd.DataFrame(rows)


def risk_flag_counts(df: pd.DataFrame) -> pd.DataFrame:
    result = summarize(df, ["RiskFlagCount"])
    result = result.sort_values("RiskFlagCount").reset_index(drop=True)
    return result


def risk_tier_summary(df: pd.DataFrame) -> pd.DataFrame:
    return summarize(df, ["RiskTier"], RISK_TIERS)


def dimension_summaries(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {
        "contract": summarize(df, ["Contract"], CONTRACT_ORDER),
        "payment": summarize(df, ["PaymentMethod"], PAYMENT_ORDER),
        "internet": summarize(df, ["InternetService"], INTERNET_ORDER),
        "tech_support": summarize(df, ["TechSupport"], TECH_ORDER),
        "monthly_charge_bands": summarize(df, ["MonthlyChargeBand"], MONTHLY_BANDS),
    }


def heatmap_summary(df: pd.DataFrame, row: str, column: str) -> pd.DataFrame:
    return summarize(df, [row, column])


def _row(table: pd.DataFrame, column: str, value: str) -> pd.Series:
    return table.loc[table[column].eq(value)].iloc[0]


def build_insights(df: pd.DataFrame, analysis: dict) -> list[dict]:
    k = analysis["kpis"]
    cohort = analysis["cohort_summary"]
    contract = analysis["contract"]
    payment = analysis["payment"]
    tech = analysis["tech_support"]
    internet = analysis["internet"]
    risk = analysis["risk_segments"]
    early = cohort.iloc[0]
    late = cohort.iloc[-1]
    mtm = _row(contract, "Contract", "Month-to-month")
    two = _row(contract, "Contract", "Two year")
    echeck = _row(payment, "PaymentMethod", "Electronic check")
    no_support = _row(tech, "TechSupport", "No")
    support = _row(tech, "TechSupport", "Yes")
    fiber = _row(internet, "InternetService", "Fiber optic")
    combo = _row(risk, "SegmentKey", "MTM_ECHECK_SHORT")
    fiber_short = _row(risk, "SegmentKey", "FIBER_SHORT")
    four = _row(risk, "SegmentKey", "FOUR_PLUS")
    high = _row(risk, "SegmentKey", "HIGH_MONTHLY")
    return [
        {"id": "baseline", "title": "Baseline churn is material", "priority": "Context", "evidence": f"{k['churned_customers']:,} of {k['total_customers']:,} customers churned ({k['churn_rate_pct']:.2f}%); {k['retained_customers']:,} were retained ({k['retention_rate_pct']:.2f}%).", "recommendation": "Use the observed churn rate as a baseline for a controlled retention pilot; do not treat it as a monthly or annual rate.", "metric": "Churn rate, retention rate, pilot lift"},
        {"id": "early", "title": "Early-tenure customers need immediate attention", "priority": "P1", "evidence": f"0–12 months: {early.Churned:,}/{early.Customers:,} churned ({early.ChurnRatePct:.2f}%); 61–72 months: {late.Churned:,}/{late.Customers:,} ({late.ChurnRatePct:.2f}%).", "recommendation": "Run a 30/60/90-day onboarding and proactive outreach pilot for short-tenure customers; track cohort-level churn and opt-outs.", "metric": "Pilot vs control churn; 90-day engagement"},
        {"id": "contract", "title": "Month-to-month is the highest-churn contract", "priority": "P1", "evidence": f"Month-to-month: {mtm.ChurnRatePct:.2f}% ({mtm.Churned:,}/{mtm.Customers:,}); two-year: {two.ChurnRatePct:.2f}% ({two.Churned:,}/{two.Customers:,}). Month-to-month accounts for {mtm.ChurnSharePct:.2f}% of churned customers.", "recommendation": "Offer transparent one-/two-year migration incentives and renewal reminders; test economics and avoid coercive lock-in.", "metric": "Contract migration, churn lift, incentive margin"},
        {"id": "payment", "title": "Electronic check is associated with higher churn", "priority": "P1", "evidence": f"Electronic check: {echeck.ChurnRatePct:.2f}% ({echeck.Churned:,}/{echeck.Customers:,}); {echeck.ChurnSharePct:.2f}% of all churned customers used it.", "recommendation": "Audit failed-payment journeys; offer opt-in autopay and clear reminders, then A/B test the experience. Do not infer payment method causes churn.", "metric": "Payment failure rate, autopay adoption, churn"},
        {"id": "support", "title": "Explicit lack of Tech Support is a risk signal", "priority": "P1", "evidence": f"TechSupport = No: {no_support.ChurnRatePct:.2f}% ({no_support.Churned:,}/{no_support.Customers:,}); Yes: {support.ChurnRatePct:.2f}% ({support.Churned:,}/{support.Customers:,}). 'No internet service' is excluded from this comparison.", "recommendation": "Offer proactive support and a support trial to eligible internet customers; prioritize fiber customers without support and monitor service quality.", "metric": "Support adoption, repeat contacts, churn"},
        {"id": "fiber", "title": "Fiber optic churn is elevated, especially early", "priority": "P1", "evidence": f"Fiber optic: {fiber.ChurnRatePct:.2f}% ({fiber.Churned:,}/{fiber.Customers:,}); fiber + 0–12 months: {fiber_short.ChurnRatePct:.2f}% ({fiber_short.Churned:,}/{fiber_short.Customers:,}).", "recommendation": "Audit fiber activation, reliability and early-life support; pilot a service-quality check-in for new fiber customers.", "metric": "Activation issues, support resolution, churn"},
        {"id": "intersection", "title": "Overlapping flags concentrate churn risk", "priority": "P1", "evidence": f"Month-to-month + electronic check + 0–12 months: {combo.ChurnRatePct:.2f}% ({combo.Churned:,}/{combo.Customers:,}); 4+ flags: {four.ChurnRatePct:.2f}% ({four.Churned:,}/{four.Customers:,}).", "recommendation": "Prioritize the intersection for a targeted save campaign; deduplicate customers across flags and cap outreach frequency.", "metric": "Unique reach, response, pilot churn lift"},
        {"id": "charges", "title": "High monthly charges warrant value review", "priority": "P3", "evidence": f"MonthlyCharges >= Q3 ({k['monthly_charges_q3']:.2f}): {high.ChurnRatePct:.2f}% ({high.Churned:,}/{high.Customers:,}), {high.LiftVsBaselinePp:+.2f} percentage points vs baseline.", "recommendation": "Review plan value and service experience for high-charge customers; test personalized offers without assuming price alone causes churn.", "metric": "Offer response, churn, margin"},
    ]


def validate_analysis(df: pd.DataFrame, analysis: dict) -> dict:
    checks = {}
    k = baseline_kpis(df)
    checks["kpi_partition"] = k["total_customers"] == k["churned_customers"] + k["retained_customers"]
    checks["kpi_rates_sum_to_one"] = bool(np.isclose(k["churn_rate"] + k["retention_rate"], 1))
    checks["unique_customer_ids"] = bool(df.customerID.is_unique)
    checks["no_missing_values"] = not bool(df.isna().any().any())
    checks["risk_flags_binary"] = all(set(df[c].unique()) <= {0, 1} for c in RISK_FLAG_COLUMNS)
    checks["risk_flag_count_consistent"] = bool(df.RiskFlagCount.eq(df[RISK_FLAG_COLUMNS].sum(axis=1)).all())
    checks["cohort_customer_reconciliation"] = int(analysis["cohort_summary"].Customers.sum()) == k["total_customers"]
    checks["cohort_churn_reconciliation"] = int(analysis["cohort_summary"].Churned.sum()) == k["churned_customers"]
    for key in ["contract", "payment", "internet", "tech_support", "monthly_charge_bands"]:
        checks[f"{key}_reconciliation"] = int(analysis[key].Customers.sum()) == k["total_customers"] and int(analysis[key].Churned.sum()) == k["churned_customers"]
    checks["matrix_reconciliation"] = int(analysis["cohort_retention_matrix"].Customers.sum()) == k["total_customers"]
    checks["risk_segments_overlap_by_design"] = int(analysis["risk_segments"].loc[analysis["risk_segments"].SegmentType.eq("Individual"), "Customers"].sum()) > k["total_customers"]
    if not all(checks.values()):
        raise AssertionError(f"Analytical validation failed: {checks}")
    return checks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=CLEANED_PATH)
    args = parser.parse_args()
    df = pd.read_csv(args.input)
    print(json.dumps(baseline_kpis(df), indent=2))


if __name__ == "__main__":
    main()
