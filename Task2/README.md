# SalesVision
## Executive Sales & Profit Analytics Dashboard

A complete, self-hosted analytics application built with **React + Vite + Tailwind CSS + Recharts + Lucide**, backed by **FastAPI, Pandas and SQLite**. It uses the supplied `superstore_sales.csv`, not fabricated chart values.

### Quick start

Requirements: **Python 3.11–3.13**, **Node.js 20.19+ or 22.12+**, and npm. Python 3.13 and Node 20 were used for verification.

```bash
cd salesvision
python -m venv .venv
source .venv/bin/activate             # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd frontend
npm ci
cd ..
python run.py
```

Open **http://localhost:5173**. The API runs on **http://localhost:8000**; interactive API documentation is at **http://localhost:8000/docs**. The original CSV is imported automatically on the first backend start. No external services, database setup, API keys or account registration are needed. The download also includes the initialized SQLite database and a compiled frontend build.

Alternatively, run these in two terminals from the project root:

```bash
# Terminal 1 — activate the Python virtual environment first
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2
cd frontend
npm run dev
```

### Production build / single server

```bash
# With the virtual environment activated:
python run.py --production
# Open http://localhost:8000
```

Or build with `cd frontend && npm run build`, then start Uvicorn from the project root. FastAPI serves the compiled SPA when `frontend/dist` exists **at API startup**. Restart the API if you built the frontend after starting it. Hash-based routes support direct links and refreshes without web-server rewrites.

**Docker alternative:** `docker compose up --build`, then visit **http://localhost:8000**. A named volume preserves the database. The image uses a non-root application user. Docker configuration is supplied; the verified execution path in this workspace is native Python/Node.

## What works

| Page | Capabilities |
|---|---|
| Executive Overview | Six calculated KPIs, equal-length previous-period comparisons, monthly/quarterly trend switch, metric toggles, clickable category and regional filters, top products, live business briefing and latest-year YoY growth |
| Sales Analytics | Monthly trend, quarterly revenue, category donut, sub-category treemap, segment pie and ship-mode analysis |
| Profit Analytics | Profit and margin KPIs, monthly profit, category/sub-category profitability, top profitable and loss-making products, sales-versus-profit comparison, searchable/sortable profitability matrix |
| Regional Performance | Central/East/South/West controls, regional scorecards, sales and profit charts, top states by sales/profit, treemap, regional comparison and searchable state table |
| Product Performance | Top/bottom 10 rankings by sales or profit, category contribution, sub-category comparison and complete product explorer |
| Customer Analytics | Distinct customers, repeat customers/rate, top 10 customers by sales/profit, segment analysis, spend distribution, repeat purchase analysis and customer explorer |
| Data Management | CSV/XLSX validation and import, drag/drop, data quality audit, persistent dataset library, active dataset switching, paginated record preview and downloadable sample |
| Reports & Export | Filtered transaction CSV, formatted eight-sheet XLSX workbook, multi-page executive PDF with vector charts and real calculated values |
| Settings | Saved local display name, financial precision, time-series animations, compact product/customer tables and filter reset |

Global filters include **All time, Today, This month, This quarter, This year, custom dates, region, category, segment and state**. They persist while navigating pages and apply to KPIs, charts, tables, previews and exports. Clickable charts and legends apply the same global filters. Reset returns to the active dataset's entire range. Filters reset on a browser reload; display preferences persist in localStorage.

Use **Ctrl/Cmd + K** or the header search to find pages and product categories. The status bell shows real dataset connection and cleaning information. All navigation and report buttons have working actions.

## The supplied data

The original file is preserved byte-for-byte at `data/superstore_sales.csv`; each uploaded file is also preserved in SQLite alongside its processed records and validation audit.

- Source: **10,800 rows, 21 columns**.
- **9,994 valid sales transactions** from **2015-01-03 through 2018-12-30**.
- There are **806 appended non-sales/duplicate rows**. The cleaning sequence first removes **504 exact duplicates**, then excludes **302 remaining invalid rows**. Counts do not overlap.
- **11 missing postal-code values** in valid sales rows become `Unknown`.
- Initial sales: **$2,297,200.8603**; initial profit: **$286,397.0217**.
- **5,009 distinct orders**, **793 distinct customers**.
- Average order value: **$458.6147**; profit margin: **12.4672%**.

The dashboard starts at **All time** so historical data is immediately visible. Current-calendar presets intentionally show no transactions when today lies outside the dataset range. This is a truthful empty state, not an attempt to substitute random data.

### Validation and cleaning policy

- Only `.csv` and `.xlsx` are accepted, up to 25 MB by default; empty/unreadable files are rejected.
- All 21 required column names must be present. Surrounding header whitespace is ignored; extra columns are not imported.
- Exact duplicate rows are removed first.
- Missing/invalid order dates, order/customer/product identifiers, sales, profit or quantities exclude a row.
- Sales must be nonnegative; quantity must be a positive integer; provided discount must be between 0 and 1. Non-finite numeric values are invalid.
- Supported order dates: 1900–2100. Date-only strings use Pandas' month-first parser; prefer ISO `YYYY-MM-DD` for unambiguous custom uploads. Timezone-qualified timestamps normalize to UTC before extracting the date.
- Missing optional discount becomes 0. Missing/invalid ship date uses the order date. Other missing dimensions become `Unknown`.
- Validation does not persist or activate a dataset. Import validates again and atomically saves and activates it.
- The UI displays source/accepted/excluded counts, duplicates, invalid rows, imputed cells, expected schema and the exact policy.

## Calculations and comparison semantics

All analytics are computed server-side from the filtered stored records:

```text
Total Sales       = SUM(Sales)
Total Profit      = SUM(Profit)
Total Orders      = COUNT(DISTINCT Order ID)
Total Customers   = COUNT(DISTINCT Customer ID)
Average Order     = Total Sales / Total Orders
Profit Margin %   = Total Profit / Total Sales × 100
Growth %          = (Current − Previous) / ABS(Previous) × 100
YoY Sales Growth  = (Current-year Sales − Matching prior-year Sales)
                    / Prior-year Sales × 100
```

- Date endpoints are inclusive. A previous-period comparison uses the immediately preceding **equal number of calendar days**, preserving all dimension filters. Hover over the KPI area to see its exact baseline dates. The PDF includes them explicitly.
- For a multi-year selection, YoY uses the portion of the **latest selected calendar year** within the selected dates, versus matching dates one year earlier. The API returns the explicit `yoy_period`; the executive briefing shows the years, and the PDF explains the dates. Prior-year records may lie outside the current selection but must belong to the same dataset and dimension filters.
- Zero denominators for AOV/margin return **0**. A zero/missing growth baseline returns **null / N/A**, never a fabricated increase. Profit growth uses an absolute denominator to keep interpretation consistent across negative baselines.
- Repeat customers have more than one **distinct Order ID within the selected scope**; repeat purchase rate is repeat / distinct customers.
- Group contributions use the selected total. Rankings and most-profitable categories are recalculated after filtering.
- Product summaries preserve distinct Product ID / Product Name / Category combinations found in source records, rather than overwriting inconsistent source labels.
- Customer summaries and repeat-purchase counts aggregate by distinct Customer ID; the last source label in the filtered records is used if a customer has inconsistent names/segments.
- The dataset currency is USD. There is no invented exchange-rate conversion.

## API reference

Common query parameters: `start=YYYY-MM-DD`, `end=YYYY-MM-DD`, `region`, `category`, `segment`, `state`, optional `dataset_id`. Omitted dimensions mean all values. Without `dataset_id`, the active workspace dataset is used. OpenAPI docs describe request shapes.

| Method | Endpoint | Result |
|---|---|---|
| GET | `/api/health` | Service health |
| GET | `/api/datasets` | Dataset library and quality audits |
| POST | `/api/datasets/validate` | Multipart `file`; validation audit, without persistence |
| POST | `/api/datasets/upload` | Multipart `file`; import and activate |
| POST | `/api/datasets/{id}/activate` | Atomically activate a stored dataset |
| GET | `/api/datasets/preview` | Filtered cleaned records; `page`, `limit` (1–100) |
| GET | `/api/sample` | Original provided Superstore CSV |
| GET | `/api/filters` | Dataset dimension options and available dates |
| GET | `/api/kpis` | KPIs, previous values, comparisons and YoY context |
| GET | `/api/analytics` | Complete analytics response used by the UI |
| GET | `/api/analytics/sales` | Sales analysis |
| GET | `/api/analytics/profit` | Profit analysis |
| GET | `/api/analytics/regional` | Region and state analysis |
| GET | `/api/analytics/products` | Product analysis |
| GET | `/api/analytics/customers` | Customer and repeat-purchase analysis |
| GET | `/api/export/csv` | Filtered transaction data |
| GET | `/api/export/excel` | Filtered analytics workbook |
| GET | `/api/reports/pdf` | Executive PDF report |

Example:

```bash
curl 'http://localhost:8000/api/kpis?region=West&start=2018-01-01&end=2018-12-30'
curl -F 'file=@data/superstore_sales.csv' http://localhost:8000/api/datasets/validate
curl 'http://localhost:8000/api/reports/pdf?category=Technology' -o report.pdf
```

## Data model

Schema and indexes are checked into `backend/schema.sql` and initialized automatically. Every dimension and fact belongs to a dataset; foreign keys use surrogate keys to prevent cross-dataset identity collisions.

```text
                       datasets (original file + audit + active flag)
                                      |
 dim_customer -------------------- fact_orders -------------------- dim_product
 customer_id, name, segment        order_id, row_id                  product_id, name
                                  sales, profit                     category, sub-category
 dim_date ------------------------ quantity, discount -------------- dim_region
 full_date, month                 ship_date, ship_mode               region, state, city
 quarter, year                    FK dimension keys                 country, postal code
```

Indexes cover dataset, order ID and dimension foreign keys. A partial unique index enforces a single active dataset. Upload and activation run in transactions. SQL values use parameterized queries, not string interpolation. The only SQL-generated names are fixed, internal schema identifiers.

## Reports

- **CSV:** all 21 cleaned source columns for the exact filter selection, UTF-8 BOM for spreadsheet compatibility.
- **Excel:** Filtered records, Executive KPIs, Monthly, Regions, States, Products, Customers, Report context. Frozen headers, autofilters and styled column headings are included. Potential spreadsheet formulas from uploaded text are neutralized in both CSV and Excel.
- **PDF:** real KPI summary and previous-period changes, explicit reporting/baseline/YoY dates, selected filters, generation timestamp (server time), sales/profit vector chart, region chart and table, top 20 products by sales with financial details, methodology and page numbers. Vector charts remain sharp when printed or zoomed. Full product/customer tables are available in Excel.

## Configuration

Copy `.env.example` to `.env` if needed. No secrets are checked in.

| Variable | Default |
|---|---|
| `DATABASE_PATH` | `<project>/data/salesvision.db` |
| `SAMPLE_DATA_PATH` | `<project>/data/superstore_sales.csv` |
| `MAX_UPLOAD_MB` | `25` |
| `API_PROXY_TARGET` | `http://127.0.0.1:8000` (Vite server only) |

Use an absolute `DATABASE_PATH` for deployment. Back up the SQLite database to preserve all uploads and datasets. Dataset frames are cached in-process (four immutable datasets maximum) while all filtering/aggregation remains calculated from stored records. Use the provided single-worker configuration for this shared active-dataset workspace.

### Security and deployment scope

This is a fully working **single-workspace, trusted-user application**, suitable for a self-hosted internship demonstration or internal evaluation. There is **no authentication, per-user authorization, tenant isolation, scheduled report delivery or user invitation system**. The profile is explicitly a local display preference, not a security boundary. Do not expose unrestricted upload endpoints to the public internet as-is.

For a public production deployment, add HTTPS, authentication/RBAC, reverse-proxy body limits, rate limits, upload quotas, centralized logging/backups and operational monitoring. Browser requests use relative same-origin `/api` URLs, so no open CORS policy is required. Vite accepts only the exact platform-managed preview hostname derived from `E2B_SANDBOX_ID`, plus its built-in localhost/IP handling, and uses strict port 5173. The production app is served by FastAPI behind your reverse proxy. Open hosted previews through Arena's preview card so the platform can apply its access controls; direct sandbox URLs require platform-managed traffic authorization.

## Testing

```bash
# From project root, with virtual environment activated:
python -m pytest tests/test_api.py -q

# With the development API and frontend running:
cd frontend
npx playwright install --with-deps chromium
npm run test:e2e
npm run build
```

Backend tests create isolated temporary SQLite databases, seed the real supplied file, and test record counts, star-schema integrity, exact KPI sums, combined dimension/date filters, equal-period/YoY comparisons, empty and zero-denominator cases, section APIs, pagination, invalid uploads, SQL injection handling, CSV/XLSX import, active switching, all three filtered exports, PDF content and spreadsheet formula protection.

Browser tests exercise all nine pages, chart-driven filtering, date presets and comparisons, table searching/sorting/pagination, actual downloads, CSV validation/import/activation, preference persistence, command search and mobile navigation/layout. The UI upload test adds an inactive `SalesVision UI test.csv` entry to the library and restores the original active dataset afterwards; run it against a disposable workspace if you do not want test history.

## Project structure

```text
salesvision/
├── backend/
│   ├── main.py                  # REST API, validation, ETL, analytics, exports
│   └── schema.sql               # Normalized relational star schema + indexes
├── frontend/
│   ├── src/
│   │   ├── App.jsx              # Workspace state, navigation and global filters
│   │   ├── components/
│   │   │   ├── UI.jsx           # Reusable panels, KPIs and searchable/sortable tables
│   │   │   └── Charts.jsx       # Shared interactive Recharts visualizations
│   │   ├── pages/
│   │   │   ├── Analytics.jsx    # All six analytics pages
│   │   │   ├── DataManagement.jsx
│   │   │   ├── Reports.jsx
│   │   │   └── Settings.jsx
│   │   ├── lib/data.js          # API client, formatting, navigation constants
│   │   ├── main.jsx
│   │   └── styles.css           # Tailwind + responsive enterprise design system
│   ├── e2e/dashboard.spec.js
│   ├── playwright.config.js
│   ├── vite.config.js
│   ├── package.json
│   └── package-lock.json
├── data/
│   ├── superstore_sales.csv     # Your original uploaded dataset
│   └── salesvision.db           # Initialized SQLite database
├── examples/SalesVision-executive-report.pdf
├── TEST_RESULTS.md
├── tests/test_api.py
├── requirements.txt
├── run.py
├── Dockerfile
├── compose.yaml
├── .env.example
└── README.md
```

### Suggested demonstration flow

1. Show Executive Overview and explain the six true KPIs and the historical date range.
2. Select the 2018 custom date range to reveal meaningful previous-period changes.
3. Click a category or region and show every chart and table updating.
4. Explore loss-making products and sort/search the profitability table.
5. Compare top states and repeat-customer behavior.
6. Show the original file's quality audit, then validate/import a new CSV or XLSX.
7. Download a filtered PDF, Excel workbook and CSV; compare their totals to the dashboard.
