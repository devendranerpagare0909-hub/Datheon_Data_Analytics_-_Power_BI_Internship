"""Generate honest, reproducible Power BI preparation files (no fake PBIX)."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import COHORTS, CONTRACT_ORDER, INTERNET_ORDER, MONTHLY_BANDS, PAYMENT_ORDER, POWERBI, RISK_DEFINITIONS, TECH_ORDER

DIMS = [
    ("DimContract", "ContractKey", "Contract", CONTRACT_ORDER),
    ("DimPaymentMethod", "PaymentMethodKey", "PaymentMethod", PAYMENT_ORDER),
    ("DimInternetService", "InternetServiceKey", "InternetService", INTERNET_ORDER),
    ("DimTechSupport", "TechSupportKey", "TechSupport", TECH_ORDER),
    ("DimTenureCohort", "TenureCohortKey", "TenureCohort", COHORTS),
    ("DimMonthlyChargeBand", "MonthlyChargeBandKey", "MonthlyChargeBand", MONTHLY_BANDS),
    ("DimGender", "GenderKey", "gender", ["Female", "Male"]),
]
FACT_COLUMNS = [
    "CustomerID", "ContractKey", "PaymentMethodKey", "InternetServiceKey", "TechSupportKey", "TenureCohortKey", "MonthlyChargeBandKey", "GenderKey", "SeniorCitizenKey", "ChurnKey",
    "tenure", "MonthlyCharges", "TotalCharges", "TotalChargesWasBlank", "ChurnFlag", "RetainedFlag", "FiberOpticFlag", "NoTechSupportFlag", "MonthToMonthFlag", "HighMonthlyChargesFlag", "ShortTenureFlag", "ElectronicCheckFlag", "RiskFlagCount", "RiskTier", "RiskTierOrder",
    "Partner", "Dependents", "PhoneService", "MultipleLines", "OnlineSecurity", "OnlineBackup", "DeviceProtection", "StreamingTV", "StreamingMovies", "PaperlessBilling",
]
INTEGER_FACT = {"ContractKey", "PaymentMethodKey", "InternetServiceKey", "TechSupportKey", "TenureCohortKey", "MonthlyChargeBandKey", "GenderKey", "SeniorCitizenKey", "ChurnKey", "tenure", "TotalChargesWasBlank", "ChurnFlag", "RetainedFlag", "FiberOpticFlag", "NoTechSupportFlag", "MonthToMonthFlag", "HighMonthlyChargesFlag", "ShortTenureFlag", "ElectronicCheckFlag", "RiskFlagCount", "RiskTierOrder"}
DECIMAL_FACT = {"MonthlyCharges", "TotalCharges"}


def _dim(table: str, key: str, field: str, values: list) -> pd.DataFrame:
    return pd.DataFrame({key: range(1, len(values)+1), field: values, "SortOrder": range(1, len(values)+1)})


def build_model_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    tables = {}
    fact = df.copy().rename(columns={"customerID":"CustomerID"})
    for table, key, field, values in DIMS:
        dim = _dim(table, key, field, values)
        if table == "DimTenureCohort":
            dim["TenureMin"] = [0,13,25,37,49,61]
            dim["TenureMax"] = [12,24,36,48,60,72]
        if table == "DimMonthlyChargeBand":
            q1, median, q3 = df.MonthlyCharges.quantile([.25,.5,.75])
            dim["Definition"] = [f"MonthlyCharges <= {q1:.2f}", f"{q1:.2f} < MonthlyCharges <= {median:.2f}", f"{median:.2f} < MonthlyCharges < {q3:.2f}", f"MonthlyCharges >= {q3:.2f} (ties included)"]
        tables[table] = dim
        fact[key] = fact[field].map(dict(zip(dim[field], dim[key]))).astype("int64")
    tables["DimSeniorCitizen"] = pd.DataFrame({"SeniorCitizenKey":[0,1], "SeniorCitizen":["No", "Yes"], "SortOrder":[1,2]})
    tables["DimChurn"] = pd.DataFrame({"ChurnKey":[0,1], "ChurnStatus":["Retained", "Churned"], "Churn":["No", "Yes"], "SortOrder":[1,2]})
    tables["DimRiskSegment"] = pd.DataFrame(RISK_DEFINITIONS)
    fact["SeniorCitizenKey"] = fact.SeniorCitizen.astype("int64")
    fact["ChurnKey"] = fact.ChurnFlag.astype("int64")
    fact = fact[FACT_COLUMNS]
    if fact.isna().any().any():
        raise ValueError("Power BI fact table contains nulls; check dimension mappings.")
    tables["FactCustomers"] = fact
    return tables


def _m_type(column: str, table: str) -> str:
    if table == "FactCustomers":
        if column in INTEGER_FACT: return "Int64.Type"
        if column in DECIMAL_FACT: return "type number"
    if column.endswith("Key") or column in {"SortOrder", "TenureMin", "TenureMax"}:
        return "Int64.Type" if column != "SegmentKey" else "type text"
    return "type text"


def power_query(table: str, frame: pd.DataFrame) -> str:
    columns = frame.columns.tolist()
    types = ",\n        ".join(f'{{"{c}", {_m_type(c, table)}}}' for c in columns)
    return f'''// {table}: create a blank query with this name in Power BI Desktop.
// Create a Text parameter named DataFolder pointing to this project's powerbi/data folder.
let
    Source = Csv.Document(File.Contents(DataFolder & "\\{table}.csv"), [Delimiter=",", Columns={len(columns)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{
        {types}
    }}, "en-US")
in
    Typed
'''


def _segment_switch(measure: str) -> str:
    filters = {
        "FIBER": "FactCustomers[FiberOpticFlag] = 1", "NO_SUPPORT": "FactCustomers[NoTechSupportFlag] = 1",
        "MTM": "FactCustomers[MonthToMonthFlag] = 1", "HIGH_MONTHLY": "FactCustomers[HighMonthlyChargesFlag] = 1",
        "SHORT": "FactCustomers[ShortTenureFlag] = 1", "ECHECK": "FactCustomers[ElectronicCheckFlag] = 1",
        "MTM_ECHECK_SHORT": "FactCustomers[MonthToMonthFlag] = 1, FactCustomers[ElectronicCheckFlag] = 1, FactCustomers[ShortTenureFlag] = 1",
        "FIBER_NO_SUPPORT": "FactCustomers[FiberOpticFlag] = 1, FactCustomers[NoTechSupportFlag] = 1",
        "FOUR_PLUS": "FactCustomers[RiskFlagCount] >= 4", "FIBER_SHORT": "FactCustomers[FiberOpticFlag] = 1, FactCustomers[ShortTenureFlag] = 1",
    }
    cases = ",\n".join(f'    "{key}", CALCULATE([{measure}], {condition})' for key, condition in filters.items())
    return f'''VAR SegmentKey = SELECTEDVALUE(DimRiskSegment[SegmentKey])
RETURN
SWITCH(
    SegmentKey,
{cases},
    BLANK()
)'''


def dax_measures() -> dict[str, dict]:
    dims = ["DimContract", "DimPaymentMethod", "DimInternetService", "DimTechSupport", "DimTenureCohort", "DimMonthlyChargeBand", "DimGender", "DimSeniorCitizen", "DimChurn"]
    remove = ", ".join(f"REMOVEFILTERS({d})" for d in dims)
    return {
        "Total Customers": {"expression": "COUNTROWS(FactCustomers)", "format": "Whole number", "description": "One row per valid customer; all active filters are respected."},
        "Churned Customers": {"expression": "SUM(FactCustomers[ChurnFlag])", "format": "Whole number", "description": "Churn = Yes (flag 1)."},
        "Retained Customers": {"expression": "SUM(FactCustomers[RetainedFlag])", "format": "Whole number", "description": "Churn = No (flag 1)."},
        "Churn Rate": {"expression": "DIVIDE([Churned Customers], [Total Customers])", "format": "Percentage, 2 decimals", "description": "Returns 0–1; format as percent. Blank when denominator is zero."},
        "Retention Rate": {"expression": "DIVIDE([Retained Customers], [Total Customers])", "format": "Percentage, 2 decimals", "description": "Returns 0–1; format as percent."},
        "Customer ID Count": {"expression": "DISTINCTCOUNT(FactCustomers[CustomerID])", "format": "Whole number", "description": "Audit measure; must equal Total Customers in this dataset."},
        "Overall Baseline Churn Rate": {"expression": f"CALCULATE(\n    [Churn Rate],\n    {remove},\n    REMOVEFILTERS(FactCustomers)\n)", "format": "Percentage, 2 decimals", "description": "Global baseline; ignores all dimension and fact filters for comparison."},
        "Cohort Retention Rate": {"expression": "[Retention Rate]", "format": "Percentage, 2 decimals", "description": "Alias for matrix values; denominator is the current cohort/cell context."},
        "Average Monthly Charges": {"expression": "AVERAGE(FactCustomers[MonthlyCharges])", "format": "Decimal, 2 places", "description": "Current monthly charges; currency not specified in the source."},
        "Total Billed Charges": {"expression": "SUM(FactCustomers[TotalCharges])", "format": "Decimal, 2 places", "description": "Includes 11 zero-tenure imputations flagged in the fact table."},
        "Average Risk Flags": {"expression": "AVERAGE(FactCustomers[RiskFlagCount])", "format": "Decimal, 2 places", "description": "Descriptive flag count; not a predictive model."},
        "High Risk Customers (4+)": {"expression": "CALCULATE([Total Customers], FactCustomers[RiskFlagCount] >= 4)", "format": "Whole number", "description": "Unique customers with at least four of six flags."},
        "High Risk Churned (4+)": {"expression": "CALCULATE([Churned Customers], FactCustomers[RiskFlagCount] >= 4)", "format": "Whole number", "description": "Churned customers with at least four flags."},
        "High Risk Churn Rate (4+)": {"expression": "DIVIDE([High Risk Churned (4+)], [High Risk Customers (4+)])", "format": "Percentage, 2 decimals", "description": "Churn rate within the 4+ flag group."},
        "Segment Customers": {"expression": _segment_switch("Total Customers"), "format": "Whole number", "description": "Disconnected DimRiskSegment axis; respects common dimension filters."},
        "Segment Churned": {"expression": _segment_switch("Churned Customers"), "format": "Whole number", "description": "Disconnected DimRiskSegment axis; respects common dimension filters."},
        "Segment Retained": {"expression": _segment_switch("Retained Customers"), "format": "Whole number", "description": "Disconnected DimRiskSegment axis; respects common dimension filters."},
        "Segment Churn Rate": {"expression": "DIVIDE([Segment Churned], [Segment Customers])", "format": "Percentage, 2 decimals", "description": "Returns blank when no segment is selected by visual context."},
        "Segment Retention Rate": {"expression": "DIVIDE([Segment Retained], [Segment Customers])", "format": "Percentage, 2 decimals", "description": "Retention within the selected segment."},
        "Segment Lift vs Overall (pp)": {"expression": "IF(\n    ISBLANK([Segment Churn Rate]),\n    BLANK(),\n    ([Segment Churn Rate] - [Overall Baseline Churn Rate]) * 100\n)", "format": "Decimal, 2 places", "description": "Percentage-point difference vs global baseline; not a relative percent lift."},
    }


def _theme() -> dict:
    return {"name":"DATHON Retention | Corporate", "dataColors":["#0F766E","#DC4C3F","#2563EB","#F59E0B","#64748B","#0F172A"], "background":"#F8FAFC", "foreground":"#0F172A", "tableAccent":"#0F766E", "good":"#0F766E", "neutral":"#F59E0B", "bad":"#DC4C3F", "textClasses":{"callout":{"fontFace":"Segoe UI","fontSize":28,"color":"#0F172A"},"title":{"fontFace":"Segoe UI Semibold","fontSize":15,"color":"#0F172A"},"header":{"fontFace":"Segoe UI Semibold","fontSize":12,"color":"#0F172A"},"label":{"fontFace":"Segoe UI","fontSize":10,"color":"#334155"}}}


def dashboard_spec() -> dict:
    common = [
        {"field":"DimContract[Contract]", "style":"dropdown", "syncGroup":"Global filters"},
        {"field":"DimPaymentMethod[PaymentMethod]", "style":"dropdown", "syncGroup":"Global filters"},
        {"field":"DimTenureCohort[TenureCohort]", "style":"dropdown", "syncGroup":"Global filters"},
        {"field":"DimInternetService[InternetService]", "style":"dropdown", "syncGroup":"Global filters"},
    ]
    return {
        "canvas":{"width":1280,"height":720,"background":"#F8FAFC"}, "theme":"theme.json", "slicerSync":"Global filters", "slicers":common,
        "pages":[
            {"name":"1 - Customer Churn Overview", "position":1, "visuals":[
                {"id":"kpi-total","type":"card","fields":["[Total Customers]"],"position":[24,90,220,100]},
                {"id":"kpi-churned","type":"card","fields":["[Churned Customers]"],"position":[254,90,220,100]},
                {"id":"kpi-retained","type":"card","fields":["[Retained Customers]"],"position":[484,90,220,100]},
                {"id":"kpi-churn-rate","type":"card","fields":["[Churn Rate]"],"position":[714,90,220,100]},
                {"id":"kpi-retention-rate","type":"card","fields":["[Retention Rate]"],"position":[944,90,220,100]},
                {"id":"churn-donut","type":"donut","legend":"DimChurn[ChurnStatus]","values":["[Total Customers]"],"position":[24,210,430,360]},
                {"id":"contract-overview","type":"bar","axis":"DimContract[Contract]","values":["[Churn Rate]"],"position":[474,210,430,360]},
                {"id":"insights","type":"text","content":"Use the dataset-derived insights from reports/analysis_summary.json; do not hardcode an unvalidated claim.","position":[924,210,320,360]},
            ]},
            {"name":"2 - Customer Cohort Analysis", "position":2, "visuals":[
                {"id":"cohort-matrix","type":"matrix","rows":"DimTenureCohort[TenureCohort]","columns":"DimContract[Contract]","values":["[Cohort Retention Rate]"],"tooltips":["[Total Customers]","[Churned Customers]"],"conditionalFormatting":"0% red, 50% amber, 100% teal","position":[24,210,610,300]},
                {"id":"cohort-heatmap","type":"matrix","rows":"DimTenureCohort[TenureCohort]","columns":"DimInternetService[InternetService]","values":["[Cohort Retention Rate]"],"conditionalFormatting":"0% red, 50% amber, 100% teal","position":[654,210,590,300]},
                {"id":"cohort-churn","type":"bar","axis":"DimTenureCohort[TenureCohort]","values":["[Churn Rate]"],"position":[24,530,610,150]},
                {"id":"tenure-distribution","type":"histogram","axis":"FactCustomers[tenure]","values":["[Total Customers]"],"binSize":6,"position":[654,530,590,150]},
            ]},
            {"name":"3 - Contract & Payment Analysis", "position":3, "visuals":[
                {"id":"contract-rate","type":"bar","axis":"DimContract[Contract]","values":["[Churn Rate]"],"position":[24,210,590,220]},
                {"id":"payment-rate","type":"bar","axis":"DimPaymentMethod[PaymentMethod]","values":["[Churn Rate]"],"position":[634,210,610,220]},
                {"id":"contract-payment-heatmap","type":"matrix","rows":"DimContract[Contract]","columns":"DimPaymentMethod[PaymentMethod]","values":["[Churn Rate]"],"conditionalFormatting":"0% teal, 50% amber, 100% red","position":[24,450,760,230]},
                {"id":"contract-table","type":"table","columns":["DimContract[Contract]","[Total Customers]","[Churned Customers]","[Churn Rate]","[Retention Rate]"],"position":[804,450,440,230]},
            ]},
            {"name":"4 - High-Risk Customer Analysis", "position":4, "visuals":[
                {"id":"risk-kpi","type":"card","fields":["[High Risk Customers (4+)]"],"position":[24,90,290,100]},
                {"id":"risk-rate","type":"card","fields":["[High Risk Churn Rate (4+)]"],"position":[334,90,290,100]},
                {"id":"risk-comparison","type":"bar","axis":"DimRiskSegment[Segment]","values":["[Segment Churn Rate]"],"sort":"Churn rate descending","position":[24,210,610,450]},
                {"id":"risk-table","type":"table","columns":["DimRiskSegment[Segment]","[Segment Customers]","[Segment Churned]","[Segment Churn Rate]","[Segment Lift vs Overall (pp)]"],"position":[654,210,590,450]},
            ],"notes":"DimRiskSegment is disconnected. It is an axis, not a global slicer; segment measures respect common dimension filters."},
            {"name":"5 - Business Insights & Recommendations", "position":5, "visuals":[
                {"id":"insights-table","type":"table","source":"reports/tables/business_insights.csv","columns":["Priority","Finding","Evidence","Recommendation","Metric"],"position":[24,210,810,450]},
                {"id":"action-points","type":"text","content":"P1: early-tenure onboarding; contract migration; payment experience; fiber/support quality. P2: broad support follow-up. P3: charge-value review. Validate with controlled pilots.","position":[854,210,390,450]},
            ],"notes":"Insights are static analytical narrative, not customer-level facts. Do not imply they recalculate with slicers."},
        ],
        "visualizationLayer":{"scope":"Churn Visualization is a sixth section in the Dash application; in the five-page Power BI specification its charts are distributed across analytical pages.","cohort":"page 2","contractPayment":"page 3","monthlyCharges":"optional boxplot on page 4 using DimChurn[ChurnStatus] and FactCustomers[MonthlyCharges]","risk":"page 4"},
        "interaction":{"crossFiltering":"Keep charts interactive; edit interactions to avoid unwanted highlighting on KPI cards.","riskAxis":"DimRiskSegment is disconnected; do not relate it to FactCustomers.","slicerBehavior":"All common slicers sync across pages 1–4; page 5 narrative is explicitly static.","blankHandling":"Rates return blank for empty denominator; do not display 0% for no data."},
    }


def _validation_rows(analysis: dict) -> pd.DataFrame:
    rows = []
    def add(scope, label, n, churned, retained, rate):
        rows.append({"Scope":scope,"Label":label,"ExpectedCustomers":int(n),"ExpectedChurned":int(churned),"ExpectedRetained":int(retained),"ExpectedChurnRatePct":round(float(rate)*100,6),"ExpectedRetentionRatePct":round(float(retained)/int(n)*100,6) if n else None})
    k=analysis["kpis"]; add("Global","All customers",k["total_customers"],k["churned_customers"],k["retained_customers"],k["churn_rate"])
    for key,col in [("contract","Contract"),("payment","PaymentMethod"),("internet","InternetService"),("tech_support","TechSupport"),("cohort_summary","TenureCohort"),("monthly_charge_bands","MonthlyChargeBand")]:
        for _,r in analysis[key].iterrows(): add(key,str(r[col]),r.Customers,r.Churned,r.Retained,r.ChurnRate)
    for _,r in analysis["risk_segments"].iterrows(): add("Risk segment",str(r.Segment),r.Customers,r.Churned,r.Retained,r.ChurnRate)
    return pd.DataFrame(rows)


def generate_powerbi(df: pd.DataFrame, analysis: dict, path: Path = POWERBI) -> dict[str, pd.DataFrame]:
    path = Path(path); data = path / "data"; queries = path / "PowerQuery"
    data.mkdir(parents=True, exist_ok=True); queries.mkdir(parents=True, exist_ok=True)
    tables = build_model_tables(df)
    for name, frame in tables.items():
        frame.to_csv(data / f"{name}.csv", index=False, float_format="%.2f")
        (queries / f"{name}.pq").write_text(power_query(name, frame), encoding="utf-8")
    (path / "theme.json").write_text(json.dumps(_theme(), indent=2), encoding="utf-8")
    (path / "dashboard_spec.json").write_text(json.dumps(dashboard_spec(), indent=2, ensure_ascii=False), encoding="utf-8")
    relationships = []
    for name,key,field,values in DIMS:
        relationships.append({"from_table":name,"from_column":key,"to_table":"FactCustomers","to_column":key,"cardinality":"1:*","cross_filter_direction":"single","active":True})
    relationships += [
        {"from_table":"DimSeniorCitizen","from_column":"SeniorCitizenKey","to_table":"FactCustomers","to_column":"SeniorCitizenKey","cardinality":"1:*","cross_filter_direction":"single","active":True},
        {"from_table":"DimChurn","from_column":"ChurnKey","to_table":"FactCustomers","to_column":"ChurnKey","cardinality":"1:*","cross_filter_direction":"single","active":True},
    ]
    model = {"model_name":"Telco Customer Cohort & Churn", "fact_table":"FactCustomers", "fact_grain":"one row per customerID", "fact_rows":len(df), "relationships":relationships, "disconnected_tables":["DimRiskSegment"], "tables":{name:{"csv":f"data/{name}.csv","power_query":f"PowerQuery/{name}.pq","row_count":len(frame),"columns":list(frame.columns)} for name,frame in tables.items()}, "sort_by":{"DimContract[Contract]":"DimContract[SortOrder]","DimPaymentMethod[PaymentMethod]":"DimPaymentMethod[SortOrder]","DimInternetService[InternetService]":"DimInternetService[SortOrder]","DimTechSupport[TechSupport]":"DimTechSupport[SortOrder]","DimTenureCohort[TenureCohort]":"DimTenureCohort[SortOrder]","DimMonthlyChargeBand[MonthlyChargeBand]":"DimMonthlyChargeBand[SortOrder]","DimGender[gender]":"DimGender[SortOrder]","DimSeniorCitizen[SeniorCitizen]":"DimSeniorCitizen[SortOrder]","DimRiskSegment[Segment]":"DimRiskSegment[SortOrder]","DimChurn[ChurnStatus]":"DimChurn[SortOrder]"}, "measures":list(dax_measures()), "pbix_status":"Not generated: Power BI Desktop is unavailable in this Linux environment. These are preparation files, not a PBIX."}
    (path / "model.json").write_text(json.dumps(model, indent=2, ensure_ascii=False), encoding="utf-8")
    _validation_rows(analysis).to_csv(path / "validation_checks.csv", index=False)
    descriptions={"CustomerID":"Unique customer identifier (text); one row per customer", "tenure":"Current observed tenure in months (0–72)", "MonthlyCharges":"Current monthly charge amount; currency unspecified", "TotalCharges":"Numeric total charges; 11 zero-tenure blanks imputed to 0", "TotalChargesWasBlank":"1 if raw TotalCharges was blank and imputed to 0", "ChurnFlag":"1 if Churn = Yes", "RetainedFlag":"1 if Churn = No", "FiberOpticFlag":"1 if InternetService = Fiber optic", "NoTechSupportFlag":"1 if TechSupport = No; excludes No internet service", "MonthToMonthFlag":"1 if Contract = Month-to-month", "HighMonthlyChargesFlag":"1 if MonthlyCharges >= full-dataset Q3 (ties included)", "ShortTenureFlag":"1 if tenure 0–12 inclusive", "ElectronicCheckFlag":"1 if PaymentMethod = Electronic check", "RiskFlagCount":"Sum of six individual flags; not a predictive score", "RiskTier":"0–1, 2, 3 or 4+ flags", "RiskTierOrder":"Sort order for RiskTier", "SortOrder":"Explicit display sort order", "SegmentKey":"Disconnected risk-segment key used by DAX SWITCH", "Definition":"Segment or band definition", "Priority":"Analyst campaign priority, not model probability"}
    pd.DataFrame([{"Table":name,"Column":c,"Type":_m_type(c,name),"Description":descriptions.get(c,"Dimension key" if c.endswith("Key") else "Source attribute; see cleaned data schema")} for name,frame in tables.items() for c in frame.columns]).to_csv(path / "data_dictionary.csv", index=False)
    (queries / "README.md").write_text("# Power Query imports\n\n1. In Power BI Desktop, create a Text parameter named `DataFolder`. Set its current value to the absolute path of this project's `powerbi/data` folder.\n2. Create a blank query for each `.pq` file, naming it exactly after the file (for example `FactCustomers`).\n3. Paste the file contents into Advanced Editor and apply.\n4. Load all tables, then create relationships from `model.json`.\n\nThe scripts are UTF-8 CSV imports with explicit types. They are generated and structurally checked, but were not executed in Power BI Desktop because Desktop is unavailable in this environment.\n", encoding="utf-8")
    measures = dax_measures()
    md = ["# DAX measures — Customer Cohort & Churn Analytics", "", "Create each measure in `FactCustomers` (Modeling > New measure). DAX returns rates as 0–1; format them as percentages with 2 decimals. Do not multiply by 100 in the rate measures. The `Segment Lift vs Overall (pp)` measure is explicitly in percentage points.", "", "## Validation baseline", "", f"- Total Customers: {analysis['kpis']['total_customers']:,}", f"- Churned Customers: {analysis['kpis']['churned_customers']:,}", f"- Retained Customers: {analysis['kpis']['retained_customers']:,}", f"- Churn Rate: {analysis['kpis']['churn_rate_pct']:.2f}%", f"- Retention Rate: {analysis['kpis']['retention_rate_pct']:.2f}%", "", "## Measures", ""]
    for name, meta in measures.items():
        md += [f"### {name}", "", meta["description"], "", f"**Format:** {meta['format']}", "", "```dax", f"{name} =\n{meta['expression']}", "```", ""]
    md += ["## Segment logic", "", "`DimRiskSegment` is disconnected. Use its `Segment` field as a chart axis, not as a global slicer. The segment measures switch on `SELECTEDVALUE(DimRiskSegment[SegmentKey])`, and each branch applies flags to the fact table while preserving the active dimension filters. No segment selection means blank; this is intentional for totals. Individual flags overlap; never sum their customer counts. The 4+ flag group is unique and non-overlapping at the customer level.", "", "## Power BI status", "", "Power BI Desktop is not available in this Linux environment. DAX syntax and model artifacts were prepared and structurally checked, but were not executed in Desktop. Validate all values with `validation_checks.csv` after import."]
    (path / "dax_measures.md").write_text("\n".join(md), encoding="utf-8")
    return tables
