# The 8 Dec gaps in a browser, model replayed: × with Undo, marks kept after Accept, the table
# filling the page, the wide agent closing Details, and a reply drawn as paragraphs and a list.
import re
from collections.abc import Iterator

import pytest
from playwright.sync_api import Page, expect, sync_playwright

from api.agent.ask.replay import scripted
from e2e.conftest import PASSPHRASE, wipe
from e2e.test_phase1 import BUILD_MS, FILES, FIXTURES, NOTE, WAIT_MS
from e2e.test_phase2 import CHANGE, ask, q3_change, turns

UNUSED = "Factory leg costs.csv"  # the sample note reads the other three


def reply(text: str) -> None:
    scripted.load([{"content": [{"type": "text", "text": text}], "stop_reason": "end_turn"}])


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
        files = [str(FIXTURES / name) for name in [*FILES, UNUSED]]
        opened.set_input_files("input[type=file]", files)
        expect(opened.locator('[data-el="t_factory_leg_costs"]')).to_be_visible()
        turns("save_note", NOTE, "Built.")
        ask(opened, "Price each ocean carrier.")
        expect(opened.locator('[data-el="o1"]')).to_contain_text("912", timeout=BUILD_MS)
        yield opened
        browser.close()


def test_a_table_a_step_reads_cannot_be_deleted(page: Page) -> None:
    page.hover('[data-el="t_ocean_freight_rates"]')
    cross = page.locator("#rm-t_ocean_freight_rates")
    expect(cross).to_have_class(re.compile(r"\boff\b"))
    cross.hover()
    expect(
        page.get_by_text(re.compile(r"reads? this table. Change or remove (it|them) first"))
    ).to_be_visible()


def test_a_table_no_step_reads_is_deleted_with_undo(page: Page) -> None:
    page.hover('[data-el="t_factory_leg_costs"]')
    page.locator("#rm-t_factory_leg_costs").click()
    expect(page.locator('[data-el="t_factory_leg_costs"]')).to_have_count(0)
    page.locator("#toast-undo").click()
    expect(page.locator('[data-el="t_factory_leg_costs"]')).to_be_visible()


def test_a_failing_check_row_follows_back(page: Page) -> None:
    """c3 fails on COSCO, ONE and MSC at MYPKG: 4 sailings each, no rate (POC-PLAN 3.8 G6)."""
    page.click('[data-el="c3"]')
    page.locator("#bottom table.pv tbody tr").first.click()
    page.locator("#follow-btn").click()
    expect(page.locator("#follow")).to_contain_text("Following 1 row of")
    expect(page.locator('[data-el="s1"]')).to_contain_text("4 of 312 rows")
    expect(page.locator('[data-el="s2"]')).to_contain_text("0 of 256 rows")
    expect(page.locator('[data-el="t_sailing_schedule"]')).to_contain_text("Not followed")
    expect(page.locator('[data-el="s5"]')).to_contain_text("Not read by the check")
    page.locator("#follow-stop").click()


def test_every_row_of_a_check_follows_back_with_its_line(page: Page) -> None:
    page.click('[data-el="c3"]')
    page.locator("#follow-all").click()
    expect(page.locator("#follow")).to_contain_text("every row that breaks it")
    expect(page.locator('[data-el="s1"]')).to_contain_text("12 of 312 rows")
    page.click('[data-el="s1"]')
    page.locator("#tt-filter").click()
    expect(page.locator("#tt-line")).to_contain_text("Rows behind the 3 rows that break")
    page.keyboard.press("Escape")
    page.locator("#follow-stop").click()


def test_after_accept_the_marks_stay_until_cleared(page: Page) -> None:
    turns("change_note", q3_change(), "Changed the quarter to 2026Q3.")
    ask(page, CHANGE)
    expect(page.locator("#accept")).to_be_visible(timeout=BUILD_MS)
    page.locator("#accept").click()
    expect(page.locator("#tray")).to_have_count(0)
    expect(page.locator("#fresh")).to_contain_text("in version 2, marked on the cards")
    expect(page.locator('[data-el="s2"]')).to_have_class(re.compile(r"\bpend modified\b"))
    expect(page.locator('[data-el="s2"] .px-new')).to_have_text("new")
    page.locator("#fresh-clear").click()
    expect(page.locator("#fresh")).to_have_count(0)
    expect(page.locator('[data-el="s2"]')).not_to_have_class(re.compile(r"\bpend\b"))


def test_the_table_fills_the_page_and_esc_brings_it_back(page: Page) -> None:
    page.click('[data-el="o1"]')
    page.locator("#bot-max").click()
    expect(page.locator(".center.tb-max")).to_have_count(1)
    page.keyboard.press("Escape")
    expect(page.locator(".center.tb-max")).to_have_count(0)


def test_widening_the_agent_closes_details_when_three_do_not_fit(page: Page) -> None:
    page.click('[data-el="o1"]')
    expect(page.locator("#details")).to_be_visible()
    page.locator("#agent-wide").click()
    expect(page.locator("#details")).to_have_count(0)
    page.locator("#agent-wide").click()  # back to narrow for the tests after


def test_a_reply_is_drawn_as_paragraphs_and_a_list(page: Page) -> None:
    reply("It covers two things.\n\n- **Stock date:** the last day\n- **Window:** 30 days")
    ask(page, "What does it cover?")
    last = page.locator(".msg .reply").last
    expect(last.locator("li")).to_have_count(2, timeout=BUILD_MS)
    expect(last.locator("li b").first).to_have_text("Stock date:")
    expect(last.locator("p")).to_have_text("It covers two things.")


def test_a_visual_is_previewed_renamed_clicked_and_removed_with_undo(page: Page) -> None:
    page.click('[data-el="o1"]')
    page.locator("#bt-explore").click()
    page.locator("#add-visual").click()
    expect(page.locator("#vis-preview .px-bar-row").first).to_be_visible()  # drawn while picking
    page.locator("#vis-save").click()
    card = page.locator("#explore .px-vis[data-vis]")
    expect(card).to_have_count(1)
    expect(card).to_have_class(re.compile(r"\bnew\b"))
    page.locator("#add-visual").click()
    expect(page.locator("#vis-form")).to_contain_text("Already here as")
    expect(page.locator("#vis-save")).to_be_disabled()
    page.get_by_role("button", name="Cancel").click()
    card.locator(".editable").click()
    card.locator("input.edit-in").fill("Carriers in the output")
    page.keyboard.press("Enter")
    expect(card).to_contain_text("Carriers in the output")
    card.locator(".px-bar-row").first.click()
    expect(page.locator("#bt-data")).to_have_class(re.compile(r"\bon\b"))
    expect(page.locator("#tt-filter")).to_have_class(re.compile(r"\bon\b"))
    page.locator("#bt-explore").click()
    page.locator("#explore .px-vis[data-vis]").hover()
    page.locator("#explore .vis-x").click()
    expect(page.locator("#explore .px-vis[data-vis]")).to_have_count(0)
    page.locator("#toast-undo").click()
    expect(page.locator("#explore .px-vis[data-vis]")).to_contain_text("Carriers in the output")


def added_then_undone(page: Page, before: int) -> None:
    """Add the check on the form, see its card, then Undo takes it away (G12)."""
    page.locator("#ck-add").click()
    expect(page.locator("#toast")).to_contain_text("Check added")
    expect(page.locator('[data-el^="c"]')).to_have_count(before + 1)
    expect(page.locator("#fresh")).to_have_count(0)  # the builder's own add leaves no marks
    page.locator("#toast-undo").click()
    expect(page.locator('[data-el^="c"]')).to_have_count(before)


def test_a_check_from_a_column_a_bar_and_a_filter(page: Page) -> None:
    page.click('[data-el="o1"]')
    before = page.locator('[data-el^="c"]').count()
    page.locator("#bt-explore").click()
    page.locator("#explore [id^=ck-col-]").first.click()
    expect(page.locator("#ck-s-filled")).to_contain_text("passes now")
    page.locator("#ck-s-filled").click()
    expect(page.locator("#ck-result")).to_contain_text("Passes on the rows as they are")
    added_then_undone(page, before)

    page.locator("#explore [id^=vck-]").first.click()  # the bar kept from the visual test
    page.locator("#vck-val").fill("1")
    expect(page.locator("#ck-result")).to_contain_text("Passes")
    added_then_undone(page, before)

    page.locator("#explore .px-bar-row").first.click()  # filters the Data tab to one carrier
    page.locator("#tt-filter").click()
    page.locator("#lens-check").click()
    expect(page.locator("#ck-result")).to_contain_text("Fails now on")
    expect(page.locator("#ck-title")).to_have_value(re.compile(r"^No row where "))
    added_then_undone(page, before)


def test_fewer_steps_builds_a_note_that_only_checks(page: Page) -> None:
    page.locator("#notes-btn").click()
    page.locator("#new-note").click()
    expect(page.locator('[data-el="o1"]')).to_have_count(
        0
    )  # the new note is open: tables are its own
    page.set_input_files("input[type=file]", [str(FIXTURES / "Container options.csv")])
    expect(page.locator('[data-el="t_container_options"]')).to_contain_text("1,347")
    page.locator("#steps-fewest").click()
    only = {
        "title": "Container sizes",
        "steps": [
            {
                "id": "s1",
                "table": "sizes",
                "title": "Read the container options",
                "tag": "clean",
                "parts": [{"line": None, "sql": "select * from container_options"}],
            }
        ],
        "outputs": [],
        "checks": [
            {
                "id": "c1",
                "on": "s1",
                "title": "Every option has a size",
                "sql": "select * from sizes where container_size is null",
            }
        ],
        "assumptions": [],
    }
    turns("save_note", only, "Checked it.")
    ask(page, "Does every container option have a size?")
    expect(page.locator('[data-el="c1"]')).to_be_visible(timeout=BUILD_MS)
    expect(page.locator("#steps-mode input[value=fewest]")).to_be_checked()
    expect(page.locator(".msg.me").last).to_contain_text("Fewer steps")
    sent = scripted.calls[0]["messages"][0]["content"][0]["text"]
    assert '"steps":"fewest"' in sent
