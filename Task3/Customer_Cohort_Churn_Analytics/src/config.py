"""Shared schema, ordering, and visual settings for the project."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "telco_customer_churn.csv"
CLEANED_PATH = ROOT / "data" / "cleaned_dataset.csv"
EXPECTED_SOURCE_SHA256 = "16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91"
VISUALS = ROOT / "visualizations"
REPORTS = ROOT / "reports"
TABLES = REPORTS / "tables"
POWERBI = ROOT / "powerbi"

EXPECTED_COLUMNS = [
    "customerID", "gender", "SeniorCitizen", "Partner", "Dependents", "tenure",
    "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
    "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
    "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod",
    "MonthlyCharges", "TotalCharges", "Churn",
]
CATEGORICAL_DOMAINS = {
    "gender": ["Female", "Male"],
    "SeniorCitizen": ["0", "1"],
    "Partner": ["No", "Yes"],
    "Dependents": ["No", "Yes"],
    "PhoneService": ["No", "Yes"],
    "MultipleLines": ["No", "Yes", "No phone service"],
    "InternetService": ["Fiber optic", "DSL", "No"],
    "OnlineSecurity": ["No", "Yes", "No internet service"],
    "OnlineBackup": ["No", "Yes", "No internet service"],
    "DeviceProtection": ["No", "Yes", "No internet service"],
    "TechSupport": ["No", "Yes", "No internet service"],
    "StreamingTV": ["No", "Yes", "No internet service"],
    "StreamingMovies": ["No", "Yes", "No internet service"],
    "Contract": ["Month-to-month", "One year", "Two year"],
    "PaperlessBilling": ["No", "Yes"],
    "PaymentMethod": ["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"],
    "Churn": ["No", "Yes"],
}
COHORTS = ["0–12 months", "13–24 months", "25–36 months", "37–48 months", "49–60 months", "61–72 months"]
COHORT_BOUNDS = [(0, 12), (13, 24), (25, 36), (37, 48), (49, 60), (61, 72)]
CONTRACT_ORDER = ["Month-to-month", "One year", "Two year"]
PAYMENT_ORDER = ["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"]
INTERNET_ORDER = ["Fiber optic", "DSL", "No"]
TECH_ORDER = ["No", "Yes", "No internet service"]
MONTHLY_BANDS = ["Q1 - Low", "Q2 - Lower-middle", "Q3 - Upper-middle", "Q4 - High"]
RISK_TIERS = ["0–1 flags", "2 flags", "3 flags", "4+ flags"]
RISK_DEFINITIONS = [
    {"SegmentKey": "FIBER", "Segment": "Fiber optic", "SegmentType": "Individual", "Definition": "InternetService = Fiber optic", "Priority": "P2", "SortOrder": 1},
    {"SegmentKey": "NO_SUPPORT", "Segment": "No Tech Support", "SegmentType": "Individual", "Definition": "TechSupport = No (explicit; excludes No internet service)", "Priority": "P2", "SortOrder": 2},
    {"SegmentKey": "MTM", "Segment": "Month-to-month", "SegmentType": "Individual", "Definition": "Contract = Month-to-month", "Priority": "P1", "SortOrder": 3},
    {"SegmentKey": "HIGH_MONTHLY", "Segment": "High monthly charges", "SegmentType": "Individual", "Definition": "MonthlyCharges >= full-dataset Q3 (ties included)", "Priority": "P3", "SortOrder": 4},
    {"SegmentKey": "SHORT", "Segment": "Short tenure (0–12)", "SegmentType": "Individual", "Definition": "tenure between 0 and 12 inclusive", "Priority": "P1", "SortOrder": 5},
    {"SegmentKey": "ECHECK", "Segment": "Electronic check", "SegmentType": "Individual", "Definition": "PaymentMethod = Electronic check", "Priority": "P1", "SortOrder": 6},
    {"SegmentKey": "MTM_ECHECK_SHORT", "Segment": "MTM + e-check + short tenure", "SegmentType": "Intersection", "Definition": "Month-to-month AND Electronic check AND tenure 0–12", "Priority": "P1", "SortOrder": 7},
    {"SegmentKey": "FIBER_NO_SUPPORT", "Segment": "Fiber optic + no Tech Support", "SegmentType": "Intersection", "Definition": "Fiber optic AND TechSupport = No", "Priority": "P1", "SortOrder": 8},
    {"SegmentKey": "FOUR_PLUS", "Segment": "4+ risk flags", "SegmentType": "Composite", "Definition": "At least four of the six individual flags", "Priority": "P1", "SortOrder": 9},
    {"SegmentKey": "FIBER_SHORT", "Segment": "Fiber optic + short tenure", "SegmentType": "Intersection", "Definition": "Fiber optic AND tenure 0–12", "Priority": "P1", "SortOrder": 10},
]
RISK_FLAG_COLUMNS = ["FiberOpticFlag", "NoTechSupportFlag", "MonthToMonthFlag", "HighMonthlyChargesFlag", "ShortTenureFlag", "ElectronicCheckFlag"]
COLORS = {
    "navy": "#0F172A", "teal": "#0F766E", "red": "#DC4C3F", "blue": "#2563EB",
    "amber": "#F59E0B", "gray": "#64748B", "light": "#E2E8F0", "background": "#F8FAFC",
    "white": "#FFFFFF", "pale_teal": "#DDF3EE", "pale_red": "#FDE8E5",
}
CHURN_COLORS = {"No": COLORS["teal"], "Yes": COLORS["red"]}
CHART_FILES = [
    "churn_distribution.png", "retention_distribution.png", "contract_analysis.png", "payment_analysis.png",
    "tenure_analysis.png", "cohort_churn.png", "monthly_charges_churn.png", "monthly_charge_bands.png",
    "internet_service_churn.png", "tech_support_churn.png", "cohort_retention_matrix.png",
    "cohort_internet_retention_heatmap.png", "churn_heatmap.png", "high_risk_analysis.png",
    "customer_demographics.png", "numerical_distributions.png", "service_distribution.png",
    "correlation_heatmap.png", "risk_flag_distribution.png", "interactive_churn.html", "interactive_cohort.html",
]
