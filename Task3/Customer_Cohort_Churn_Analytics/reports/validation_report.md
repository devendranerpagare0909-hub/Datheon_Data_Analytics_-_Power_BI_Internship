# Project validation report

**Status:** PASS

- Checks passed: 97/97
- PDF pages: 16
- Executed notebook code cells: 9
- Power BI Desktop: not executed in this Linux environment; PBIX intentionally absent.

## Checks

| Check | Result | Detail |
| --- | --- | --- |
| raw_file_exists | PASS |  |
| raw_sha256_preserved | PASS | 16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91 |
| raw_shape | PASS | (7043, 21) |
| raw_schema | PASS |  |
| cleaned_shape | PASS | (7043, 37) |
| customer_ids_preserved | PASS |  |
| customer_ids_unique | PASS |  |
| cleaned_no_missing | PASS |  |
| blank_total_charges_policy | PASS |  |
| raw_categorical_values_preserved | PASS |  |
| numeric_values_preserved | PASS |  |
| baseline_independent_reconciliation | PASS |  |
| cohort_reconciliation | PASS |  |
| cohort_0_12 | PASS |  |
| cohort_13_24 | PASS |  |
| cohort_25_36 | PASS |  |
| cohort_37_48 | PASS |  |
| cohort_49_60 | PASS |  |
| cohort_61_72 | PASS |  |
| matrix_reconciliation | PASS |  |
| risk_flag_reconciliation | PASS |  |
| risk_FIBER | PASS |  |
| risk_NO_SUPPORT | PASS |  |
| risk_MTM | PASS |  |
| risk_HIGH_MONTHLY | PASS |  |
| risk_SHORT | PASS |  |
| risk_ECHECK | PASS |  |
| risk_MTM_ECHECK_SHORT | PASS |  |
| risk_FIBER_NO_SUPPORT | PASS |  |
| risk_FOUR_PLUS | PASS |  |
| risk_FIBER_SHORT | PASS |  |
| monthly_q3_threshold | PASS |  |
| required_files | PASS |  |
| no_fake_pbix | PASS | PBIX intentionally absent; Desktop unavailable |
| all_visualizations_present | PASS |  |
| png_churn_distribution | PASS | 1406x911 |
| png_retention_distribution | PASS | 1694x1069 |
| png_contract_analysis | PASS | 1955x855 |
| png_payment_analysis | PASS | 1955x888 |
| png_tenure_analysis | PASS | 1947x952 |
| png_cohort_churn | PASS | 1768x911 |
| png_monthly_charges_churn | PASS | 1947x952 |
| png_monthly_charge_bands | PASS | 1768x911 |
| png_internet_service_churn | PASS | 1955x855 |
| png_tech_support_churn | PASS | 1955x888 |
| png_cohort_retention_matrix | PASS | 1593x1057 |
| png_cohort_internet_retention_heatmap | PASS | 1593x1058 |
| png_churn_heatmap | PASS | 1613x997 |
| png_high_risk_analysis | PASS | 2034x1127 |
| png_customer_demographics | PASS | 1926x1276 |
| png_numerical_distributions | PASS | 2297x931 |
| png_service_distribution | PASS | 1926x1249 |
| png_correlation_heatmap | PASS | 1410x1079 |
| png_risk_flag_distribution | PASS | 1947x931 |
| html_interactive_churn | PASS | Offline Plotly JS embedded |
| html_interactive_cohort | PASS | Offline Plotly JS embedded |
| pdf_readable | PASS | 16 pages; 14,760 extracted characters |
| pdf_key_values | PASS |  |
| pdf_pages_render | PASS | 16/16 rendered |
| notebook_valid | PASS |  |
| notebook_executed | PASS | 9 code cells executed |
| powerbi_fact_rows | PASS |  |
| powerbi_fact_flags | PASS |  |
| powerbi_relationship_DimContract | PASS |  |
| powerbi_relationship_DimPaymentMethod | PASS |  |
| powerbi_relationship_DimInternetService | PASS |  |
| powerbi_relationship_DimTechSupport | PASS |  |
| powerbi_relationship_DimTenureCohort | PASS |  |
| powerbi_relationship_DimMonthlyChargeBand | PASS |  |
| powerbi_relationship_DimGender | PASS |  |
| powerbi_relationship_DimSeniorCitizen | PASS |  |
| powerbi_relationship_DimChurn | PASS |  |
| powerbi_risk_dimension | PASS |  |
| powerbi_dax_complete | PASS |  |
| powerbi_query_DimContract | PASS |  |
| powerbi_query_DimPaymentMethod | PASS |  |
| powerbi_query_DimInternetService | PASS |  |
| powerbi_query_DimTechSupport | PASS |  |
| powerbi_query_DimTenureCohort | PASS |  |
| powerbi_query_DimMonthlyChargeBand | PASS |  |
| powerbi_query_DimGender | PASS |  |
| powerbi_query_DimSeniorCitizen | PASS |  |
| powerbi_query_DimChurn | PASS |  |
| powerbi_query_DimRiskSegment | PASS |  |
| powerbi_query_FactCustomers | PASS |  |
| powerbi_json_valid | PASS |  |
| powerbi_five_pages | PASS |  |
| powerbi_validation_values | PASS |  |
| excel_workbook | PASS |  |
| excel_matrix | PASS |  |
| recommendations_deliverable | PASS |  |
| application_source | PASS |  |
| application_six_sections | PASS |  |
| application_screenshots | PASS |  |
| browser_qa_report | PASS |  |
| readme_complete | PASS |  |
| audit_complete | PASS |  |

## Reproduce

```bash
python -m src.run_analysis
python -m src.validate_project
python -m pytest -q
```

Power Query and DAX were structurally checked; native Power BI execution and filter testing remain to be completed in Power BI Desktop.