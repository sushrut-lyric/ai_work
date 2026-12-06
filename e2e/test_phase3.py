# Phase 3 in a browser, model replayed: a draft compared with now (F13), and Run on new data (F14).
import copy
from collections.abc import Iterator
from typing import Any

import pytest
from playwright.sync_api import Page, expect, sync_playwright

from e2e.conftest import PASSPHRASE, wipe
from e2e.test_phase1 import BUILD_MS, FILES, FIXTURES, NOTE, WAIT_MS
from e2e.test_phase2 import ask, q3_change, turns

UPDATE = FIXTURES / "update" / "Ocean freight rates.csv"  # the rates a month later (cases.json N1)


def same_rows_change() -> dict[str, Any]:
    """A change to the SQL of step 2 that keeps every row: the comparison must say same."""
    s2 = copy.deepcopy(NOTE["steps"][1])
    s2["parts"][-1]["sql"] += " AND TRUE"
    change = q3_change()
    change["put_steps"] = [{"step": s2, "after": ""}]
    return change


@pytest.fixture(scope="module")
def page(base_url: str) -> Iterator[Page]:
    wipe()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        opened = browser.new_page(viewport={"width": 1600, "height": 900})
        opened.set_default_timeout(WAIT_MS)
        expect.set_options(timeout=WAIT_MS)
        opened.goto(base_url)
        opened.get_by_placeholder("Passphrase").fill(PASSPHRASE)
        opened.keyboard.press("Enter")
        opened.wait_for_load_state("networkidle")
        opened.set_input_files("input[type=file]", [str(FIXTURES / name) for name in FILES])
        expect(opened.locator('[data-el="t_container_options"]')).to_contain_text("1,347")
        turns("save_note", NOTE, "Built.")
        ask(opened, "Price each ocean carrier.")
        expect(opened.locator('[data-el="o1"]')).to_contain_text("912", timeout=BUILD_MS)
        yield opened
        browser.close()


def test_a_draft_that_keeps_the_rows_says_same_rows(page: Page) -> None:
    turns("change_note", same_rows_change(), "Simplified the filter. It waits as a draft.")
    ask(page, "Simplify the filter. Keep the result the same.")
    tray = page.locator("#tray")
    expect(tray).to_contain_text("same rows as now, 912 compared", timeout=BUILD_MS)
    page.locator("#reject").click()
    expect(page.locator("#tray")).to_have_count(0)


def test_a_draft_that_moves_rows_counts_them_and_shows_them_under_the_page(page: Page) -> None:
    turns("change_note", q3_change(), "Changed the quarter. It waits as a draft.")
    ask(page, "Use 2026Q3 instead of 2026Q2")
    expect(page.locator("#tray")).to_contain_text("rows only now", timeout=BUILD_MS)
    expect(page.locator('[data-el="o1"]')).to_contain_text("was 912")
    page.click('[data-el="o1"]')
    expect(page.locator("#sec-cmp")).to_contain_text("Compared with now")
    page.locator("#cmp-before").click()
    expect(page.locator("#bt-before")).to_have_class("px-tab on")
    expect(page.locator("#bottom table.pv tbody tr").first).to_be_visible()
    page.locator("#reject").click()
    expect(page.locator("#tray")).to_have_count(0)


def test_run_on_new_data_says_what_moved(page: Page) -> None:
    page.set_input_files("input[type=file]", [str(UPDATE)])
    expect(page.locator("#replace")).to_contain_text("Replace it?")
    page.locator("#replace-yes").click()
    expect(page.locator("#stale")).to_contain_text("Ocean freight rates changed since the last run")
    said = "Ocean freight rates replaced. The note is out of date"
    expect(page.get_by_text(said)).to_be_visible()
    page.locator("#run").click()
    ran = page.locator("#ran")
    expect(ran).to_contain_text("4 steps ran, 1 step did not need to", timeout=BUILD_MS)
    expect(ran).to_contain_text("Every cost is above zero: fails on 6 rows, was passing")
    expect(ran).to_contain_text("174 rows only in the last run, 174 only in this one")
    expect(page.locator("#stale")).to_have_count(0)
    expect(page.locator('[data-el="o1"]')).to_contain_text("rows changed")
