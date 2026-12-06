# Phase 4 in a browser, model replayed: Left out (F22), follow a row (F21), the table tools (F21b),
# versions (F23).
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect, sync_playwright

from e2e.conftest import PASSPHRASE, wipe
from e2e.test_phase1 import BUILD_MS, FILES, FIXTURES, NOTE, WAIT_MS
from e2e.test_phase2 import CHANGE, ask, q3_change, turns

# cases.json phase_4: the first row of the output, followed back
ROW = {"carrier": "Maersk", "container_size": "20GP", "asset": "20GP_DRY_KH01", "port": "IDSRG"}


@pytest.fixture(scope="module")
def page(base_url: str) -> Iterator[Page]:
    wipe()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        opened = browser.new_page(viewport={"width": 1600, "height": 900}, accept_downloads=True)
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


def filter_on(page: Page, rules: dict[str, str]) -> None:
    """The Filter pop: one rule per column, each "is" its value, then Apply."""
    page.locator("#tt-filter").click()
    pop = page.locator(".tt-pop")
    for n, (column, value) in enumerate(rules.items()):
        if n:
            pop.locator('button[title="Add a rule"]').click()
        rule = pop.locator(".tt-rule:not(.tt-locked)").nth(n)
        rule.locator("select").first.select_option(column)
        rule.locator("input").fill(value)
    pop.locator(".tt-apply").click()


def test_f22_left_out_names_the_624_rows_of_the_step_before(page: Page) -> None:
    page.click('[data-el="s4"]')
    page.locator("#bt-left").click()
    left = page.locator("#left-out")
    left.locator("button", has_text="Match rates to containers").click()
    expect(left).to_contain_text("624 rows of Match rates to containers have no row")
    expect(left).to_contain_text("Compared on carrier, pol, container_size, ocean_p2p, asset")
    left.locator("button", has_text="Fix carrier").click()  # read only inside EXISTS
    expect(left).to_contain_text("cannot be matched here")


def test_f21_the_first_output_row_follows_back_as_the_answer_key_says(page: Page) -> None:
    page.click('[data-el="o1"]')
    filter_on(page, ROW)
    expect(page.locator("#bottom")).to_contain_text("1 row matches")
    page.locator("#bottom table.pv tbody tr").first.click()
    page.locator("#follow-btn").click()
    expect(page.locator("#follow")).to_contain_text("Following 1 row of")
    for card, fact in [
        ("s4", "1 of"),
        ("s3", "1 of"),
        ("s2", "1 of"),
        ("t_container_options", "1 of 1,347 rows"),
        ("t_ocean_freight_rates", "4 of 1,184 rows"),
        ("s1", "Not followed"),
        ("t_sailing_schedule", "Not followed"),
        ("o1", "The row you follow"),
    ]:
        expect(page.locator(f'[data-el="{card}"] .r2')).to_contain_text(fact)
    page.click('[data-el="t_ocean_freight_rates"]')
    expect(page.locator("#bottom")).to_contain_text("4 rows this row came from")
    expect(page.locator("#bottom table.pv tbody tr")).to_have_count(4)
    page.click('[data-el="t_sailing_schedule"]')
    expect(page.locator("#bottom")).to_contain_text("is not followed into")
    page.locator("#follow-stop").click()
    expect(page.locator("#follow")).to_have_count(0)
    expect(page.locator('[data-el="t_ocean_freight_rates"] .r2')).to_contain_text("1,184 rows")


def test_f21b_a_filter_counts_sorts_follows_and_downloads(page: Page, tmp_path: Path) -> None:
    page.click('[data-el="o1"]')
    filter_on(page, {"carrier": "Hapag-Lloyd"})
    bottom = page.locator("#bottom")
    expect(bottom).to_contain_text("168 rows match")
    expect(page.locator("#tt-filter")).to_contain_text("(1)")
    with page.expect_download() as got:
        page.locator("#tt-down").click()
    file = tmp_path / "rows.csv"
    got.value.save_as(file)
    lines = file.read_text().splitlines()
    assert lines[0] == "carrier,container_size,asset,port,cost_usd" and len(lines) == 169
    page.locator("#follow-filter").click()
    expect(page.locator("#follow")).to_contain_text("Following 168 rows of")
    expect(page.locator("#follow")).to_contain_text("carrier is Hapag-Lloyd")
    page.click('[data-el="s2"]')
    expect(bottom).to_contain_text("these rows came from")
    expect(page.locator("#tt-filter")).to_contain_text("(1)")  # carrier, locked from the follow
    page.locator("#follow-stop").click()
    expect(page.locator("#follow")).to_have_count(0)


def test_f21b_nothing_matches_and_make_it_a_step_fills_the_box(page: Page) -> None:
    page.click('[data-el="o1"]')
    filter_on(page, {"carrier": "Nobody"})
    expect(page.locator("#bottom")).to_contain_text("No rows match the filters")
    page.locator("#tt-none-clear").click()
    expect(page.locator("#bottom")).to_contain_text("912 rows")
    filter_on(page, {"port": "IDSRG"})
    page.locator("#tt-filter").click()
    page.locator("#lens-keep").click()
    expect(page.locator("#composer textarea")).to_have_value(
        'Add a step after "Ocean carriers, priced" that keeps only the rows where port is IDSRG.'
    )


def test_f23_an_older_version_is_current_again_and_nothing_is_deleted(page: Page) -> None:
    turns("change_note", q3_change(), "Changed the quarter to 2026Q3.")
    ask(page, CHANGE)
    expect(page.locator("#accept")).to_be_visible(timeout=BUILD_MS)
    page.locator("#accept").click()
    expect(page.locator("#state")).to_contain_text("Version 2")
    expect(page.locator('[data-el="s2"]')).not_to_contain_text("256 rows")
    page.locator("#versions-btn").click()
    menu = page.locator("#versions")
    expect(menu.locator(".px-ver")).to_have_count(2)
    expect(menu.locator(".px-ver").first).to_contain_text("Version 2 · current")
    expect(menu.locator(".px-ver").first).to_contain_text(CHANGE)
    expect(menu.locator(".px-ver").nth(1)).to_contain_text("Price each ocean carrier.")
    page.locator("#current-1").click()
    expect(page.locator("#state")).to_contain_text("Version 1")
    expect(page.locator('[data-el="s2"]')).to_contain_text("256 rows")
    expect(page.locator("#made-current")).to_contain_text("Version 1 is current again")
    page.locator("#versions-btn").click()
    expect(page.locator("#versions .px-ver")).to_have_count(2)  # version 2 is still listed
    expect(page.locator("#current-2")).to_be_visible()
    page.locator("#undo").click()  # on the Make current message: back to where you were
    expect(page.locator("#state")).to_contain_text("Version 2")
