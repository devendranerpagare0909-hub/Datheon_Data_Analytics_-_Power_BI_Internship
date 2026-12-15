from __future__ import annotations
import io, os, json, sqlite3, math, calendar
from pathlib import Path
from datetime import datetime, date, timedelta
from functools import lru_cache
from contextlib import asynccontextmanager
from xml.sax.saxutils import escape
import pandas as pd
import numpy as np
from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from dotenv import load_dotenv
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4, landscape
from reportlab.graphics.shapes import Drawing, String, Rect, Line

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
DB = Path(os.getenv("DATABASE_PATH", str(ROOT / "data" / "salesvision.db")))
MAX_UPLOAD = int(os.getenv("MAX_UPLOAD_MB", "25")) * 1024 * 1024
COLUMNS = [
    "Row ID",
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "Country",
    "City",
    "State",
    "Postal Code",
    "Region",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
]


def connect():
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


def parse_file(raw, filename):
    suffix = Path(filename).suffix.lower()
    if suffix not in [".csv", ".xlsx"]:
        raise HTTPException(422, "Please upload a CSV or modern Excel (.xlsx) file.")
    try:
        if suffix == ".xlsx":
            df = pd.read_excel(io.BytesIO(raw), dtype={"Postal Code": str})
        else:
            try:
                df = pd.read_csv(io.BytesIO(raw), encoding="utf-8-sig")
            except UnicodeDecodeError:
                df = pd.read_csv(io.BytesIO(raw), encoding="latin-1")
        df.columns = [str(c).strip() for c in df.columns]
    except Exception:
        raise HTTPException(
            422,
            "Unable to read this file. Check that it is a valid CSV or XLSX workbook.",
        )
    missing = [c for c in COLUMNS if c not in df.columns]
    if missing:
        raise HTTPException(
            422,
            {"message": "Required columns are missing.", "missing_columns": missing},
        )
    df = df[COLUMNS].copy()
    total = len(df)
    missing_cells = int(df.isna().sum().sum())
    duplicates = int(df.duplicated().sum())
    df = df.drop_duplicates().copy()
    for c in ["Order Date", "Ship Date"]:
        df[c] = pd.to_datetime(
            df[c], errors="coerce", format="mixed", utc=True
        ).dt.tz_localize(None)
    for c in ["Sales", "Profit", "Quantity", "Discount"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").replace([np.inf, -np.inf], np.nan)
    critical = [
        "Order Date",
        "Order ID",
        "Customer ID",
        "Product ID",
        "Sales",
        "Profit",
        "Quantity",
    ]
    valid = df[critical].notna().all(axis=1)
    for c in ["Order ID", "Customer ID", "Product ID"]:
        valid &= df[c].fillna("").astype(str).str.strip().ne("")
    valid &= df["Order Date"].dt.year.between(1900, 2100)
    valid &= df["Quantity"].gt(0) & df["Quantity"].mod(1).eq(0) & df["Sales"].ge(0)
    valid &= df["Discount"].isna() | df["Discount"].between(0, 1)
    invalid = int((~valid).sum())
    df = df[valid].copy()
    if df.empty:
        raise HTTPException(
            422,
            "No valid sales records found. Sales, profit, quantity, identifiers and order dates are required.",
        )
    imputed = int(df.isna().sum().sum())
    df["Discount"] = df["Discount"].fillna(0)
    df["Ship Date"] = df["Ship Date"].fillna(df["Order Date"])
    for c in ["Order Date", "Ship Date"]:
        df[c] = df[c].dt.strftime("%Y-%m-%d")
    for c in COLUMNS:
        if c not in [
            "Sales",
            "Profit",
            "Quantity",
            "Discount",
            "Order Date",
            "Ship Date",
        ]:
            df[c] = (
                df[c].fillna("Unknown").astype(str).str.strip().replace("", "Unknown")
            )
    report = {
        "source_rows": total,
        "accepted_rows": len(df),
        "duplicate_rows": duplicates,
        "invalid_rows": invalid,
        "excluded_rows": total - len(df),
        "missing_cells": missing_cells,
        "filled_cells": imputed,
        "column_count": len(COLUMNS),
        "date_min": df["Order Date"].min(),
        "date_max": df["Order Date"].max(),
        "policy": "Exact duplicates removed first; rows with invalid required dates, identifiers or financial values excluded. Missing discount becomes 0; missing ship date uses order date; other missing dimensions become Unknown.",
    }
    return df, report


def save_dataset(raw, filename):
    df, report = parse_file(raw, filename)
    with connect() as c:
        c.execute("UPDATE datasets SET active=0 WHERE active=1")
        cur = c.execute(
            "INSERT INTO datasets(name,created_at,row_count,column_count,report,original_filename,original_blob,active) VALUES(?,?,?,?,?,?,?,1)",
            (
                Path(filename).name,
                datetime.now().isoformat(),
                len(df),
                len(COLUMNS),
                json.dumps(report),
                Path(filename).name,
                raw,
            ),
        )
        dataset_id = cur.lastrowid
        work = df.copy()
        specs = [
            (
                "dim_customer",
                ["Customer ID", "Customer Name", "Segment"],
                ["customer_id", "customer_name", "segment"],
                "customer_key",
            ),
            (
                "dim_product",
                ["Product ID", "Product Name", "Category", "Sub-Category"],
                ["product_id", "product_name", "category", "sub_category"],
                "product_key",
            ),
            (
                "dim_region",
                ["Region", "State", "City", "Country", "Postal Code"],
                ["region_name", "state", "city", "country", "postal_code"],
                "region_key",
            ),
            ("dim_date", ["Order Date"], ["full_date"], "date_key"),
        ]
        for table, cols, names, key in specs:
            rows = work[cols].drop_duplicates().copy()
            ids = []
            for vals in rows.itertuples(index=False, name=None):
                fields, values = ["dataset_id"] + names, [dataset_id] + list(vals)
                if table == "dim_date":
                    d = date.fromisoformat(vals[0])
                    fields += ["month", "quarter", "year"]
                    values += [d.month, (d.month - 1) // 3 + 1, d.year]
                result = c.execute(
                    f'INSERT INTO {table} ({",".join(fields)}) VALUES ({",".join("?" for _ in values)})',
                    values,
                )
                ids.append(result.lastrowid)
            rows[key] = ids
            work = work.merge(rows, on=cols, how="left", validate="many_to_one")
        fact_cols = [
            "Row ID",
            "Order ID",
            "customer_key",
            "product_key",
            "date_key",
            "region_key",
            "Ship Date",
            "Ship Mode",
            "Sales",
            "Quantity",
            "Discount",
            "Profit",
        ]
        c.executemany(
            "INSERT INTO fact_orders(dataset_id,row_id,order_id,customer_key,product_key,date_key,region_key,ship_date,ship_mode,sales,quantity,discount,profit) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (dataset_id,) + tuple(row)
                for row in work[fact_cols].itertuples(index=False, name=None)
            ],
        )
    return dataset_id, report


@lru_cache(maxsize=4)
def load_dataset(dataset_id):
    with connect() as c:
        query = """SELECT f.row_id AS "Row ID", f.order_id AS "Order ID", d.full_date AS "Order Date", f.ship_date AS "Ship Date", f.ship_mode AS "Ship Mode",
        cu.customer_id AS "Customer ID", cu.customer_name AS "Customer Name", cu.segment AS Segment,
        r.country AS Country, r.city AS City, r.state AS State, r.postal_code AS "Postal Code", r.region_name AS Region,
        p.product_id AS "Product ID", p.category AS Category, p.sub_category AS "Sub-Category", p.product_name AS "Product Name",
        f.sales AS Sales, f.quantity AS Quantity, f.discount AS Discount, f.profit AS Profit
        FROM fact_orders f JOIN dim_date d ON f.date_key=d.id JOIN dim_customer cu ON f.customer_key=cu.id
        JOIN dim_product p ON f.product_key=p.id JOIN dim_region r ON f.region_key=r.id WHERE f.dataset_id=?"""
        df = pd.read_sql_query(query, c, params=(dataset_id,))
    df["Order Date"] = pd.to_datetime(df["Order Date"])
    return df


def get_id(request):
    raw = request.query_params.get("dataset_id")
    with connect() as c:
        if raw:
            try:
                n = int(raw)
            except ValueError:
                raise HTTPException(422, "Invalid dataset ID.")
            row = c.execute("SELECT id FROM datasets WHERE id=?", (n,)).fetchone()
        else:
            row = c.execute("SELECT id FROM datasets WHERE active=1").fetchone()
    if not row:
        raise HTTPException(404, "No active dataset. Please upload a dataset.")
    return row["id"]


def filter_data(request):
    dataset_id = get_id(request)
    full = load_dataset(dataset_id)
    df = full
    for col, key in [
        ("Region", "region"),
        ("Category", "category"),
        ("Segment", "segment"),
        ("State", "state"),
    ]:
        value = request.query_params.get(key)
        if value and value != "all":
            df = df[df[col] == value]
    dimension = df
    try:
        start = pd.Timestamp(
            request.query_params.get("start") or full["Order Date"].min()
        ).normalize()
        end = pd.Timestamp(
            request.query_params.get("end") or full["Order Date"].max()
        ).normalize()
        if start > end or start.year < 1900 or end.year > 2100:
            raise ValueError()
    except Exception:
        raise HTTPException(
            422, "Invalid date range: start must be on or before end (YYYY-MM-DD)."
        )
    df = df[df["Order Date"].between(start, end)]
    return df, dimension, start, end


def records(df):
    return json.loads(df.to_json(orient="records", date_format="iso"))


def grouped(df, col):
    g = (
        df.groupby(col, dropna=False)
        .agg(
            sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            quantity=("Quantity", "sum"),
            orders=("Order ID", "nunique"),
        )
        .reset_index()
        .rename(columns={col: "name"})
    )
    g["margin"] = np.where(g.sales != 0, g.profit / g.sales * 100, 0)
    return records(g.sort_values("sales", ascending=False))


def summary(df):
    sales = float(df.Sales.sum())
    profit = float(df.Profit.sum())
    orders = int(df["Order ID"].nunique())
    return {
        "sales": sales,
        "profit": profit,
        "orders": orders,
        "customers": int(df["Customer ID"].nunique()),
        "aov": sales / orders if orders else 0,
        "margin": profit / sales * 100 if sales else 0,
    }


def growth(a, b):
    return (a - b) / abs(b) * 100 if b else None


def analytics(request):
    df, dimension, start, end = filter_data(request)
    duration = end - start + pd.Timedelta(days=1)
    prev_start, prev_end = start - duration, start - pd.Timedelta(days=1)
    prev = dimension[dimension["Order Date"].between(prev_start, prev_end)]
    current, previous = summary(df), summary(prev)
    yoy_current_start = max(start, pd.Timestamp(year=end.year, month=1, day=1))
    yoy_start, yoy_end = yoy_current_start - pd.DateOffset(
        years=1
    ), end - pd.DateOffset(years=1)
    yoy_current = summary(
        dimension[dimension["Order Date"].between(yoy_current_start, end)]
    )
    yoy = summary(dimension[dimension["Order Date"].between(yoy_start, yoy_end)])
    comparisons = {k: growth(current[k], previous[k]) for k in current}
    monthly = (
        df.assign(name=df["Order Date"].dt.strftime("%Y-%m"))
        .groupby("name")
        .agg(
            sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            orders=("Order ID", "nunique"),
        )
        .reset_index()
    )
    # Fill absent months in the selected range, without inventing transactions.
    month_names = pd.period_range(start, end, freq="M").astype(str)
    if len(month_names) <= 2400:
        monthly = (
            monthly.set_index("name")
            .reindex(month_names, fill_value=0)
            .rename_axis("name")
            .reset_index()
        )
    quarterly = grouped(
        df.assign(Quarter=df["Order Date"].dt.to_period("Q").astype(str)), "Quarter"
    )
    quarterly.sort(key=lambda x: x["name"])
    products = (
        df.groupby(["Product ID", "Product Name", "Category"], dropna=False)
        .agg(
            sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            quantity=("Quantity", "sum"),
            orders=("Order ID", "nunique"),
        )
        .reset_index()
        .rename(
            columns={"Product ID": "id", "Product Name": "name", "Category": "category"}
        )
    )
    products["margin"] = np.where(
        products.sales != 0, products.profit / products.sales * 100, 0
    )
    customers = (
        df.groupby("Customer ID", dropna=False)
        .agg(
            name=("Customer Name", "last"),
            segment=("Segment", "last"),
            sales=("Sales", "sum"),
            profit=("Profit", "sum"),
            orders=("Order ID", "nunique"),
        )
        .reset_index()
        .rename(columns={"Customer ID": "id"})
    )
    customers["margin"] = np.where(
        customers.sales != 0, customers.profit / customers.sales * 100, 0
    )
    bins = pd.cut(
        customers.sales,
        [-np.inf, 100, 500, 1000, 5000, np.inf],
        labels=["Under $100", "$100–500", "$500–1k", "$1k–5k", "$5k+"],
    )
    distribution = [
        {"name": str(k), "value": int(v)}
        for k, v in bins.value_counts(sort=False).items()
    ]
    category, region = grouped(df, "Category"), grouped(df, "Region")
    return {
        "kpis": current,
        "previous": previous,
        "comparisons": comparisons,
        "yoy_sales_growth": growth(yoy_current["sales"], yoy["sales"]),
        "yoy_period": {
            "current_start": str(yoy_current_start.date()),
            "current_end": str(end.date()),
            "previous_start": str(yoy_start.date()),
            "previous_end": str(yoy_end.date()),
            "current_sales": yoy_current["sales"],
            "previous_sales": yoy["sales"],
        },
        "period": {
            "start": str(start.date()),
            "end": str(end.date()),
            "previous_start": str(prev_start.date()),
            "previous_end": str(prev_end.date()),
            "previous_has_data": not prev.empty,
        },
        "rows": len(df),
        "monthly": records(monthly),
        "quarterly": quarterly,
        "categories": category,
        "subcategories": grouped(df, "Sub-Category"),
        "segments": grouped(df, "Segment"),
        "ship_modes": grouped(df, "Ship Mode"),
        "regions": region,
        "states": grouped(df, "State"),
        "products": records(products.sort_values("sales", ascending=False)),
        "customers": records(customers.sort_values("sales", ascending=False)),
        "customer_distribution": distribution,
        "repeat_customers": int((customers.orders > 1).sum()),
        "one_time_customers": int((customers.orders == 1).sum()),
        "best_region": region[0]["name"] if region else None,
        "best_category": (
            max(category, key=lambda x: x["profit"])["name"] if category else None
        ),
    }


@asynccontextmanager
async def lifespan(app):
    DB.parent.mkdir(parents=True, exist_ok=True)
    with connect() as c:
        c.executescript((ROOT / "backend/schema.sql").read_text())
        exists = c.execute("SELECT COUNT(*) FROM datasets").fetchone()[0]
    if not exists:
        path = Path(
            os.getenv("SAMPLE_DATA_PATH", str(ROOT / "data/superstore_sales.csv"))
        )
        if path.exists():
            save_dataset(path.read_bytes(), path.name)
    yield


app = FastAPI(title="SalesVision Analytics API", version="1.0.0", lifespan=lifespan)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/datasets")
def datasets():
    with connect() as c:
        rows = c.execute(
            "SELECT id,name,created_at,row_count,column_count,report,active FROM datasets ORDER BY id DESC"
        ).fetchall()
    return [dict(r, report=json.loads(r["report"])) for r in rows]


async def read_upload(file):
    raw = await file.read(MAX_UPLOAD + 1)
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(
            413, f"File too large. Maximum is {MAX_UPLOAD//1024//1024} MB."
        )
    if not raw:
        raise HTTPException(422, "The uploaded file is empty.")
    return raw


@app.post("/api/datasets/validate")
async def validate(file: UploadFile = File(...)):
    raw = await read_upload(file)
    _, report = await run_in_threadpool(parse_file, raw, file.filename or "")
    return report


@app.post("/api/datasets/upload")
async def upload(file: UploadFile = File(...)):
    raw = await read_upload(file)
    dataset_id, report = await run_in_threadpool(save_dataset, raw, file.filename or "")
    return {
        "id": dataset_id,
        "report": report,
        "message": "Dataset imported and activated.",
    }


@app.post("/api/datasets/{dataset_id}/activate")
def activate(dataset_id: int):
    with connect() as c:
        if not c.execute(
            "SELECT id FROM datasets WHERE id=?", (dataset_id,)
        ).fetchone():
            raise HTTPException(404, "Dataset not found.")
        c.execute("UPDATE datasets SET active=0 WHERE active=1")
        c.execute("UPDATE datasets SET active=1 WHERE id=?", (dataset_id,))
    return {"active": dataset_id}


@app.get("/api/datasets/preview")
def preview(request: Request, page: int = 1, limit: int = 20):
    if page < 1 or limit < 1 or limit > 100:
        raise HTTPException(422, "Use page >= 1 and limit between 1 and 100.")
    df, _, _, _ = filter_data(request)
    return {
        "rows": records(df.iloc[(page - 1) * limit : page * limit]),
        "columns": COLUMNS,
        "total": len(df),
        "page": page,
        "pages": math.ceil(len(df) / limit),
    }


@app.get("/api/sample")
def sample():
    return FileResponse(
        ROOT / "data/superstore_sales.csv",
        filename="superstore_sales_sample.csv",
        media_type="text/csv",
    )


@app.get("/api/filters")
def filters(request: Request):
    df = load_dataset(get_id(request))
    return {
        "regions": sorted(df.Region.unique().tolist()),
        "categories": sorted(df.Category.unique().tolist()),
        "segments": sorted(df.Segment.unique().tolist()),
        "states": sorted(df.State.unique().tolist()),
        "date_min": str(df["Order Date"].min().date()),
        "date_max": str(df["Order Date"].max().date()),
    }


@app.get("/api/analytics")
def all_analytics(request: Request):
    return analytics(request)


@app.get("/api/kpis")
def kpis(request: Request):
    a = analytics(request)
    return {
        k: a[k]
        for k in [
            "kpis",
            "comparisons",
            "previous",
            "period",
            "yoy_sales_growth",
            "yoy_period",
        ]
    }


@app.get("/api/analytics/{section}")
def section(section: str, request: Request):
    keys = {
        "sales": [
            "monthly",
            "quarterly",
            "categories",
            "subcategories",
            "segments",
            "ship_modes",
        ],
        "profit": ["kpis", "monthly", "categories", "subcategories", "products"],
        "regional": ["regions", "states", "best_region"],
        "products": ["products", "categories", "subcategories"],
        "customers": [
            "customers",
            "segments",
            "customer_distribution",
            "repeat_customers",
            "one_time_customers",
        ],
    }
    if section not in keys:
        raise HTTPException(404, "Unknown analytics section.")
    a = analytics(request)
    return {k: a[k] for k in keys[section]}


def excel_safe(df):
    df = df.copy()
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].map(
            lambda x: (
                "'" + x
                if isinstance(x, str) and x.startswith(("=", "+", "-", "@", "\t", "\r"))
                else x
            )
        )
    return df


def download(content, kind, filename):
    return StreamingResponse(
        io.BytesIO(content),
        media_type=kind,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/export/csv")
def export_csv(request: Request):
    df, _, _, _ = filter_data(request)
    return download(
        excel_safe(df).to_csv(index=False, date_format="%Y-%m-%d").encode("utf-8-sig"),
        "text/csv",
        "salesvision-filtered.csv",
    )


@app.get("/api/export/excel")
def export_excel(request: Request):
    df, _, _, _ = filter_data(request)
    a = analytics(request)
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        excel_safe(df).to_excel(writer, sheet_name="Filtered records", index=False)
        pd.DataFrame(
            [
                {
                    "Metric": k,
                    "Value": v,
                    "Previous period": a["previous"][k],
                    "Change %": a["comparisons"][k],
                }
                for k, v in a["kpis"].items()
            ]
        ).to_excel(writer, sheet_name="Executive KPIs", index=False)
        for key in ["monthly", "regions", "states", "products", "customers"]:
            excel_safe(pd.DataFrame(a[key])).to_excel(
                writer, sheet_name=key.title(), index=False
            )
        pd.DataFrame(
            [{"Filter": k, "Value": v} for k, v in dict(request.query_params).items()]
            + [{"Filter": "Generated at", "Value": datetime.now().isoformat()}]
        ).to_excel(writer, sheet_name="Report context", index=False)
        for ws in writer.book.worksheets:
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            from openpyxl.styles import Font, PatternFill

            for cell in ws[1]:
                cell.font = Font(color="FFFFFF", bold=True)
                cell.fill = PatternFill("solid", fgColor="12243C")
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(
                    55, max(16, len(str(col[0].value)) + 3)
                )
    return download(
        out.getvalue(),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "salesvision-analytics.xlsx",
    )


def report_chart(rows, title, width=730, height=170):
    d = Drawing(width, height)
    d.add(
        String(
            0,
            height - 12,
            title,
            fontName="Helvetica-Bold",
            fontSize=12,
            fillColor=colors.HexColor("#14243a"),
        )
    )
    if not rows:
        d.add(String(0, 80, "No data for this selection.", fontSize=10))
        return d
    maxval = max(
        [abs(r["sales"]) for r in rows] + [abs(r["profit"]) for r in rows] + [1]
    )
    bottom = 28
    plot_h = height - 65
    # Vector grouped bars remain sharp at any PDF zoom level.
    step = width / len(rows)
    bar = min(18, step * 0.3)
    for i, r in enumerate(rows):
        x = i * step + step * 0.16
        for j, (k, c) in enumerate([("sales", "#3977ed"), ("profit", "#14b8a6")]):
            v = r[k] / maxval * plot_h
            d.add(
                Rect(
                    x + j * bar,
                    bottom + min(0, v),
                    bar - 2,
                    abs(v),
                    fillColor=colors.HexColor(c if r[k] >= 0 else "#e05464"),
                    strokeWidth=0,
                )
            )
        if len(rows) <= 16 or i % max(1, len(rows) // 12) == 0:
            d.add(
                String(
                    x,
                    10,
                    str(r["name"])[-7:],
                    fontSize=6.5,
                    fillColor=colors.HexColor("#68788d"),
                )
            )
    d.add(
        String(
            width - 135,
            height - 12,
            "Sales  /  Profit",
            fontSize=9,
            fillColor=colors.HexColor("#3977ed"),
        )
    )
    return d


@app.get("/api/reports/pdf")
def pdf(request: Request):
    a = analytics(request)
    out = io.BytesIO()
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(
        out,
        pagesize=landscape(A4),
        rightMargin=42,
        leftMargin=42,
        topMargin=36,
        bottomMargin=34,
        title="SalesVision Executive Report",
        author="SalesVision",
    )
    story = [
        Paragraph("SalesVision | Executive performance report", styles["Title"]),
        Spacer(1, 8),
        Paragraph(
            f"Reporting period: {a['period']['start']} to {a['period']['end']} &nbsp; | &nbsp; Generated: {datetime.now().strftime('%d %b %Y, %H:%M')} (server time)",
            styles["Normal"],
        ),
        Spacer(1, 5),
    ]
    filter_text = (
        " | ".join(
            f"{escape(k.title())}: {escape(v)}"
            for k, v in request.query_params.items()
            if k not in ["start", "end"]
        )
        or "All regions, categories, segments and states"
    )
    story += [Paragraph(filter_text, styles["Normal"]), Spacer(1, 14)]

    def table(data, widths=None):
        t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12243c")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.HexColor("#f1f5fa"), colors.white],
                    ),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        return t

    k = a["kpis"]
    labels = {
        "sales": "Total sales",
        "profit": "Total profit",
        "orders": "Total orders",
        "customers": "Customers",
        "aov": "Avg. order value",
        "margin": "Profit margin",
    }

    def fmt(key, value):
        return (
            f"{value:,.2f}%"
            if key == "margin"
            else (
                f"${value:,.2f}"
                if key in ["sales", "profit", "aov"]
                else f"{value:,.0f}"
            )
        )

    data = [["Metric", "Current period", "Previous period", "Change"]]
    for key, v in k.items():
        change = a["comparisons"][key]
        data.append(
            [
                labels[key],
                fmt(key, v),
                fmt(key, a["previous"][key]),
                f"{change:+.1f}%" if change is not None else "N/A - no baseline",
            ]
        )
    story += [
        table(data, [210, 175, 175, 175]),
        Spacer(1, 9),
        Paragraph(
            f"Previous equal-length period: {a['period']['previous_start']} to {a['period']['previous_end']}. YoY sales growth: "
            + (
                f"{a['yoy_sales_growth']:+.1f}%"
                if a["yoy_sales_growth"] is not None
                else "N/A (no prior-year baseline)."
            )
            + f" YoY basis: {a['yoy_period']['current_start']} to {a['yoy_period']['current_end']}, compared with matching dates one year earlier.",
            styles["Normal"],
        ),
        Spacer(1, 12),
        report_chart(a["monthly"], "Sales & profit over time"),
        PageBreak(),
        Paragraph("Regional performance", styles["Heading1"]),
        report_chart(a["regions"], "Region comparison"),
        Spacer(1, 10),
        table(
            [["Region", "Sales", "Profit", "Margin"]]
            + [
                [
                    r["name"],
                    f"${r['sales']:,.2f}",
                    f"${r['profit']:,.2f}",
                    f"{r['margin']:.1f}%",
                ]
                for r in a["regions"]
            ],
            [250, 160, 160, 165],
        ),
        Spacer(1, 14),
        Paragraph(
            f"Best region by sales: {escape(a['best_region'] or 'N/A')}. Most profitable category: {escape(a['best_category'] or 'N/A')}. Records in scope: {a['rows']:,}.",
            styles["Normal"],
        ),
        PageBreak(),
        Paragraph("Product profitability | Top 20 by sales", styles["Heading1"]),
    ]
    rows = [["Product", "Category", "Sales", "Quantity", "Profit", "Margin"]]
    for r in a["products"][:20]:
        rows.append(
            [
                Paragraph(escape(r["name"]), styles["BodyText"]),
                r["category"],
                f"${r['sales']:,.2f}",
                f"{r['quantity']:,.0f}",
                f"${r['profit']:,.2f}",
                f"{r['margin']:.1f}%",
            ]
        )
    story += [
        table(rows, [300, 110, 95, 55, 95, 80]),
        Spacer(1, 12),
        Paragraph(
            "Methodology: distinct order and customer counts; margin = profit / sales; average order value = sales / distinct orders. Zero denominators return 0; absent growth baselines are N/A. All results respect the selected dataset and filters.",
            styles["Normal"],
        ),
    ]

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#7b8798"))
        canvas.drawString(42, 20, "SALESVISION  /  EXECUTIVE INTELLIGENCE")
        canvas.drawRightString(800, 20, f"Page {doc.page}")

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return download(
        out.getvalue(), "application/pdf", "salesvision-executive-report.pdf"
    )


# Serve the compiled SPA in a single-service production deployment.
# API routes above take precedence; client routing uses URL hashes.
frontend_dist = ROOT / "frontend" / "dist"
if frontend_dist.is_dir():
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
