"""Exploratory data analysis and exportable descriptive statistics."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .churn_analysis import summarize
from .config import CATEGORICAL_DOMAINS, CLEANED_PATH


def numeric_summary(df: pd.DataFrame) -> pd.DataFrame:
    cols = ["tenure", "MonthlyCharges", "TotalCharges", "SeniorCitizen"]
    out = df[cols].describe(percentiles=[.25, .5, .75]).T.reset_index().rename(columns={"index": "Feature", "50%": "Median", "25%": "Q1", "75%": "Q3"})
    out = out.rename(columns={"count": "Count", "mean": "Mean", "std": "StdDev", "min": "Min", "max": "Max"})
    out["Missing"] = [int(df[c].isna().sum()) for c in cols]
    out["Unique"] = [int(df[c].nunique()) for c in cols]
    return out[["Feature", "Count", "Missing", "Unique", "Mean", "StdDev", "Min", "Q1", "Median", "Q3", "Max"]]


def categorical_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for col in CATEGORICAL_DOMAINS:
        sub = summarize(df, [col])
        for _, row in sub.iterrows():
            category = str(int(row[col])) if col == "SeniorCitizen" else str(row[col])
            rows.append({"Feature": col, "Category": category, "Customers": int(row.Customers), "Churned": int(row.Churned), "Retained": int(row.Retained), "ChurnRate": float(row.ChurnRate), "ChurnRatePct": float(row.ChurnRatePct), "RetentionRatePct": float(row.RetentionRatePct), "CustomerSharePct": float(row.CustomerSharePct)})
    return pd.DataFrame(rows)


def correlation_matrix(df: pd.DataFrame) -> pd.DataFrame:
    cols = ["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges", "ChurnFlag"]
    return df[cols].corr(method="pearson")


def churn_numeric_summary(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("Churn", sort=False)[["tenure", "MonthlyCharges", "TotalCharges"]].agg(["count", "mean", "median", "std", "min", "max"]).round(4)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=CLEANED_PATH)
    args = parser.parse_args()
    df = pd.read_csv(args.input)
    print(numeric_summary(df).to_string(index=False))
    print(categorical_summary(df).to_string(index=False))


if __name__ == "__main__":
    main()
