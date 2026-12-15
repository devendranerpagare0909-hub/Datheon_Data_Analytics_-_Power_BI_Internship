# Verification summary

Verified in the supplied workspace on 4 December 2026.

## Automated checks

| Check | Result |
|---|---|
| `python -m pytest tests/test_api.py -q` | **24 passed** |
| `cd frontend && npm run test:e2e` | **7 passed** |
| `cd frontend && npm run build` | **Passed**; vendor/chart chunks separated |
| `npm install --package-lock-only` audit | **0 reported vulnerabilities** at verification time |

The backend suite emits one upstream Starlette/AnyIO deprecation warning; there are no test failures.

### Backend integration coverage

- Real source file imported into isolated temporary SQLite databases.
- All 9,994 valid records preserved; exact exclusion and missing-value counts checked.
- Fact/dimension population and foreign-key integrity checked.
- Sales, profit, distinct orders/customers, AOV and margin verified against direct Pandas calculations.
- Combined date, region, category, segment and state filters verified.
- Monthly/category/region/product aggregates reconcile to filtered source totals.
- Previous equal-length period and latest-year matching-period YoY verified.
- Empty selections, zero denominators and absent baselines verified.
- All five analytics section APIs verified.
- Preview pagination, filter options and sample download verified.
- Invalid dates, dataset IDs, file types, missing columns and unreadable workbooks rejected.
- SQL injection-like filter values are treated as data.
- CSV and XLSX uploads, duplicate handling, validation without persistence, and active dataset switching verified.
- Filtered CSV record counts and totals verified.
- Eight-sheet Excel workbook contents and KPI values verified.
- Generated PDF parsed to verify selected filters, dates, regional/product sections and exact financial totals.
- Empty-selection exports and spreadsheet formula neutralization verified.

### Browser coverage

1. All nine pages render their data and visualizations without JavaScript page errors.
2. Global filters, category-legend clicks, custom dates, current-calendar empty states, reset and previous-period comparisons work.
3. Product/customer search, sortable headers and pagination work.
4. CSV, XLSX and PDF report buttons produce actual downloadable files.
5. CSV validation, import and active dataset UI work; original dataset restored after the test.
6. Local preferences persist across reload; command search navigates correctly.
7. Mobile navigation and layout work without horizontal document overflow.

### Additional production/layout smoke checks

The compiled app was served directly by FastAPI on port 8000 and opened in Chromium. All nine pages were checked at **1280×800, 1024×768, 768×1024 and 390×844**, plus the overview at **1440×1000**. No horizontal document overflow or JavaScript page errors were detected. Development requests use Vite's same-origin API proxy; production serves the frontend and API together.

## Source-data reference totals

| Metric | Calculated value |
|---|---:|
| Sales | $2,297,200.8603 |
| Profit | $286,397.0217 |
| Distinct orders | 5,009 |
| Distinct customers | 793 |
| Average order value | $458.6146657 |
| Profit margin | 12.4672172% |
| Valid transaction rows | 9,994 |
| Excluded source rows | 806 |

An actual four-page all-time executive PDF is included at `examples/SalesVision-executive-report.pdf`. It can be regenerated with the Reports page, or `GET /api/reports/pdf`.

## Deployment boundaries

Native Python/Node execution and the compiled single-service application were tested. Docker files are supplied but Docker was not available for an image build in this workspace. This is a trusted, single-workspace application, not an authenticated multi-tenant SaaS service. See README security and deployment notes.
