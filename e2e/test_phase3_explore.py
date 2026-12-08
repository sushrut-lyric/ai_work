# Phase 3 in a browser, model replayed: Explore (F15, F20), your SQL (F16), Find, large note (F17).
import copy
import time
from collections.abc import Iterator
from typing import Any

import pytest
from playwright.sync_api import Page, expect, sync_playwright

from api.agent.ask.replay import scripted
from e2e.conftest import PASSPHRASE, wipe
from e2e.test_phase1 import BUILD_MS, FILES, FIXTURES, NOTE, WAIT_MS
from e2e.test_phase2 import ask, turns

# cases.json Q1: the same 912 rows as the base note, as one query a builder would paste
Q1 = "\n".join(
    [
        "WITH sched AS (",
        "  SELECT CASE carrier WHEN 'CMDU' THEN 'CMA_CGM' WHEN 'MAEU' THEN 'Maersk'",
        "         ELSE carrier END AS carrier,",
        "         CASE pol WHEN 'KHKOS' THEN 'KHSHV' WHEN 'IDSEM' THEN 'IDSRG'",
        "         WHEN 'CNQIN' THEN 'CNTAO' ELSE pol END AS pol",
        "  FROM sailing_schedule)",
        "SELECT r.carrier, r.container_size, c.asset_id AS asset, r.pol AS port,",
        "       round(r.ocean_p2p * 1.33, 2) AS cost_usd",
        "FROM ocean_freight_rates r",
        "JOIN container_options c",
        "  ON c.container_size = r.container_size AND c.packaging_type = r.cargo_type",
        "WHERE r.atd_quarter = '2026Q2' AND r.cargo_type = 'DRY' AND r.carrier IS NOT NULL",
        "  AND EXISTS (SELECT 1 FROM sched s WHERE s.pol = r.pol AND s.carrier = r.carrier)",
    ]
)
LARGE = 40  # the gate: a note this long opens with its groups closed, fast
OPEN_MS = 2_000


def use(name: str, args: dict[str, Any], id: str) -> dict[str, Any]:
    return {
        "content": [{"type": "tool_use", "id": id, "name": name, "input": args}],
        "stop_reason": "tool_use",
    }


def said(text: str) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "stop_reason": "end_turn"}


def large_note() -> dict[str, Any]:
    """The base note and 35 more steps, each reading the one before: 40 steps, two groups."""
    note = copy.deepcopy(NOTE)
    before = note["steps"][-1]["table"]
    for n in range(len(note["steps"]) + 1, LARGE + 1):
        table = f"copy_{n}"
        sql = f"SELECT *\nFROM {before}"
        note["steps"].append(
            {
                "id": f"s{n}",
                "table": table,
                "title": f"Copy {n}",
                "tag": "clean",
                "parts": [{"line": None, "sql": sql}],
            }
        )
        before = table
    return note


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
        yield opened
        browser.close()


def test_a_pasted_query_is_built_and_said_to_give_the_same_rows(page: Page) -> None:
    page.locator("#own-sql").click()
    expect(page.locator("#composer textarea")).to_have_value("Here is my SQL:\n\n")
    scripted.load(
        [
            use("save_note", NOTE, "tu_1"),
            use("compare_with_query", {"sql": " ".join(Q1.split()), "output": "o1"}, "tu_2"),
            said("Built from your query, in five steps."),
        ]
    )
    ask(page, "Here is my SQL:\n\n" + Q1)
    expect(page.locator("#own-same")).to_contain_text(
        "Same rows as your query: 912 of 912", timeout=BUILD_MS
    )
    expect(page.locator('[data-el="o1"]')).to_contain_text("912")


def test_explore_shows_each_column_on_an_input_and_on_the_output(page: Page) -> None:
    page.click('[data-el="t_container_options"]')
    page.locator("#bt-explore").click()
    expect(page.locator("#vis-columns")).to_contain_text("1,347 rows")
    expect(page.locator("#vis-columns")).to_contain_text("container_size")
    page.click('[data-el="o1"]')
    page.locator("#bt-explore").click()
    columns = page.locator("#vis-columns")
    expect(columns).to_contain_text("912 rows")
    expect(columns).to_contain_text("cost_usd")


def add(page: Page, picks: dict[str, str]) -> None:
    page.locator("#add-visual").click()
    for key, value in picks.items():
        page.locator(f"#vis-{key}").select_option(value)
    page.locator("#vis-save").click()


def test_the_three_visuals_give_the_numbers_of_the_answer_key(page: Page) -> None:
    add(page, {})  # the form starts on a bar of rows by the first text column: carrier
    expect(page.locator("#explore")).to_contain_text("Rows by carrier")
    expect(page.locator("#explore .px-bar-row").first).to_contain_text("Hapag-Lloyd")
    expect(page.locator("#explore .px-bar-row").first).to_contain_text("168")
    add(page, {"kind": "kpi", "agg": "avg"})
    expect(page.locator("#explore .px-kpi")).to_have_text("3031.47")
    add(page, {"kind": "pivot", "agg": "avg", "by": "port", "across": "container_size"})
    pivot = page.locator("#explore [data-vis]").last
    expect(pivot.locator("tbody tr").first).to_contain_text("BDCGP")
    expect(pivot.locator("tbody tr").first).to_contain_text("2197.69")


def test_undo_takes_a_visual_away_again(page: Page) -> None:
    before = page.locator("#explore [data-vis]").count()
    add(page, {"kind": "kpi", "agg": "max"})
    expect(page.locator("#explore [data-vis]")).to_have_count(before + 1)
    page.locator("#toast-undo").click()
    expect(page.locator("#explore [data-vis]")).to_have_count(before)


def test_a_chart_asked_of_the_agent_makes_no_version(page: Page) -> None:
    bar = {
        "on": "o1",
        "title": "Rows by port",
        "kind": "bar",
        "agg": "count",
        "measure": "",
        "by": "port",
        "across": "",
    }
    turns("save_visuals", {"visuals": [bar]}, "Added a bar of rows by port.")
    ask(page, "Show me a bar of rows by port.")
    expect(page.locator("#visuals-added")).to_contain_text(
        "Nothing in the note changed", timeout=BUILD_MS
    )
    expect(page.locator("#state")).to_contain_text("Version 1")
    expect(page.locator("#bt-explore")).to_have_class("px-tab on")  # the page shows it where it is
    expect(page.locator("#explore")).to_contain_text("Rows by port")


def test_find_opens_a_card_in_a_closed_group(page: Page) -> None:
    # The note has one group, so there is no Collapse all: fold it from its head
    page.locator(".g-block.open .g-label").first.click(position={"x": 4, "y": 8})
    expect(page.locator('[data-el="s3"]')).to_have_count(0)
    page.locator("#find-btn").click()
    page.locator("#find").fill("rates_by_container")
    page.get_by_role("option", name="Table · rates_by_container").click()
    expect(page.locator('[data-el="s3"]')).to_be_visible()
    expect(page.locator("#details")).to_contain_text("rates_by_container")


def test_a_large_note_opens_with_its_groups_closed(page: Page) -> None:
    page.locator("#notes-btn").click()
    page.locator("#new-note").click()  # save_note builds only a note with nothing in it yet
    expect(page.locator(".k-facts")).to_contain_text("A new note")  # with its own tables (G4)
    page.set_input_files("input[type=file]", [str(FIXTURES / name) for name in FILES])
    expect(page.locator(".k-facts")).to_contain_text("Nothing is built yet")
    turns("save_note", large_note(), "Built.")
    ask(page, "Price each ocean carrier, then copy the output 35 times.")
    expect(page.locator(".k-facts")).to_contain_text("40 steps", timeout=BUILD_MS)
    started = time.monotonic()
    page.reload()
    expect(page.locator(".k-facts")).to_contain_text("40 steps")
    expect(page.locator("#expand-all")).to_have_text("Expand all")
    assert time.monotonic() - started < OPEN_MS / 1000
    expect(page.locator('[data-el="s40"]')).to_have_count(0)
