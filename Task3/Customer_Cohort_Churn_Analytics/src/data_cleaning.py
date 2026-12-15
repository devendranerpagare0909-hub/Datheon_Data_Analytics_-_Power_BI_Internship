"""Inspect, validate and clean the supplied Telco CSV without altering the source."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CATEGORICAL_DOMAINS, CLEANED_PATH, COHORT_BOUNDS, COHORTS, EXPECTED_COLUMNS, MONTHLY_BANDS, RAW_PATH, RISK_FLAG_COLUMNS, RISK_TIERS

ID_PATTERN = re.compile(r"^[0-9]{4}-[A-Z]{5}$")


def file_sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _numeric(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.str.strip().replace("", np.nan), errors="coerce")


def _numeric_summary(series: pd.Series) -> dict:
    valid = pd.to_numeric(series, errors="coerce").dropna()
    return {
        "count": int(valid.count()), "missing": int(series.isna().sum()),
        "mean": float(valid.mean()) if len(valid) else None,
        "std": float(valid.std()) if len(valid) else None,
        "min": float(valid.min()) if len(valid) else None,
        "q1": float(valid.quantile(.25)) if len(valid) else None,
        "median": float(valid.median()) if len(valid) else None,
        "q3": float(valid.quantile(.75)) if len(valid) else None,
        "max": float(valid.max()) if len(valid) else None,
    }


def inspect_source(path: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    inferred = pd.read_csv(path)
    if list(raw.columns) != EXPECTED_COLUMNS:
        raise ValueError(f"Unexpected schema: {list(raw.columns)}; expected {EXPECTED_COLUMNS}")
    if raw.empty:
        raise ValueError("The uploaded dataset is empty.")
    blank_counts = {c: int(raw[c].str.strip().eq("").sum()) for c in raw.columns}
    invalid_ids = int((~raw.customerID.map(lambda x: bool(ID_PATTERN.fullmatch(x)))).sum())
    duplicate_ids = int(raw.customerID.duplicated(keep=False).sum())
    duplicate_rows = int(raw.duplicated(keep=False).sum())
    if invalid_ids:
        raise ValueError(f"Invalid customer identifiers: {invalid_ids}")
    if duplicate_ids:
        raise ValueError(f"Duplicate customer identifiers affect {duplicate_ids} rows; no rows removed automatically.")
    if duplicate_rows:
        raise ValueError(f"Exact duplicate rows affect {duplicate_rows} rows; no rows removed automatically.")
    if any(blank_counts[c] for c in raw.columns if c != "TotalCharges"):
        raise ValueError(f"Unexpected blank values: {blank_counts}")
    whitespace = {c: int(raw[c].str.strip().ne(raw[c]).sum()) for c in raw.columns if c != "TotalCharges"}
    audit = {
        "source_file": path.name, "source_sha256": file_sha256(path),
        "shape": list(raw.shape), "columns": list(raw.columns),
        "raw_dtypes": {k: str(v) for k, v in inferred.dtypes.items()},
        "pandas_default_missing": {k: int(v) for k, v in inferred.isna().sum().items()},
        "blank_or_whitespace_counts": blank_counts,
        "unique_counts": {c: int(raw[c].nunique(dropna=False)) for c in raw.columns},
        "duplicate_rows": duplicate_rows, "duplicate_customer_ids": duplicate_ids,
        "invalid_customer_ids": invalid_ids, "whitespace_trimmed": whitespace,
        "categorical_values": {c: {str(k): int(v) for k, v in raw[c].value_counts(dropna=False).items()} for c in CATEGORICAL_DOMAINS},
    }
    return raw, inferred, audit


def clean_dataset(raw_path: Path = RAW_PATH, output_path: Path | None = CLEANED_PATH) -> tuple[pd.DataFrame, dict]:
    raw, inferred, audit = inspect_source(raw_path)
    df = raw.copy()
    for column, allowed in CATEGORICAL_DOMAINS.items():
        df[column] = df[column].str.strip()
        invalid = sorted(set(df[column]) - set(allowed))
        if invalid:
            raise ValueError(f"Invalid {column} values: {invalid}")
    df["SeniorCitizen"] = df["SeniorCitizen"].astype("int64")
    for column in ["tenure", "MonthlyCharges", "TotalCharges"]:
        df[column] = _numeric(df[column])
    total_blank = raw.TotalCharges.str.strip().eq("")
    nonblank_invalid = (~total_blank & df.TotalCharges.isna()).sum()
    if nonblank_invalid:
        raise ValueError(f"Nonblank TotalCharges contains {nonblank_invalid} nonnumeric values.")
    if df.tenure.isna().any() or df.MonthlyCharges.isna().any():
        raise ValueError("tenure and MonthlyCharges must be numeric and nonmissing.")
    if not np.isfinite(df.tenure).all() or not np.isfinite(df.MonthlyCharges).all():
        raise ValueError("tenure and MonthlyCharges must be finite.")
    if not (df.tenure.eq(df.tenure.round())).all() or not df.tenure.between(0, 72).all():
        raise ValueError("tenure must be an integer between 0 and 72 months.")
    if not df.MonthlyCharges.gt(0).all():
        raise ValueError("MonthlyCharges must be positive.")
    if df.TotalCharges.dropna().lt(0).any() or not np.isfinite(df.TotalCharges.dropna()).all():
        raise ValueError("TotalCharges must be finite and nonnegative.")
    if (total_blank & df.tenure.ne(0)).any():
        raise ValueError("A blank TotalCharges occurs at nonzero tenure; do not impute zero automatically.")
    if (df.tenure.eq(0) & ~total_blank).any():
        audit["zero_tenure_nonblank_total_charges"] = int((df.tenure.eq(0) & ~total_blank).sum())
    else:
        audit["zero_tenure_nonblank_total_charges"] = 0
    df["tenure"] = df["tenure"].astype("int64")
    df["TotalChargesWasBlank"] = total_blank.astype("int64")
    df.loc[total_blank, "TotalCharges"] = 0.0
    df["TotalCharges"] = df["TotalCharges"].astype("float64")
    df["MonthlyCharges"] = df["MonthlyCharges"].astype("float64")
    df["ChurnFlag"] = df.Churn.eq("Yes").astype("int64")
    df["RetainedFlag"] = df.Churn.eq("No").astype("int64")

    # Service consistency checks: missing service is a valid, distinct category.
    service_cols = ["OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"]
    service_inconsistencies = {c: int((df.InternetService.eq("No") & df[c].ne("No internet service")).sum()) for c in service_cols}
    service_inconsistencies["MultipleLines"] = int((df.PhoneService.eq("No") & df.MultipleLines.ne("No phone service")).sum())
    service_inconsistencies["InternetServiceNoReverse"] = int((df.InternetService.ne("No") & df.TechSupport.eq("No internet service")).sum())
    service_inconsistencies["PhoneServiceNoReverse"] = int((df.PhoneService.ne("No") & df.MultipleLines.eq("No phone service")).sum())
    if any(service_inconsistencies.values()):
        raise ValueError(f"Service consistency failures: {service_inconsistencies}")

    df["TenureCohort"] = pd.cut(df.tenure, bins=[-1, 12, 24, 36, 48, 60, 72], labels=COHORTS, ordered=True).astype(str)
    df["TenureCohortOrder"] = df.TenureCohort.map({v: i for i, v in enumerate(COHORTS, 1)}).astype("int64")
    q1, median, q3 = df.MonthlyCharges.quantile([.25, .5, .75])
    bands = pd.Series(MONTHLY_BANDS[2], index=df.index)
    bands.loc[df.MonthlyCharges.le(q1)] = MONTHLY_BANDS[0]
    bands.loc[df.MonthlyCharges.gt(q1) & df.MonthlyCharges.le(median)] = MONTHLY_BANDS[1]
    bands.loc[df.MonthlyCharges.ge(q3)] = MONTHLY_BANDS[3]
    df["MonthlyChargeBand"] = bands
    df["MonthlyChargeBandOrder"] = df.MonthlyChargeBand.map({v: i for i, v in enumerate(MONTHLY_BANDS, 1)}).astype("int64")
    df["FiberOpticFlag"] = df.InternetService.eq("Fiber optic").astype("int64")
    df["NoTechSupportFlag"] = df.TechSupport.eq("No").astype("int64")
    df["MonthToMonthFlag"] = df.Contract.eq("Month-to-month").astype("int64")
    df["HighMonthlyChargesFlag"] = df.MonthlyCharges.ge(q3).astype("int64")
    df["ShortTenureFlag"] = df.tenure.le(12).astype("int64")
    df["ElectronicCheckFlag"] = df.PaymentMethod.eq("Electronic check").astype("int64")
    df["RiskFlagCount"] = df[RISK_FLAG_COLUMNS].sum(axis=1).astype("int64")
    df["RiskTier"] = np.select([df.RiskFlagCount.le(1), df.RiskFlagCount.eq(2), df.RiskFlagCount.eq(3)], RISK_TIERS[:3], default=RISK_TIERS[3])
    df["RiskTierOrder"] = df.RiskTier.map({v: i for i, v in enumerate(RISK_TIERS, 1)}).astype("int64")

    audit.update({
        "invalid_categorical_counts": {c: int((~df[c].astype(str).isin(allowed)).sum()) for c, allowed in CATEGORICAL_DOMAINS.items()},
        "cleaned_dtypes": {k: str(v) for k, v in df.dtypes.items()},
        "numeric_invalid_counts": {"tenure": int(_numeric(raw.tenure).isna().sum()), "MonthlyCharges": int(_numeric(raw.MonthlyCharges).isna().sum()), "TotalCharges_nonblank": int(nonblank_invalid)},
        "negative_counts": {c: int(df[c].lt(0).sum()) for c in ["tenure", "MonthlyCharges", "TotalCharges"]},
        "blank_total_charges": int(total_blank.sum()),
        "blank_total_charges_at_zero_tenure": int((total_blank & df.tenure.eq(0)).sum()),
        "blank_total_charges_at_nonzero_tenure": int((total_blank & df.tenure.ne(0)).sum()),
        "zero_tenure_customers": int(df.tenure.eq(0).sum()),
        "imputed_total_charges": int(total_blank.sum()),
        "imputation_policy": "Blank TotalCharges -> numeric 0.0 only when tenure = 0; original CSV preserved byte-for-byte; TotalChargesWasBlank flags imputed rows.",
        "service_consistency_failures": service_inconsistencies,
        "raw_numeric_summary": {c: _numeric_summary(_numeric(raw[c])) for c in ["tenure", "MonthlyCharges", "TotalCharges"]},
        "cleaned_numeric_summary": {c: _numeric_summary(df[c]) for c in ["tenure", "MonthlyCharges", "TotalCharges"]},
        "monthly_charge_quartiles": {"q1": float(q1), "median": float(median), "q3": float(q3)},
        "monthly_charge_q3_ties": int(df.MonthlyCharges.eq(q3).sum()),
        "high_monthly_rule": ">= full-dataset Q3; ties included; fixed threshold, not recomputed by dashboard filters",
        "rows_removed": 0, "rows_added": 0, "cleaned_rows": int(len(df)),
        "cleaned_columns": int(len(df.columns)), "cleaned_missing_values": int(df.isna().sum().sum()),
        "churn_values": {str(k): int(v) for k, v in df.Churn.value_counts().items()},
        "source_preserved": True,
    })
    if df.isna().any().any() or not df.customerID.is_unique:
        raise ValueError("Cleaned data has missing values or duplicate customer IDs.")
    if not (df.ChurnFlag + df.RetainedFlag).eq(1).all():
        raise ValueError("Each customer must have exactly one churn status.")
    if output_path is not None:
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_path, index=False, float_format="%.2f")
    return df, audit


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=RAW_PATH)
    parser.add_argument("--output", type=Path, default=CLEANED_PATH)
    parser.add_argument("--audit", type=Path, default=None)
    args = parser.parse_args()
    df, audit = clean_dataset(args.input, args.output)
    if args.audit:
        args.audit.parent.mkdir(parents=True, exist_ok=True)
        args.audit.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"rows": len(df), "columns": len(df.columns), "imputed_total_charges": audit["imputed_total_charges"], "rows_removed": audit["rows_removed"]}, indent=2))


if __name__ == "__main__":
    main()
