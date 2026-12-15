"""Optional real-browser smoke test and screenshot capture for the Dash application.

Run after starting the application:
    python -m app.app
    python tests/browser_smoke.py --executable /path/to/chromium

Install Playwright separately if needed: pip install playwright && python -m playwright install chromium
"""
from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = [
    ("Customer Churn Overview", "overview", "/", 2),
    ("Customer Cohort Analysis", "cohorts", "/cohorts", 1),
    ("Contract and Payment Analysis", "contracts-payments", "/contracts-payments", 2),
    ("High-Risk Customer Analysis", "risk", "/risk", 1),
    ("Churn Visualization", "visualizations", "/visualizations", 5),
    ("Business Insights and Recommendations", "insights", "/insights", 0),
]


def choose(page, field: str, value: str) -> None:
    dropdown = page.locator(f"#filter-{field}")
    dropdown.locator(".Select-control").click()
    dropdown.get_by_text(value, exact=True).click()


def wait_kpi(page, expected: str) -> None:
    page.wait_for_function("value => document.querySelector('.kpi-value')?.textContent === value", arg=expected, timeout=30000)


def run(base_url: str, executable: str | None, screenshots: bool) -> list[str]:
    results = []
    shots = ROOT / "app" / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        launch = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
        if executable:
            launch["executable_path"] = executable
        browser = playwright.chromium.launch(**launch)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        for label, slug, path, expected_graphs in SECTIONS:
            page.goto(base_url.rstrip("/") + path, wait_until="networkidle", timeout=60000)
            page.wait_for_function("title => document.querySelector('h1')?.textContent === title", arg=label, timeout=30000)
            page.wait_for_timeout(650)
            assert page.locator(".nav-link").count() == 6
            assert page.locator(".js-plotly-plot").count() == expected_graphs, (slug, page.locator(".js-plotly-plot").count())
            assert page.locator("#filter-card").is_visible() == (slug != "insights")
            if slug == "overview":
                assert page.locator(".kpi-value").all_text_contents() == ["7,043", "1,869", "5,174", "26.54%", "73.46%"]
            if screenshots:
                page.screenshot(path=str(shots / f"{slug}.png"), full_page=True)
            results.append(f"{label}: route rendered; {expected_graphs} Plotly chart(s); six navigation links present.")

        # Use real Dash dropdown callbacks, then verify navigation preserves selection.
        page.goto(base_url.rstrip("/") + "/", wait_until="networkidle", timeout=60000)
        wait_kpi(page, "7,043")
        choose(page, "contract", "Month-to-month")
        wait_kpi(page, "3,875")
        assert page.locator(".kpi-value").all_text_contents() == ["3,875", "1,655", "2,220", "42.71%", "57.29%"]
        page.locator(".nav-link").filter(has_text="Customer Cohort Analysis").click()
        page.wait_for_function("document.querySelector('h1')?.textContent === 'Customer Cohort Analysis'", timeout=30000)
        assert page.locator("#selection-summary").inner_text() == "3,875 of 7,043 customers"
        page.locator(".nav-link").filter(has_text="Customer Churn Overview").click()
        page.wait_for_function("document.querySelector('h1')?.textContent === 'Customer Churn Overview'", timeout=30000)
        wait_kpi(page, "3,875")
        choose(page, "payment", "Electronic check")
        choose(page, "cohort", "0–12 months")
        wait_kpi(page, "954")
        assert page.locator(".kpi-value").all_text_contents() == ["954", "602", "352", "63.10%", "36.90%"]
        page.locator("#reset-filters").click()
        wait_kpi(page, "7,043")
        assert page.locator("#selection-summary").inner_text() == "7,043 customers • all filters"
        results.append("Filters: Month-to-month = 3,875 / 1,655; combined with Electronic check and 0–12 months = 954 / 602; reset restored 7,043. Selection persisted across navigation.")

        # A real empty combination (no records, not fabricated).
        choose(page, "contract", "Month-to-month")
        choose(page, "payment", "Electronic check")
        choose(page, "cohort", "49–60 months")
        choose(page, "internet", "No")
        page.wait_for_selector(".empty-state", timeout=30000)
        assert "No customers match" in page.locator(".empty-state").inner_text()
        assert page.locator(".kpi-value").all_text_contents() == ["0", "0", "0", "—", "—"]
        page.locator("#reset-filters").click()
        wait_kpi(page, "7,043")
        results.append("Empty selection: no customers for Month-to-month + Electronic check + 49–60 months + No internet; zero counts and blank rates shown; reset recovered.")

        # Chart hover uses Plotly's native event API, not a screenshot mockup.
        page.wait_for_selector("#overview-contract .main-svg")
        page.evaluate("Plotly.Fx.hover(document.querySelector('#overview-contract .js-plotly-plot'), [{curveNumber:0,pointNumber:0}])")
        page.wait_for_selector("#overview-contract .hoverlayer .hovertext", timeout=10000)
        assert "Month-to-month" in (page.locator("#overview-contract .hoverlayer").text_content() or "")
        results.append("Chart hover: native Plotly tooltip displayed the Month-to-month category.")

        # Downloads are real Flask attachments.
        for endpoint in ["report", "workbook", "cohort-matrix", "recommendations"]:
            response = page.request.get(base_url.rstrip("/") + "/download/" + endpoint)
            assert response.status == 200 and "attachment" in response.headers.get("content-disposition", "")
        results.append("Downloads: PDF, Excel, cohort PNG and recommendations returned HTTP 200 with attachment headers.")

        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(base_url.rstrip("/") + "/", wait_until="networkidle", timeout=60000)
        wait_kpi(page, "7,043")
        page.wait_for_timeout(650)
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        if screenshots:
            page.screenshot(path=str(shots / "mobile-overview.png"), full_page=True)
        page.goto(base_url.rstrip("/") + "/risk", wait_until="networkidle", timeout=60000)
        page.wait_for_function("document.querySelector('h1')?.textContent === 'High-Risk Customer Analysis'", timeout=30000)
        page.wait_for_timeout(650)
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
        if screenshots:
            page.screenshot(path=str(shots / "mobile-risk.png"), full_page=True)
        results.append("Mobile: 390 px viewport; overview and risk rendered without horizontal page overflow.")
        assert not errors, errors
        results.append("JavaScript: zero uncaught page errors.")
        browser.close()
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8050")
    parser.add_argument("--executable", default=None, help="Optional Chromium executable path.")
    parser.add_argument("--screenshots", action="store_true", help="Capture genuine screenshots into app/screenshots.")
    args = parser.parse_args()
    results = run(args.base_url, args.executable, args.screenshots)
    report = "# Browser validation report\n\nReal Chromium/Playwright checks against the running Dash application.\n\n" + "\n".join(f"- {line}" for line in results) + "\n"
    target = ROOT / "reports" / "browser_validation.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
