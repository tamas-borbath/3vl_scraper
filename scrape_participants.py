#!/usr/bin/env python3
import csv
import json
import time
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

CONFIG_PATH = Path(__file__).with_name("config.json")
DEFAULT_URL = "https://triatlon.isbapp.be/ords/f?p=114:100:0:::100:P100_COMP:22804&cs=119097927954B57B00EBD3821987CE2A0"
OUTPUT_CSV = Path(__file__).with_name("participants.csv")

MAX_PAGES = 200  # safety cap

NEXT_BUTTON_SELECTORS = [
    "#INSCHRIJVINGEN a.t-Report-paginationLink:has-text('Volgende')",
    "#INSCHRIJVINGEN a.t-Report-paginationButton--next",
    "#INSCHRIJVINGEN a.t-Report-paginationLink--next",
    "#INSCHRIJVINGEN a[rel='next']",
    "a[aria-label='Next']",
    "button[aria-label='Next']",
    "a.t-Report-paginationButton--next",
    "a.t-Report-paginationLink--next",
    "a.t-Report-paginationLink[rel='next']",
    "a[rel='next']",
    "a:has-text('Next')",
    "button:has-text('Next')",
    "a:has-text('>')",
]


def pick_table(page):
    specific = page.locator("#INSCHRIJVINGEN table.t-Report-report").first
    if specific.count() > 0 and specific.is_visible():
        return specific
    tables = page.locator("table")
    for i in range(tables.count()):
        table = tables.nth(i)
        if not table.is_visible():
            continue
        if table.locator("thead th").count() > 0:
            return table
        if table.locator("tr").count() > 1:
            return table
    raise RuntimeError("No visible data table found; update table selector logic.")


def extract_headers(table):
    headers = [h.inner_text().strip() for h in table.locator("thead th").all()]
    if headers:
        return headers
    first_row_th = [h.inner_text().strip() for h in table.locator("tr th").all()]
    return first_row_th


def extract_rows(table):
    rows = table.evaluate(
        """(tbl) => {
            const out = [];
            const rows = tbl.querySelectorAll("tbody tr");
            for (const row of rows) {
                const cells = [];
                for (const cell of row.querySelectorAll("td")) {
                    const hasCheck = cell.querySelector("i.fa-check");
                    const text = cell.innerText ? cell.innerText.trim() : "";
                    cells.push(hasCheck ? "Ja" : text);
                }
                if (cells.length) {
                    out.push(cells);
                }
            }
            return out;
        }"""
    )
    return rows


def find_next_button(page):
    for selector in NEXT_BUTTON_SELECTORS:
        locator = page.locator(selector).first
        if locator.count() == 0:
            continue
        if not locator.is_visible():
            continue
        aria_disabled = locator.get_attribute("aria-disabled")
        class_name = locator.get_attribute("class") or ""
        if aria_disabled == "true" or "is-disabled" in class_name or "disabled" in class_name:
            return None
        return locator
    return None


def find_pagination_select(page):
    locator = page.locator("#INSCHRIJVINGEN select[data-action='paginate']").first
    if locator.count() == 0 or not locator.is_visible():
        return None
    return locator


def paginate_via_select(select_locator):
    option_values = [opt.get_attribute("value") for opt in select_locator.locator("option").all()]
    current_value = select_locator.input_value()
    if current_value not in option_values:
        return None
    current_index = option_values.index(current_value)
    next_index = current_index + 1
    if next_index >= len(option_values):
        return None
    return option_values[next_index]


def wait_for_table_change(page, table, previous_first_row, timeout_ms=20000):
    if previous_first_row is None:
        page.wait_for_load_state("networkidle")
        return
    start = time.time()
    while (time.time() - start) * 1000 < timeout_ms:
        page.wait_for_timeout(250)
        try:
            rows = extract_rows(table)
        except PlaywrightTimeoutError:
            continue
        first_row = rows[0] if rows else None
        if first_row and first_row != previous_first_row:
            return
    raise PlaywrightTimeoutError("Timed out waiting for table to change after pagination.")


def wait_for_open_list_to_resolve(page, table, timeout_ms=15000):
    print("Waiting for participants list to load...")
    start = time.time()
    while (time.time() - start) * 1000 < timeout_ms:
        page.wait_for_timeout(250)
        try:
            rows = extract_rows(table)
        except PlaywrightTimeoutError:
            continue
        if not rows:
            continue
        if rows[0] and rows[0][0] != "Open lijst":
            return
    raise PlaywrightTimeoutError("Timed out waiting for participants list to load.")


def load_url():
    if not CONFIG_PATH.exists():
        return DEFAULT_URL
    try:
        config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {CONFIG_PATH}: {exc}") from exc
    url = str(config.get("url", "")).strip()
    return url or DEFAULT_URL


def main():
    all_rows = []
    seen = set()
    headers = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        url = load_url()
        print(f"Opening {url}")
        page.goto(url, wait_until="networkidle")
        try:
            print("Switching to 'Deelnemers' tab...")
            page.locator("a.a-RDS-link:has-text('Deelnemers')").first.click(timeout=5000)
            page.wait_for_timeout(500)
            print("Clicking 'Open lijst'...")
            page.locator("div.buttonAction:has-text('Open lijst')").first.click(timeout=5000)
            page.wait_for_load_state("networkidle")
        except PlaywrightTimeoutError:
            print("Did not find tab or 'Open lijst' button; continuing.")
            pass

        table = pick_table(page)
        try:
            wait_for_open_list_to_resolve(page, table)
        except PlaywrightTimeoutError:
            print("Participants list load wait timed out; continuing.")
            pass
        headers = extract_headers(table)
        if headers:
            print(f"Detected {len(headers)} columns.")

        previous_first_row = None
        for page_index in range(1, MAX_PAGES + 1):
            rows = extract_rows(table)
            if rows:
                previous_first_row = rows[0]
            print(f"Page {page_index}: {len(rows)} rows")
            for row in rows:
                key = tuple(row)
                if key in seen:
                    continue
                seen.add(key)
                all_rows.append(row)

            next_button = find_next_button(page)
            if next_button:
                print("Paginating via 'Volgende' link...")
                next_button.click()
                wait_for_table_change(page, table, previous_first_row)
                continue

            pagination_select = find_pagination_select(page)
            if pagination_select:
                next_value = paginate_via_select(pagination_select)
                if not next_value:
                    break
                print("Paginating via page selector...")
                pagination_select.select_option(next_value)
                wait_for_table_change(page, table, previous_first_row)
                continue

            break

        browser.close()

    if not headers and all_rows:
        headers = [f"col_{i+1}" for i in range(len(all_rows[0]))]

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if headers:
            writer.writerow(headers)
        writer.writerows(all_rows)

    print(f"Wrote {len(all_rows)} rows to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
