# Power BI implementation documentation

## Status

A genuine `dashboard.pbix` is **not included**. Power BI Desktop is unavailable in this Linux environment. The files in this folder are real preparation artifacts, not screenshots or mockups.

## Import and model

1. Open Power BI Desktop on Windows and create a blank report.
2. Create a Text parameter named `DataFolder` pointing to this project's `powerbi/data` folder.
3. Create a blank query for each `.pq` file in `PowerQuery/`, name it after the file and paste its contents into Advanced Editor.
4. Load the fact and dimension tables. `FactCustomers` has 7,043 rows, one per `CustomerID`.
5. Create the one-to-many, single-direction relationships listed in `model.json`.
6. Keep `DimRiskSegment` disconnected; its segment measures use `SELECTEDVALUE` and fact flag filters.
7. Apply `theme.json` and the sort-by columns in `model.json`.

## DAX

Create each measure from `dax_measures.md` in `FactCustomers`. Rates return 0–1 and should be formatted as percentages with 2 decimals. The global baseline is 26.54%; retention is 73.46%.

## Five Power BI dashboard pages

1. **Customer Churn Overview:** KPI cards, churn donut, contract overview, data-quality note.
2. **Customer Cohort Analysis:** cohort × contract retention matrix, cohort × internet heatmap, cohort churn and tenure distribution.
3. **Contract and Payment Analysis:** contract and payment churn bars, comparison tables and cross heatmap.
4. **High-Risk Customer Analysis:** disconnected risk-segment axis, segment counts/rates and lift versus global baseline.
5. **Business Insights and Recommendations:** static evidence-linked narrative and action plan.

The separate sixth **Churn Visualization** section belongs to the Dash application. In Power BI, its cohort, contract/payment and risk charts are distributed across pages 2–4; an optional monthly-charge box plot can be added to page 4. Use `dashboard_spec.json` for field mappings and visual layout. Sync Contract, PaymentMethod, TenureCohort and InternetService slicers across analytical pages 1–4. The insights narrative on page 5 is explicitly full-dataset and static.

## Validation

- Global: 7,043 customers; 1,869 churned; 5,174 retained.
- Month-to-month: 3,875 customers; 1,655 churned; 42.71% churn.
- Electronic check: 2,365 customers; 1,071 churned; 45.29% churn.
- 0–12 months: 2,186 customers; 1,037 churned; 47.44% churn.
- Reconcile all values with `validation_checks.csv` after import.

## Remaining Desktop steps

Build the five pages, validate slicer and cross-filter behavior in Power BI Desktop, then save as `powerbi/dashboard.pbix`. The Power Query and DAX artifacts were structurally checked in Python but were not executed in Desktop.
