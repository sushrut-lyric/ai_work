# Phase 1 in a real browser, with the model's answers replayed: upload, ask, read, code, checks.
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Page, expect, sync_playwright

from api.agent.ask.replay import scripted
from e2e.conftest import PASSPHRASE

FIXTURES = Path(__file__).parent / "fixtures"
NOTE: dict[str, Any] = json.loads((FIXTURES / "base_note.json").read_text())
FILES = ["Sailing schedule.xlsx", "Ocean freight rates.csv", "Container options.csv"]
ASK = "Price each ocean carrier that actually sails this quarter, by port and container."
REPLY = "I built five steps. The third check found three carriers with no rate at their port."
WAIT_MS = 60_000  # every step of a page on the shared database is a few round trips
BUILD_MS = 240_000  # a build makes many more


@pytest.fixture(scope="module")
def page(base_url: str) -> Iterator[Page]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        opened = browser.new_page(viewport={"width": 1500, "height": 900})
        opened.set_default_timeout(WAIT_MS)
        expect.set_options(timeout=WAIT_MS)
        opened.goto(base_url)
        opened.get_by_placeholder("Passphrase").fill(PASSPHRASE)
        opened.keyboard.press("Enter")
        yield opened
        browser.close()


def test_f1_three_files_become_three_tables(page: Page) -> None:
    expect(page.get_by_text("Upload tables")).to_be_visible()
    page.wait_for_load_state("networkidle")  # signing in reloads the page. A file sent now is lost
    page.set_input_files("input[type=file]", [str(FIXTURES / name) for name in FILES])
    for table, rows in [("sailing_schedule", "312"), ("ocean_freight_rates", "1,184")]:
        expect(page.locator(f'[data-el="t_{table}"]')).to_contain_text(rows)
    expect(page.locator('[data-el="t_container_options"]')).to_contain_text("1,347")


def test_f2_an_ask_builds_five_steps_and_one_output(page: Page) -> None:
    save = {"type": "tool_use", "id": "tu_1", "name": "save_note", "input": NOTE}
    scripted.load(
        [
            {"content": [save], "stop_reason": "tool_use"},
            {"content": [{"type": "text", "text": REPLY}], "stop_reason": "end_turn"},
        ]
    )
    page.locator("#composer textarea").fill(ASK)
    page.locator("#send").click()
    expect(page.locator("#agent")).to_contain_text(REPLY, timeout=BUILD_MS)
    for step in NOTE["steps"]:
        expect(page.locator(f'[data-el="{step["id"]}"]')).to_be_visible()
    expect(page.locator('[data-el="o1"]')).to_contain_text("912")


def test_f3_pointing_draws_lines_and_a_click_opens_details(page: Page) -> None:
    sails = NOTE["steps"][3]
    page.hover(f'[data-el="{sails["id"]}"]')
    expect(page.locator("svg.links path.link").first).to_be_attached()
    page.click(f'[data-el="{sails["id"]}"]')
    expect(page.locator("#details .d-title")).to_contain_text(sails["title"])
    expect(page.locator("#bottom")).to_be_visible()


def test_f4_the_code_view_is_one_query_for_the_output(page: Page) -> None:
    page.locator(".mantine-SegmentedControl-label", has_text="Code").click()
    expect(page.locator(".sql-blk")).to_have_count(1)
    expect(page.locator(".sql-blk")).to_contain_text("WITH")
    page.locator(".mantine-SegmentedControl-label", has_text="Flow").click()


def test_f5_a_failed_check_shows_the_rows_that_break_it(page: Page) -> None:
    expect(page.locator('[data-el="c1"]')).to_contain_text("Passed")
    expect(page.locator('[data-el="c3"]')).to_contain_text("Failed · 3 rows")
    page.click('[data-el="c3"]')
    expect(page.locator("#bottom")).to_contain_text("Rows that break it")
