"""Automated tests for the DATHON Task 3 project."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.churn_analysis import baseline_kpis, risk_mask, risk_segments
from src.cohort_analysis import cohort_summary
from src.config import CLEANED_PATH, EXPECTED_SOURCE_SHA256, RAW_PATH, ROOT
from src.data_cleaning import clean_dataset, file_sha256
from src.powerbi import build_model_tables, dashboard_spec
from src.run_analysis import build_analysis


@pytest.fixture(scope="module")
def data():
    return clean_dataset(RAW_PATH, output_path=None)


@pytest.fixture(scope="module")
def analysis(data):
    return build_analysis(data[0])


def test_source_integrity(data):
    assert file_sha256(RAW_PATH) == EXPECTED_SOURCE_SHA256
    assert data[1]["shape"] == [7043,21]
    assert data[1]["duplicate_rows"] == 0
    assert data[1]["duplicate_customer_ids"] == 0


def test_cleaning_policy(data):
    df,audit=data
    assert len(df)==7043
    assert df.customerID.is_unique
    assert df.isna().sum().sum()==0
    assert audit["blank_total_charges"]==11
    assert df.TotalChargesWasBlank.sum()==11
    assert df.loc[df.TotalChargesWasBlank.eq(1),"tenure"].eq(0).all()
    assert df.loc[df.TotalChargesWasBlank.eq(1),"TotalCharges"].eq(0).all()
    assert audit["rows_removed"]==0


def test_baseline(data):
    k=baseline_kpis(data[0])
    assert k["total_customers"]==7043
    assert k["churned_customers"]==1869
    assert k["retained_customers"]==5174
    assert k["churned_customers"]+k["retained_customers"]==k["total_customers"]
    assert np.isclose(k["churn_rate"]+k["retention_rate"],1)
    assert round(k["churn_rate_pct"],2)==26.54


def test_cohorts(data,analysis):
    cohort=analysis["cohort_summary"]
    assert cohort.Customers.sum()==7043
    assert cohort.Churned.sum()==1869
    assert cohort.iloc[0].Customers==2186
    assert cohort.iloc[0].Churned==1037
    assert round(cohort.iloc[0].ChurnRatePct,2)==47.44
    assert cohort.iloc[-1].Customers==1407
    assert cohort.iloc[-1].Churned==93
    assert np.allclose(cohort.ChurnRate+cohort.RetentionRate,1)


def test_contract_payment(analysis):
    c=analysis["contract"].set_index("Contract")
    p=analysis["payment"].set_index("PaymentMethod")
    assert c.loc["Month-to-month","Churned"]==1655
    assert round(c.loc["Month-to-month","ChurnRatePct"],2)==42.71
    assert c.loc["Two year","Churned"]==48
    assert round(c.loc["Two year","ChurnRatePct"],2)==2.83
    assert p.loc["Electronic check","Churned"]==1071
    assert round(p.loc["Electronic check","ChurnRatePct"],2)==45.29


def test_high_charge_definition(data):
    df=data[0]
    assert df.MonthlyCharges.quantile(.75)==89.85
    assert df.HighMonthlyChargesFlag.sum()==1771
    assert df.loc[df.MonthlyCharges.eq(89.85),"HighMonthlyChargesFlag"].eq(1).all()
    assert df.loc[df.MonthlyCharges.eq(89.85),"MonthlyChargeBand"].eq("Q4 - High").all()


def test_tech_support_excludes_no_internet(data):
    df=data[0]
    assert df.NoTechSupportFlag.sum()==3473
    assert not (df.NoTechSupportFlag.eq(1)&df.InternetService.eq("No")).any()
    assert df.loc[df.TechSupport.eq("No internet service"),"NoTechSupportFlag"].eq(0).all()


def test_risk_intersections(data,analysis):
    df=data[0]
    combo=risk_mask(df,"MTM_ECHECK_SHORT")
    assert combo.sum()==954
    assert df.loc[combo,"ChurnFlag"].sum()==602
    assert round(df.loc[combo,"ChurnFlag"].mean()*100,2)==63.10
    fiber_short=risk_mask(df,"FIBER_SHORT")
    assert fiber_short.sum()==923
    assert df.loc[fiber_short,"ChurnFlag"].sum()==645
    assert analysis["risk_segments"].loc[analysis["risk_segments"].SegmentKey.eq("FOUR_PLUS"),"Customers"].iloc[0]==2083


def test_powerbi_model(data):
    tables=build_model_tables(data[0])
    fact=tables["FactCustomers"]
    assert len(fact)==7043 and fact.CustomerID.is_unique
    assert fact.ChurnFlag.sum()==1869
    assert fact.RetainedFlag.sum()==5174
    for table,key in [("DimContract","ContractKey"),("DimPaymentMethod","PaymentMethodKey"),("DimInternetService","InternetServiceKey"),("DimTechSupport","TechSupportKey"),("DimTenureCohort","TenureCohortKey"),("DimMonthlyChargeBand","MonthlyChargeBandKey"),("DimGender","GenderKey"),("DimSeniorCitizen","SeniorCitizenKey"),("DimChurn","ChurnKey")]:
        assert tables[table][key].is_unique
        assert set(fact[key]).issubset(set(tables[table][key]))


def test_powerbi_five_pages():
    spec=dashboard_spec()
    assert len(spec["pages"])==5
    assert spec["pages"][-1]["name"]=="5 - Business Insights & Recommendations"
    assert "sixth section" in spec["visualizationLayer"]["scope"]


def test_required_artifacts():
    required=["README.md","requirements.txt",".gitignore","data/cleaned_dataset.csv","reports/Customer_Churn_Analysis_Report.pdf","reports/Customer_Churn_Analysis.xlsx","reports/Strategic_Customer_Retention_Recommendations.md","visualizations/cohort_retention_matrix.png","visualizations/churn_heatmap.png","visualizations/contract_analysis.png","visualizations/payment_analysis.png","visualizations/high_risk_analysis.png","notebooks/customer_churn_analysis.ipynb","powerbi/dax_measures.md","powerbi/documentation.md","powerbi/model.json","powerbi/theme.json","app/app.py","app/charts.py"]
    assert all((ROOT/p).exists() and (ROOT/p).stat().st_size>0 for p in required)
    assert not (ROOT/"powerbi/dashboard.pbix").exists()
