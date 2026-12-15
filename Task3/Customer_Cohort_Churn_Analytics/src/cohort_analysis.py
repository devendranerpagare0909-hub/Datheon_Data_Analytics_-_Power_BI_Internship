"""Tenure-vintage cohort analysis; no acquisition dates or monthly snapshots."""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from .churn_analysis import summarize
from .config import CLEANED_PATH, COHORTS, CONTRACT_ORDER, INTERNET_ORDER


def cohort_summary(df: pd.DataFrame) -> pd.DataFrame:
    result = summarize(df, ["TenureCohort"], COHORTS)
    result.insert(1, "TenureCohortOrder", result.TenureCohort.map({v:i for i,v in enumerate(COHORTS,1)}).astype("int64"))
    return result


def cohort_matrix(df: pd.DataFrame, column: str, order: list[str]) -> pd.DataFrame:
    result = summarize(df, ["TenureCohort", column])
    result["TenureCohort"] = pd.Categorical(result.TenureCohort, categories=COHORTS, ordered=True)
    result[column] = pd.Categorical(result[column], categories=order, ordered=True)
    result = result.sort_values(["TenureCohort", column]).reset_index(drop=True)
    result["TenureCohort"] = result.TenureCohort.astype(str)
    result[column] = result[column].astype(str)
    return result


def retention_pivot(matrix: pd.DataFrame, column: str, order: list[str], overall: pd.DataFrame | None = None, overall_label: str = "All") -> tuple[pd.DataFrame, pd.DataFrame]:
    rate = matrix.pivot(index="TenureCohort", columns=column, values="RetentionRatePct").reindex(index=COHORTS, columns=order)
    count = matrix.pivot(index="TenureCohort", columns=column, values="Customers").reindex(index=COHORTS, columns=order)
    if overall is not None:
        indexed = overall.set_index("TenureCohort")
        rate[overall_label] = indexed.RetentionRatePct.reindex(COHORTS)
        count[overall_label] = indexed.Customers.reindex(COHORTS)
    return rate, count


def tenure_distribution(df: pd.DataFrame) -> pd.DataFrame:
    return summarize(df, ["tenure"]).sort_values("tenure").reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=CLEANED_PATH)
    args = parser.parse_args()
    df = pd.read_csv(args.input)
    print(cohort_summary(df).to_string(index=False))


if __name__ == "__main__":
    main()
