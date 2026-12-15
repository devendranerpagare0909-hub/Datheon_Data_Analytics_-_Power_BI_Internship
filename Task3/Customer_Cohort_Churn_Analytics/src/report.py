"""Generate the professional PDF report from the actual analysis outputs."""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib.font_manager as fm
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.comments import Comment
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.table import Table as ExcelTable, TableStyleInfo

from .config import COLORS, REPORTS, VISUALS


def _fonts() -> tuple[str,str]:
    try:
        regular = fm.findfont(fm.FontProperties(family="DejaVu Sans", weight="normal"))
        bold = fm.findfont(fm.FontProperties(family="DejaVu Sans", weight="bold"))
        pdfmetrics.registerFont(TTFont("DATHON", regular))
        pdfmetrics.registerFont(TTFont("DATHON-Bold", bold))
        pdfmetrics.registerFontFamily("DATHON", normal="DATHON", bold="DATHON-Bold", italic="DATHON", boldItalic="DATHON-Bold")
        return "DATHON", "DATHON-Bold"
    except Exception:
        return "Helvetica", "Helvetica-Bold"


def _styles():
    regular,bold = _fonts()
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title", parent=base["Title"], fontName=bold, fontSize=29, leading=34, textColor=colors.HexColor(COLORS["navy"]), spaceAfter=14),
        "subtitle": ParagraphStyle("subtitle", parent=base["Normal"], fontName=regular, fontSize=13, leading=18, textColor=colors.HexColor(COLORS["gray"]), spaceAfter=14),
        "h1": ParagraphStyle("h1", parent=base["Heading1"], fontName=bold, fontSize=21, leading=26, textColor=colors.HexColor(COLORS["navy"]), spaceAfter=12),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName=bold, fontSize=13, leading=17, textColor=colors.HexColor(COLORS["teal"]), spaceBefore=8, spaceAfter=6),
        "body": ParagraphStyle("body", parent=base["Normal"], fontName=regular, fontSize=9.6, leading=14, textColor=colors.HexColor(COLORS["navy"]), spaceAfter=7),
        "small": ParagraphStyle("small", parent=base["Normal"], fontName=regular, fontSize=8, leading=11, textColor=colors.HexColor(COLORS["gray"]), spaceAfter=5),
        "cell": ParagraphStyle("cell", parent=base["Normal"], fontName=regular, fontSize=8.1, leading=11, textColor=colors.HexColor(COLORS["navy"])),
        "cell_bold": ParagraphStyle("cell_bold", parent=base["Normal"], fontName=bold, fontSize=8.1, leading=11, textColor=colors.HexColor(COLORS["navy"])),
        "header": ParagraphStyle("header", parent=base["Normal"], fontName=bold, fontSize=8.3, leading=11, textColor=colors.white),
        "kpi": ParagraphStyle("kpi", parent=base["Normal"], fontName=bold, fontSize=19, leading=23, textColor=colors.HexColor(COLORS["navy"]), alignment=TA_CENTER),
        "kpi_label": ParagraphStyle("kpi_label", parent=base["Normal"], fontName=regular, fontSize=8, leading=11, textColor=colors.HexColor(COLORS["gray"]), alignment=TA_CENTER),
    }


def _p(text: str, style: str, styles: dict) -> Paragraph:
    return Paragraph(str(text), styles[style])


def _table(headers: list[str], rows: list[list], widths: list[float], styles: dict, numeric_cols: list[int] | None = None) -> Table:
    data = [[_p(escape(h), "header", styles) for h in headers]]
    for row in rows:
        data.append([_p(escape(str(v)), "cell", styles) for v in row])
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    commands = [
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor(COLORS["navy"])),
        ("VALIGN", (0,0), (-1,-1), "TOP"), ("LEFTPADDING", (0,0), (-1,-1), 7), ("RIGHTPADDING", (0,0), (-1,-1), 7),
        ("TOPPADDING", (0,0), (-1,-1), 6), ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LINEBELOW", (0,0), (-1,0), .6, colors.HexColor(COLORS["navy"])),
        ("GRID", (0,0), (-1,-1), .25, colors.HexColor(COLORS["light"])),
    ]
    for i in range(1,len(data)):
        if i % 2 == 1: commands.append(("BACKGROUND", (0,i), (-1,i), colors.HexColor("#F8FAFC")))
    for c in numeric_cols or []: commands.append(("ALIGN", (c,1), (c,-1), "RIGHT"))
    t.setStyle(TableStyle(commands))
    return t


def _chart(name: str, visuals: Path, width: float = 500, max_height: float = 280) -> Image:
    path = visuals / name
    with PILImage.open(path) as im:
        w,h = im.size
    ratio = w/h
    if width/ratio > max_height: width = max_height*ratio
    return Image(str(path), width=width, height=width/ratio)


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor(COLORS["light"]))
    canvas.line(42, 42, 570, 42)
    canvas.setFillColor(colors.HexColor(COLORS["gray"]))
    canvas.setFont("DATHON", 7.5)
    canvas.drawString(42, 28, "DATHON Internship • Task 3 | Uploaded dataset only")
    canvas.drawRightString(570, 28, f"Page {doc.page}")
    canvas.restoreState()


def _kpi_cards(k: dict, styles: dict) -> Table:
    items = [("Total customers", f"{k['total_customers']:,}"), ("Churned", f"{k['churned_customers']:,}"), ("Retained", f"{k['retained_customers']:,}"), ("Churn rate", f"{k['churn_rate_pct']:.2f}%"), ("Retention rate", f"{k['retention_rate_pct']:.2f}%")]
    data = [[_p(label,"kpi_label",styles) for label,_ in items], [_p(value,"kpi",styles) for _,value in items]]
    t = Table(data, colWidths=[105.6]*5, hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#EFF6FF")),("BOX",(0,0),(-1,-1),.6,colors.HexColor(COLORS["light"])),("INNERGRID",(0,0),(-1,-1),.4,colors.white),("TOPPADDING",(0,0),(-1,-1),8),("BOTTOMPADDING",(0,0),(-1,-1),8)]))
    return t


def build_report(analysis: dict, audit: dict, output: Path = REPORTS / "Customer_Churn_Analysis_Report.pdf", visuals: Path = VISUALS) -> Path:
    output = Path(output); output.parent.mkdir(parents=True, exist_ok=True)
    styles = _styles(); k = analysis["kpis"]; story=[]
    def p(text, style="body"): return _p(text, style, styles)
    def heading(text): story.append(p(text,"h1"))
    def sub(text): story.append(p(text,"h2"))
    def body(text): story.append(p(text))
    def gap(n=8): story.append(Spacer(1,n))
    def page(): story.append(PageBreak())
    def chart(name,width=500,max_height=280): story.append(_chart(name,visuals,width,max_height)); gap(4)

    # 1. Cover and executive summary
    story.append(Spacer(1,25)); story.append(p("CUSTOMER COHORT &<br/>CHURN ANALYTICS", "title"))
    story.append(p("DATHON Internship • Task 3<br/>Industry-level telecom retention analysis", "subtitle"))
    story.append(_kpi_cards(k,styles)); gap(18)
    sub("Executive summary")
    body(f"The uploaded IBM Telco dataset contains <b>{k['total_customers']:,} valid customers</b>. {k['churned_customers']:,} are labeled churned ({k['churn_rate_pct']:.2f}%) and {k['retained_customers']:,} retained ({k['retention_rate_pct']:.2f}%). These are snapshot proportions, not monthly or annual churn rates.")
    for insight in [analysis["insights"][1], analysis["insights"][2], analysis["insights"][3], analysis["insights"][6]]:
        body(f"<b>{escape(insight['title'])}.</b> {escape(insight['evidence'])}")
    sub("Scope and integrity")
    body("Only the uploaded CSV was used. The original file is preserved byte-for-byte; no synthetic customer records, acquisition dates, or historical retention snapshots were created. The report and Python outputs are reproducible. Power BI preparation files are supplied; a genuine .pbix was not generated because Power BI Desktop is unavailable in this Linux environment.")
    body("Prepared for internship evaluation and public GitHub submission. Dataset observation date is not provided; no date-based trend or survival claim is made.",)
    page()

    # 2. Objectives and dataset
    heading("1. Project objectives & dataset description")
    body("Understand retention, segment customers by vintage, contract, payment method and monthly charges, calculate baseline churn, identify high-risk groups, and translate observed associations into testable retention actions.")
    sub("Dataset inspection")
    rows = [["Source", "User-uploaded telco_customer_churn.csv (IBM Telco schema)"], ["Shape", f"{audit['shape'][0]:,} rows × {audit['shape'][1]} columns"], ["Customer ID", "customerID; 4 digits + hyphen + 5 uppercase letters; unique"], ["Target", "Churn = Yes / No (binary label)"], ["Tenure", "0–72 months; current/observed tenure, not historical snapshots"], ["Charges", "MonthlyCharges and TotalCharges; currency not specified in CSV"], ["Acquisition / dates", "None supplied; no dates are fabricated"]]
    story.append(_table(["Item","Verified finding"],rows,[120,408],styles)); gap(10)
    sub("Schema groups")
    schema = [["Identifier", "customerID"], ["Demographics", "gender, SeniorCitizen, Partner, Dependents"], ["Tenure & phone", "tenure, PhoneService, MultipleLines"], ["Internet & add-ons", "InternetService, OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies"], ["Contract & billing", "Contract, PaperlessBilling, PaymentMethod, MonthlyCharges, TotalCharges"], ["Outcome", "Churn"]]
    story.append(_table(["Group","Columns"],schema,[120,408],styles)); gap(8)
    body("Source SHA-256: <font size='7.5'>" + audit["source_sha256"] + "</font>")
    page()

    # 3. Cleaning
    heading("2. Data cleaning methodology & quality")
    quality = [["Duplicate rows", str(audit["duplicate_rows"])], ["Duplicate customer IDs", str(audit["duplicate_customer_ids"])], ["Invalid IDs", str(audit["invalid_customer_ids"])], ["Blank TotalCharges", str(audit["blank_total_charges"])], ["Blank TotalCharges at tenure 0", str(audit["blank_total_charges_at_zero_tenure"])], ["Nonnumeric nonblank TotalCharges", str(audit["numeric_invalid_counts"]["TotalCharges_nonblank"])], ["Rows removed / added", f"{audit['rows_removed']} / {audit['rows_added']}"], ["Cleaned missing values", str(audit["cleaned_missing_values"])], ["Service consistency failures", str(sum(audit["service_consistency_failures"].values()))]]
    story.append(_table(["Validation","Result"],quality,[300,228],styles)); gap(10)
    sub("Cleaning decisions")
    body("• Raw CSV is copied unchanged to <b>data/telco_customer_churn.csv</b>. The cleaned file is separate and retains all 7,043 customers.<br/>• <b>TotalCharges</b> was parsed numerically. All 11 blanks occur at tenure = 0 and Churn = No; they were imputed to 0.0 and flagged with <b>TotalChargesWasBlank = 1</b>. This is a documented zero-tenure assumption, not a fabricated customer record.<br/>• Numeric fields were validated as finite and nonnegative (MonthlyCharges must be positive); tenure is an integer 0–72.<br/>• Categorical domains and service dependencies were validated. 'No internet service' and 'No phone service' are valid categories, not missing values.<br/>• No duplicates were found; no rows were removed. The pipeline fails loudly rather than silently dropping duplicate IDs or invalid records.")
    sub("Reproducibility and auditability")
    body("The cleaning audit is exported to reports/data_quality.json. The cleaned file adds analytical flags and cohort labels; the original 21 columns remain traceable to the preserved source. The 11 imputations affect TotalCharges summaries only, not churn denominators.")
    page()

    # 4. EDA profiles
    heading("3. Exploratory data analysis — customer profile")
    chart("customer_demographics.png", 430, 260)
    chart("service_distribution.png", 430, 260)
    cat = analysis["categorical_summary"]
    female = cat.loc[cat.Feature.eq("gender") & cat.Category.eq("Female")].iloc[0]
    male = cat.loc[cat.Feature.eq("gender") & cat.Category.eq("Male")].iloc[0]
    senior = cat.loc[cat.Feature.eq("SeniorCitizen") & cat.Category.eq("1")].iloc[0]
    non_senior = cat.loc[cat.Feature.eq("SeniorCitizen") & cat.Category.eq("0")].iloc[0]
    body(f"Gender is nearly balanced: {int(female.Customers):,} female ({female.CustomerSharePct:.2f}%) and {int(male.Customers):,} male ({male.CustomerSharePct:.2f}%). Senior citizens are {int(senior.Customers):,} ({senior.CustomerSharePct:.2f}%) and show {senior.ChurnRatePct:.2f}% churn versus {non_senior.ChurnRatePct:.2f}% for non-seniors. These are descriptive associations, not causal evidence. 'No internet service' is a valid category, not missing data.")
    page()

    # 5. Numeric EDA
    heading("4. Exploratory data analysis — numeric features")
    chart("numerical_distributions.png", 510, 220)
    num = analysis["numeric_summary"]
    rows=[]
    for _,r in num.iterrows():
        if r.Feature == "SeniorCitizen": continue
        rows.append([r.Feature, f"{r.Mean:,.2f}", f"{r.Median:,.2f}", f"{r.Min:,.2f}", f"{r.Max:,.2f}"])
    story.append(_table(["Feature","Mean","Median","Min","Max"],rows,[135,95,95,95,108],styles,[1,2,3,4])); gap(8)
    chart("correlation_heatmap.png", 320, 220)
    corr = analysis["correlation"]
    body(f"Tenure and churn flag are negatively associated (r ≈ {corr.loc['tenure','ChurnFlag']:.2f}); monthly charges and churn flag are positively associated (r ≈ {corr.loc['MonthlyCharges','ChurnFlag']:.2f}). TotalCharges is strongly associated with tenure (r ≈ {corr.loc['tenure','TotalCharges']:.2f}), so it should not be interpreted as an independent causal driver. Pearson correlation is descriptive only.")
    page()

    # 6. Baseline
    heading("5. Baseline churn and retention")
    chart("churn_distribution.png", 430, 270)
    formulas = [["Total customers", f"{k['total_customers']:,} valid records"], ["Churned customers", f"{k['churned_customers']:,} where Churn = Yes"], ["Retained customers", f"{k['retained_customers']:,} where Churn = No"], ["Churn rate", f"{k['churned_customers']:,} / {k['total_customers']:,} × 100 = {k['churn_rate_pct']:.2f}%"], ["Retention rate", f"{k['retained_customers']:,} / {k['total_customers']:,} × 100 = {k['retention_rate_pct']:.2f}%"]]
    story.append(_table(["KPI / formula","Validated result"],formulas,[180,348],styles)); gap(8)
    body("Reconciliation: churned + retained = total customers; churn rate + retention rate = 100.00%. All calculations use the same denominator and exclude no valid customer. The dataset does not provide a date window, so this is not an annualized or monthly churn rate.")
    page()

    # 7. Cohorts
    heading("6. Customer cohort & retention analysis")
    body("Method: tenure-based vintage cohorts use current tenure bands 0–12, 13–24, 25–36, 37–48, 49–60 and 61–72 months. Cohort retention = customers with Churn = No in the band / all customers in the band. This is a stock snapshot comparison, not a survival curve or historical month-by-month retention record.")
    rows=[]
    for _,r in analysis["cohort_summary"].iterrows(): rows.append([r.TenureCohort,f"{int(r.Customers):,}",f"{int(r.Churned):,}",f"{int(r.Retained):,}",f"{r.ChurnRatePct:.2f}%",f"{r.RetentionRatePct:.2f}%"])
    story.append(_table(["Tenure cohort","Customers","Churned","Retained","Churn","Retention"],rows,[125,75,70,75,85,98],styles,[1,2,3,4,5])); gap(8)
    chart("cohort_retention_matrix.png", 500, 285)
    body("Retention rises across tenure bands in this snapshot. The 0–12 group has the highest churn; the 61–72 group has the lowest. Differences can reflect selection, survivorship and mix, not proof that tenure itself causes retention.")
    page()

    # 8. Tenure and internet cohort
    heading("7. Tenure behavior & retention heatmap")
    chart("tenure_analysis.png", 500, 245)
    chart("cohort_internet_retention_heatmap.png", 500, 270)
    body("The tenure distribution is concentrated at the beginning and end of the observed range. The cohort × internet matrix shows that fiber-optic customers have lower retention in early tenure bands than DSL or no-internet customers. Cell denominators are shown as n; do not compare raw counts as rates.")
    page()

    # 9. Contract
    heading("8. Contract analysis")
    chart("contract_analysis.png", 500, 250)
    rows=[]
    for _,r in analysis["contract"].iterrows(): rows.append([r.Contract,f"{int(r.Customers):,}",f"{int(r.Churned):,}",f"{r.ChurnRatePct:.2f}%",f"{r.RetentionRatePct:.2f}%",f"{r.ChurnSharePct:.2f}%"])
    story.append(_table(["Contract","Customers","Churned","Churn","Retention","Share of churn"],rows,[125,75,75,75,80,98],styles,[1,2,3,4,5])); gap(10)
    body(escape(analysis["insights"][2]["evidence"]))
    body("Recommendation: test transparent long-term contract incentives and renewal reminders for month-to-month customers. Contract type is associated with churn; this observational dataset does not establish that changing a contract alone will reduce churn.")
    page()

    # 10. Payment
    heading("9. Payment method analysis")
    chart("payment_analysis.png", 500, 250)
    rows=[]
    for _,r in analysis["payment"].iterrows(): rows.append([r.PaymentMethod,f"{int(r.Customers):,}",f"{int(r.Churned):,}",f"{r.ChurnRatePct:.2f}%",f"{r.RetentionRatePct:.2f}%"])
    story.append(_table(["Payment method","Customers","Churned","Churn","Retention"],rows,[180,80,75,95,98],styles,[1,2,3,4])); gap(10)
    body(escape(analysis["insights"][3]["evidence"]))
    body("Recommendation: audit failed-payment and billing journeys; offer opt-in autopay and clearer reminders. Electronic check may proxy for other customer characteristics, so test payment experience changes rather than asserting causation.")
    page()

    # 11. Internet and support
    heading("10. Internet service & Tech Support")
    chart("internet_service_churn.png", 500, 245)
    chart("tech_support_churn.png", 500, 245)
    body(escape(analysis["insights"][4]["evidence"]))
    body(escape(analysis["insights"][5]["evidence"]))
    page()

    # 12. Monthly charges
    heading("11. Monthly charges & value signals")
    chart("monthly_charges_churn.png", 500, 245)
    chart("monthly_charge_bands.png", 500, 245)
    q1, med, q3 = k["monthly_charges_q1"], k["monthly_charges_median"], k["monthly_charges_q3"]
    body(f"High monthly charges are defined as MonthlyCharges ≥ Q3 = {q3:.2f} (full-dataset threshold; ties included). Q1 = {q1:.2f}; median = {med:.2f}. The Q3 band is not the same as the Q3 threshold: Q3-band customers are above the median and below Q3; Q4 includes ties at Q3.")
    churn_num = analysis["churn_numeric_summary"]
    body(f"Median monthly charges are {churn_num.loc['Yes',('MonthlyCharges','median')]:.2f} for churned customers versus {churn_num.loc['No',('MonthlyCharges','median')]:.2f} for retained customers. The relationship is not strictly monotonic across quartiles. Review plan value and service experience rather than assuming price alone drives churn. Currency is not specified in the uploaded file.")
    page()

    # 13. High risk
    heading("12. High-risk customer segmentation")
    rows=[]
    for _,r in analysis["risk_segments"].iterrows(): rows.append([r.Segment,f"{int(r.Customers):,}",f"{int(r.Churned):,}",f"{r.ChurnRatePct:.2f}%",f"{r.LiftVsBaselinePp:+.2f} pp"])
    story.append(_table(["Segment (overlapping)","Customers","Churned","Churn","Lift vs baseline"],rows,[235,75,70,70,78],styles,[1,2,3,4])); gap(8)
    chart("high_risk_analysis.png", 500, 260)
    body("The six individual flags overlap. The 4+ group is unique at the customer level but overlaps the individual flags; intersections are also overlapping. Do not sum segment counts. Priorities are analyst recommendations, not model probabilities.")
    page()

    # 14. Heatmaps
    heading("13. Churn heatmap & risk concentration")
    chart("churn_heatmap.png", 500, 250)
    chart("risk_flag_distribution.png", 500, 245)
    body("The contract × payment heatmap shows where combinations differ from marginal rates. The risk-flag chart shows that observed churn rises with the number of flags, but it is not a validated predictive model. Use it for campaign prioritization and controlled testing only.")
    page()

    # 15. Recommendations
    heading("14. Strategic retention recommendations")
    rows=[]
    for insight in analysis["insights"]:
        if insight["id"] == "baseline": continue
        rows.append([insight["priority"], insight["title"], insight["recommendation"], insight["metric"]])
    story.append(_table(["Priority","Finding","Action","Measure"],rows,[55,125,230,118],styles)); gap(10)
    sub("Execution plan")
    body("1. <b>Week 1–2:</b> validate segment eligibility, deduplicate customer IDs, define holdout/control groups, and agree outreach caps.<br/>2. <b>Week 3–6:</b> run onboarding, contract, payment and support pilots in parallel with non-overlapping assignment rules.<br/>3. <b>Week 7–8:</b> compare churn, engagement, opt-outs and incentive margin vs control; scale only if lift is material and economics are acceptable.")
    body("No causal effect, revenue saving, or forecast is claimed. Every recommendation is tied to a measured association and should be tested before rollout.")
    page()

    # 16. Conclusion and handoff
    heading("15. Conclusion, validation & Power BI handoff")
    body(f"The project reconciles to {k['total_customers']:,} customers, {k['churned_customers']:,} churned and {k['retained_customers']:,} retained. Early tenure, month-to-month contracts, electronic check, fiber optic and explicit lack of Tech Support are the clearest observed risk signals. Tenure cohorts are valid snapshot comparisons; historical retention cannot be reconstructed from this file.")
    sub("Power BI status and remaining steps")
    body("A genuine <b>.pbix</b> was not generated: Power BI Desktop is unavailable in this Linux environment. No screenshot or mockup is presented as a PBIX. The project includes a star-schema CSV model, typed Power Query scripts, DAX measures, a corporate theme, a five-page dashboard specification, and validation checks.")
    body("To finish the native dashboard: open Power BI Desktop on Windows; set the DataFolder parameter to powerbi/data; import the .pq scripts; create relationships from model.json; add DAX measures; build the five pages from dashboard_spec.json; validate against validation_checks.csv; save as powerbi/dashboard.pbix.")
    sub("Validation performed")
    body("Python validation checks include source hash preservation, row/ID integrity, KPI reconciliation, cohort and dimension sums, risk-flag consistency, PNG readability, offline Plotly HTML, notebook execution, PDF text extraction, and Power BI model referential integrity. Power BI Desktop execution and visual/filter testing remain to be completed in Desktop.")
    sub("Deliverables")
    body("Six-section Dash application; Python source and executed notebook; raw and cleaned CSVs; 19 static charts and 2 offline interactive charts; analytical tables; Excel workbook; this PDF; standalone strategic recommendations; Power BI preparation files; README; requirements; tests; and a GitHub-ready folder structure.")
    body("Conclusion: prioritize early-life engagement and targeted, testable interventions for overlapping high-risk groups; preserve analytical transparency and avoid causal overstatement.")

    doc = SimpleDocTemplate(str(output), pagesize=letter, rightMargin=42,leftMargin=42,topMargin=42,bottomMargin=55,title="Customer Churn Analysis Report",author="DATHON Internship • Task 3",subject="Customer cohort and churn analytics using the uploaded Telco CSV")
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return output


def build_excel_workbook(df, analysis: dict, audit: dict, output: Path = REPORTS / "Customer_Churn_Analysis.xlsx") -> Path:
    """Create an Excel workbook with validated values, a cohort matrix and native charts."""
    output = Path(output); output.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook(); wb.remove(wb.active)
    navy = "0F172A"; teal = "0F766E"; red = "DC4C3F"; light = "F1F5F9"

    def title(ws, text: str, end_col: int = 6):
        ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=end_col)
        cell=ws.cell(1,1,text); cell.font=Font(name="Aptos Display",size=20,bold=True,color="FFFFFF"); cell.fill=PatternFill("solid",fgColor=navy); cell.alignment=Alignment(vertical="center")
        ws.row_dimensions[1].height=34

    def sheet(name: str, text: str, headers: list[str], rows: list[list], percent_cols: list[int] | None = None, table_name: str | None = None):
        ws=wb.create_sheet(name); title(ws,text,len(headers)); ws.append([]); ws.append(headers)
        for row in rows: ws.append(row)
        for cell in ws[3]: cell.font=Font(bold=True,color="FFFFFF"); cell.fill=PatternFill("solid",fgColor=teal); cell.alignment=Alignment(vertical="center",wrap_text=True)
        ws.freeze_panes="A4"; ws.sheet_view.showGridLines=False; ws.auto_filter.ref=f"A3:{ws.cell(3,len(headers)).column_letter}{ws.max_row}"
        for row in ws.iter_rows(min_row=4):
            for cell in row:
                cell.alignment=Alignment(vertical="top",wrap_text=True)
                if cell.row % 2 == 0: cell.fill=PatternFill("solid",fgColor=light)
        for col in percent_cols or []:
            for row in range(4,ws.max_row+1): ws.cell(row,col).number_format="0.00%"
        for col in range(1,len(headers)+1): ws.column_dimensions[ws.cell(3,col).column_letter].width=22 if col>1 else 34
        if table_name:
            tab=ExcelTable(displayName=table_name,ref=f"A3:{ws.cell(3,len(headers)).column_letter}{ws.max_row}"); tab.tableStyleInfo=TableStyleInfo(name="TableStyleMedium2",showRowStripes=True,showColumnStripes=False); ws.add_table(tab)
        return ws

    k=analysis["kpis"]
    ws=wb.create_sheet("Overview"); title(ws,"DATHON Task 3 | Customer Cohort & Churn Analytics",4); ws.append([])
    ws.append(["KPI","Value","Definition","Scope"])
    overview_rows=[
        ["Total customers",k["total_customers"],"Valid unique customer records","Full dataset"],
        ["Churned customers",k["churned_customers"],"Churn = Yes","Full dataset"],
        ["Retained customers",k["retained_customers"],"Churn = No","Full dataset"],
        ["Churn rate",k["churn_rate"],"Churned / Total","Full dataset"],
        ["Retention rate",k["retention_rate"],"Retained / Total","Full dataset"],
        ["High monthly threshold",k["monthly_charges_q3"],"Full-dataset Q3; ties included","Fixed threshold"],
    ]
    for row in overview_rows: ws.append(row)
    for cell in ws[3]: cell.font=Font(bold=True,color="FFFFFF"); cell.fill=PatternFill("solid",fgColor=teal)
    ws["B7"].number_format="0.00%"; ws["B8"].number_format="0.00%"; ws["B9"].number_format="0.00"
    for col,width in {"A":28,"B":18,"C":48,"D":22}.items(): ws.column_dimensions[col].width=width
    ws.freeze_panes="A4"; ws.append([]); ws.append(["Methodology","Current tenure cohorts only; no acquisition dates or historical monthly snapshots."]); ws.append(["Cleaning",audit["imputation_policy"]]); ws.append(["Source SHA-256",audit["source_sha256"]]); ws.append(["Power BI","PBIX not generated in Linux; preparation files and instructions are supplied."])
    for row in range(11,15): ws.cell(row,2).alignment=Alignment(wrap_text=True); ws.row_dimensions[row].height=34

    # Cohort matrix: retention fractions with fixed 0–1 color scale and count comments.
    ws=wb.create_sheet("Cohort_Matrix"); title(ws,"Cohort retention matrix | tenure × contract",5); ws.append([]); ws.append(["Tenure cohort","Month-to-month","One year","Two year","All contracts"])
    matrix=analysis["cohort_retention_matrix"].set_index(["TenureCohort","Contract"]); cohort=analysis["cohort_summary"].set_index("TenureCohort")
    for i,label in enumerate(cohort.index,4):
        ws.cell(i,1,label)
        for j,contract in enumerate(["Month-to-month","One year","Two year"],2):
            if (label,contract) in matrix.index:
                r=matrix.loc[(label,contract)]; ws.cell(i,j,float(r.RetentionRate)); ws.cell(i,j).comment=Comment(f"n={int(r.Customers):,}; churned={int(r.Churned):,}","DATHON")
        ws.cell(i,5,float(cohort.loc[label,"RetentionRate"])); ws.cell(i,5).comment=Comment(f"n={int(cohort.loc[label,'Customers']):,}","DATHON")
    for row in ws.iter_rows(min_row=4,max_row=9,min_col=2,max_col=5):
        for cell in row: cell.number_format="0.00%"
    ws.conditional_formatting.add("B4:E9",ColorScaleRule(start_type="num",start_value=0,start_color="FDE8E5",mid_type="num",mid_value=.5,mid_color="FAD7A0",end_type="num",end_value=1,end_color="0F766E"))
    ws.freeze_panes="B4"; ws.column_dimensions["A"].width=24
    for c in ["B","C","D","E"]: ws.column_dimensions[c].width=22
    for cell in ws[3]: cell.font=Font(bold=True,color="FFFFFF"); cell.fill=PatternFill("solid",fgColor=teal)

    def rows(table, cols): return [[r[c] for c in cols] for _,r in table.iterrows()]
    cohort_cols=["TenureCohort","Customers","Churned","Retained","ChurnRate","RetentionRate"]
    sheet("Cohorts","Cohort summary",cohort_cols,rows(analysis["cohort_summary"],cohort_cols),[5,6],"CohortSummary")
    contract_cols=["Contract","Customers","Churned","Retained","ChurnRate","RetentionRate"]
    cws=sheet("Contracts","Contract analysis",contract_cols,rows(analysis["contract"],contract_cols),[5,6],"ContractSummary")
    payment_cols=["PaymentMethod","Customers","Churned","Retained","ChurnRate","RetentionRate"]
    pws=sheet("Payments","Payment method analysis",payment_cols,rows(analysis["payment"],payment_cols),[5,6],"PaymentSummary")
    for ws in [cws,pws]:
        chart=BarChart(); chart.title="Churn rate"; chart.y_axis.title="Churn rate"; chart.y_axis.numFmt="0%"; chart.height=8; chart.width=14
        chart.add_data(Reference(ws,min_col=5,min_row=3,max_row=ws.max_row),titles_from_data=True); chart.set_categories(Reference(ws,min_col=1,min_row=4,max_row=ws.max_row)); chart.legend=None; ws.add_chart(chart,"H3")
    risk_cols=["Segment","SegmentType","Customers","Churned","ChurnRate","LiftVsBaselinePp","Priority"]
    rws=sheet("High_Risk","High-risk segments (overlapping)",risk_cols,rows(analysis["risk_segments"],risk_cols),[5],"RiskSegments")
    for row in range(4,rws.max_row+1): rws.cell(row,6).number_format='+0.00" pp"'
    rec_rows=[[i["priority"],i["title"],i["evidence"],i["recommendation"],i["metric"]] for i in analysis["insights"]]
    rec_ws=sheet("Recommendations","Evidence-linked retention recommendations",["Priority","Finding","Evidence","Recommendation","Monitor"],rec_rows,table_name="Recommendations")
    for col,width in {"A":12,"B":36,"C":60,"D":65,"E":32}.items(): rec_ws.column_dimensions[col].width=width
    quality_rows=[["Raw rows",audit["shape"][0]],["Raw columns",audit["shape"][1]],["Duplicate rows",audit["duplicate_rows"]],["Duplicate customer IDs",audit["duplicate_customer_ids"]],["Blank TotalCharges",audit["blank_total_charges"]],["Imputed to zero",audit["imputed_total_charges"]],["Rows removed",audit["rows_removed"]],["Cleaned missing values",audit["cleaned_missing_values"]],["Source SHA-256",audit["source_sha256"]]]
    sheet("Data_Quality","Data quality audit",["Check","Result"],quality_rows,table_name="DataQuality")
    ws=wb.create_sheet("Cleaned_Data"); title(ws,"Cleaned customer data | 7,043 actual records",len(df.columns)); ws.append([]); ws.append(list(df.columns))
    for row in df.itertuples(index=False,name=None): ws.append([None if isinstance(v,float) and str(v)=="nan" else (v.item() if hasattr(v,"item") else v) for v in row])
    for cell in ws[3]: cell.font=Font(bold=True,color="FFFFFF"); cell.fill=PatternFill("solid",fgColor=teal)
    ws.freeze_panes="B4"; ws.auto_filter.ref=f"A3:{ws.cell(3,len(df.columns)).column_letter}{ws.max_row}"
    for col in range(1,len(df.columns)+1): ws.column_dimensions[ws.cell(3,col).column_letter].width=20
    tab=ExcelTable(displayName="CleanedData",ref=f"A3:{ws.cell(3,len(df.columns)).column_letter}{ws.max_row}"); tab.tableStyleInfo=TableStyleInfo(name="TableStyleMedium2",showRowStripes=True); ws.add_table(tab)
    wb.save(output)
    return output
