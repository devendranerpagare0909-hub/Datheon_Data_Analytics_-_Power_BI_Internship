"""Isolated integration tests: uploads never modify the live workspace database."""

import io
import sqlite3
from pathlib import Path
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader
import backend.main as m


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(m, "DB", tmp_path / "test.db")
    m.load_dataset.cache_clear()
    with TestClient(m.app) as c:
        yield c
    m.load_dataset.cache_clear()


@pytest.fixture()
def source():
    d = pd.read_csv(m.ROOT / "data/superstore_sales.csv")
    return d[d["Sales"].notna()].copy()


def test_source_cleaning_and_schema(client):
    d = client.get("/api/datasets").json()[0]
    assert d["row_count"] == 9994
    assert d["report"]["source_rows"] == 10800
    assert d["report"]["excluded_rows"] == 806
    assert d["report"]["duplicate_rows"] + d["report"]["invalid_rows"] == 806
    assert d["report"]["filled_cells"] == 11
    with m.connect() as conn:
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        assert conn.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0] == 9994
        for table in ["dim_customer", "dim_product", "dim_date", "dim_region"]:
            assert conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] > 0


def test_kpis_match_actual_records(client, source):
    data = client.get("/api/kpis").json()
    k = data["kpis"]
    assert k["sales"] == pytest.approx(source.Sales.sum())
    assert k["profit"] == pytest.approx(source.Profit.sum())
    assert k["orders"] == source["Order ID"].nunique() == 5009
    assert k["customers"] == 793
    assert k["aov"] == pytest.approx(k["sales"] / 5009)
    assert k["margin"] == pytest.approx(k["profit"] / k["sales"] * 100)
    assert all(v is None for v in data["comparisons"].values())


@pytest.mark.parametrize(
    "params",
    [
        {"region": "West"},
        {"category": "Technology", "segment": "Consumer"},
        {"state": "California", "start": "2018-01-01", "end": "2018-12-30"},
        {"region": "East", "category": "Furniture", "segment": "Corporate"},
    ],
)
def test_filters(client, source, params):
    d = source.copy()
    for key, col in [
        ("region", "Region"),
        ("category", "Category"),
        ("segment", "Segment"),
        ("state", "State"),
    ]:
        if key in params:
            d = d[d[col] == params[key]]
    if "start" in params:
        d = d[pd.to_datetime(d["Order Date"]).between(params["start"], params["end"])]
    a = client.get("/api/analytics", params=params).json()
    assert a["kpis"]["sales"] == pytest.approx(d.Sales.sum())
    assert a["rows"] == len(d)
    assert sum(r["sales"] for r in a["categories"]) == pytest.approx(d.Sales.sum())
    assert sum(r["sales"] for r in a["regions"]) == pytest.approx(d.Sales.sum())
    assert sum(r["sales"] for r in a["monthly"]) == pytest.approx(d.Sales.sum())
    assert sum(r["sales"] for r in a["products"]) == pytest.approx(d.Sales.sum())


def test_comparison_and_yoy(client, source):
    start, end = pd.Timestamp("2018-01-01"), pd.Timestamp("2018-12-30")
    dates = pd.to_datetime(source["Order Date"])
    length = end - start + pd.Timedelta(days=1)
    prev = source[dates.between(start - length, start - pd.Timedelta(days=1))]
    current = source[dates.between(start, end)]
    prior_year = source[
        dates.between(start - pd.DateOffset(years=1), end - pd.DateOffset(years=1))
    ]
    data = client.get(
        "/api/analytics", params={"start": str(start.date()), "end": str(end.date())}
    ).json()
    assert data["previous"]["sales"] == pytest.approx(prev.Sales.sum())
    assert data["comparisons"]["sales"] == pytest.approx(
        (current.Sales.sum() - prev.Sales.sum()) / prev.Sales.sum() * 100
    )
    assert data["yoy_sales_growth"] == pytest.approx(
        (current.Sales.sum() - prior_year.Sales.sum()) / prior_year.Sales.sum() * 100
    )
    assert data["period"]["previous_has_data"]


def test_empty_and_zero_denominator(client, source):
    a = client.get(
        "/api/analytics", params={"start": "2026-12-04", "end": "2026-12-04"}
    ).json()
    assert a["rows"] == 0
    assert all(v == 0 for v in a["kpis"].values())
    assert a["best_region"] is None
    assert all(v is None for v in a["comparisons"].values())
    data = source.head(1).copy()
    data["Sales"] = 0
    data["Profit"] = 0
    r = client.post(
        "/api/datasets/upload",
        files={"file": ("zero.csv", data.to_csv(index=False).encode(), "text/csv")},
    )
    assert r.status_code == 200
    assert client.get("/api/kpis").json()["kpis"]["margin"] == 0


@pytest.mark.parametrize(
    "path", ["sales", "profit", "regional", "products", "customers"]
)
def test_section_endpoints(client, path):
    r = client.get("/api/analytics/" + path)
    assert r.status_code == 200 and r.json()


def test_preview_and_options(client):
    r = client.get("/api/datasets/preview?page=2&limit=8").json()
    assert len(r["rows"]) == 8 and r["total"] == 9994 and r["page"] == 2
    assert len(r["columns"]) == 21
    assert client.get("/api/datasets/preview?limit=101").status_code == 422
    o = client.get("/api/filters").json()
    assert o["regions"] == ["Central", "East", "South", "West"]
    assert o["date_min"] == "2015-01-03"
    assert client.get("/api/sample").status_code == 200


@pytest.mark.parametrize(
    "params",
    [
        {"start": "bad"},
        {"start": "2018-12-31", "end": "2018-01-01"},
        {"dataset_id": "invalid"},
        {"start": "1800-01-01"},
    ],
)
def test_bad_filter_inputs(client, params):
    assert client.get("/api/analytics", params=params).status_code == 422


def test_sql_injection_is_data_not_sql(client):
    assert (
        client.get(
            "/api/analytics", params={"region": "West'; DROP TABLE datasets; --"}
        ).json()["rows"]
        == 0
    )
    assert len(client.get("/api/datasets").json()) == 1


def test_invalid_uploads(client):
    assert (
        client.post(
            "/api/datasets/upload", files={"file": ("bad.txt", b"hello")}
        ).status_code
        == 422
    )
    r = client.post(
        "/api/datasets/validate", files={"file": ("bad.csv", b"Sales,Profit\n10,2")}
    )
    assert r.status_code == 422 and "missing_columns" in r.json()["detail"]
    assert (
        client.post(
            "/api/datasets/upload", files={"file": ("empty.csv", b"")}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/datasets/upload", files={"file": ("fake.xlsx", b"not excel")}
        ).status_code
        == 422
    )
    assert client.post("/api/datasets/99999/activate").status_code == 404


def test_upload_csv_excel_and_switching(client, source):
    original = client.get("/api/datasets").json()[0]["id"]
    data = source.head(12).copy()
    data = pd.concat([data, data.iloc[:1]], ignore_index=True)
    data.loc[1, "Region"] = None
    report = client.post(
        "/api/datasets/validate",
        files={"file": ("test.csv", data.to_csv(index=False).encode())},
    ).json()
    assert report["duplicate_rows"] == 1 and report["accepted_rows"] == 12
    assert len(client.get("/api/datasets").json()) == 1  # validation must not persist
    r = client.post(
        "/api/datasets/upload",
        files={"file": ("test.csv", data.to_csv(index=False).encode())},
    )
    assert r.status_code == 200
    first = r.json()["id"]
    assert client.get("/api/analytics").json()["rows"] == 12
    excel = io.BytesIO()
    source.head(7).to_excel(excel, index=False)
    r = client.post(
        "/api/datasets/upload", files={"file": ("new.xlsx", excel.getvalue())}
    )
    assert r.status_code == 200 and r.json()["report"]["accepted_rows"] == 7
    assert client.get("/api/analytics").json()["rows"] == 7
    client.post(f"/api/datasets/{first}/activate")
    assert client.get("/api/analytics").json()["rows"] == 12
    client.post(f"/api/datasets/{original}/activate")
    assert client.get("/api/analytics").json()["rows"] == 9994
    assert sum(x["active"] for x in client.get("/api/datasets").json()) == 1


def test_filtered_exports(client):
    params = {
        "region": "West",
        "category": "Technology",
        "start": "2018-01-01",
        "end": "2018-12-30",
    }
    a = client.get("/api/analytics", params=params).json()
    r = client.get("/api/export/csv", params=params)
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    df = pd.read_csv(io.BytesIO(r.content))
    assert len(df) == a["rows"]
    assert df.Sales.sum() == pytest.approx(a["kpis"]["sales"])
    r = client.get("/api/export/excel", params=params)
    assert r.status_code == 200
    wb = load_workbook(io.BytesIO(r.content), data_only=True)
    assert len(wb.sheetnames) == 8
    assert wb["Filtered records"].max_row == a["rows"] + 1
    assert wb["Executive KPIs"]["B2"].value == pytest.approx(a["kpis"]["sales"])
    assert wb["Report context"]["A1"].value == "Filter"
    r = client.get("/api/reports/pdf", params=params)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    pdf = PdfReader(io.BytesIO(r.content))
    text = " ".join(p.extract_text() for p in pdf.pages)
    assert len(pdf.pages) >= 3
    for term in [
        "West",
        "Technology",
        "Regional performance",
        "Product profitability",
        "2018-01-01",
        f"{a['kpis']['sales']:,.2f}",
    ]:
        assert term in text


def test_empty_exports(client):
    params = {"region": "Does not exist"}
    for path in ["/api/export/csv", "/api/export/excel", "/api/reports/pdf"]:
        r = client.get(path, params=params)
        assert r.status_code == 200


def test_spreadsheet_formula_escaping(client, source):
    data = source.head(1).copy()
    data["Customer Name"] = '=HYPERLINK("bad")'
    r = client.post(
        "/api/datasets/upload",
        files={"file": ("formula.csv", data.to_csv(index=False).encode())},
    )
    assert r.status_code == 200
    exported = pd.read_csv(io.BytesIO(client.get("/api/export/csv").content))
    assert exported["Customer Name"][0].startswith("'=")
    wb = load_workbook(
        io.BytesIO(client.get("/api/export/excel").content), data_only=False
    )
    assert wb["Filtered records"]["G2"].value.startswith("'=")
