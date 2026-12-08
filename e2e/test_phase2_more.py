# M8 in a browser, model replayed: Add table through the dialog, slots, menus, rename, remove a
# check, resize, Plan first, and a second note.
import re
from collections.abc import Iterator

import pytest
from playwright.sync_api import Page, expect, sync_playwright

from e2e.conftest import PASSPHRASE, wipe
from e2e.test_phase1 import BUILD_MS, FILES, FIXTURES, NOTE, WAIT_MS
from e2e.test_phase2 import ask, turns

LEGS = "Factory leg costs.csv"


def box(page: Page) -> str:
    return page.locator("#composer textarea").input_value()


def clear_box(page: Page) -> None:
    page.locator("#composer textarea").fill("")
    for chip in page.locator("#att .ba-chip").all():
        chip.click()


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


def test_add_table_opens_the_file_dialog_and_loads_the_file(page: Page) -> None:
    with page.expect_file_chooser() as chooser:
        page.locator("#add-table").click()
    chooser.value.set_files(str(FIXTURES / LEGS))
    expect(page.locator('[data-el="t_factory_leg_costs"]')).to_contain_text("54 rows")


def test_f9_add_output_prefills_the_box_with_the_group_and_its_chips(page: Page) -> None:
    expect(page.locator("#add-step-g1")).to_be_visible()
    page.locator("#add-out-g1").click()
    assert box(page) == "Add an output: "
    expect(page.locator("#att")).to_contain_text("Group: Ocean carriers")
    expect(page.locator(".qp .chipbtn")).to_have_count(3)
    clear_box(page)


def test_f9_a_card_menu_prefills_an_ask_with_the_card(page: Page) -> None:
    page.hover('[data-el="s2"]')
    page.locator('[id="more-c:s2"]').click()
    page.locator(".menu .mi", has_text="Delete").click()
    assert box(page).startswith('Delete the step "')
    expect(page.locator("#att")).to_contain_text("Step:")
    clear_box(page)


def test_f10_rename_the_note_then_undo(page: Page) -> None:
    title = NOTE["title"]
    page.locator("#note-title").click()
    page.locator("#note-title-in").fill("Carrier costs")
    page.keyboard.press("Enter")
    expect(page.locator("#title h1")).to_contain_text("Carrier costs")
    expect(page.locator("#state")).to_contain_text("Version 1")  # a name makes no version
    page.locator("#toast-undo").click()
    expect(page.locator("#title h1")).to_contain_text(title)


def test_remove_a_check_then_undo(page: Page) -> None:
    page.hover('[data-el="c2"]')
    page.locator('[id="more-c:c2"]').click()
    page.locator(".menu .mi", has_text="Remove").click()
    expect(page.locator('[data-el="c2"]')).to_have_count(0)
    expect(page.locator("#state")).to_contain_text("Version 2")
    page.locator("#toast-undo").click()
    expect(page.locator('[data-el="c2"]')).to_be_visible()
    expect(page.locator("#state")).to_contain_text("Version 1")


def test_the_agent_resizes_by_its_edge_and_double_click_puts_it_back(page: Page) -> None:
    edge = page.locator("#split-agent").bounding_box()
    assert edge is not None
    x, y = edge["x"] + edge["width"] / 2, edge["y"] + 200
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 120, y, steps=4)
    page.mouse.up()
    wide = page.locator("#agent").bounding_box()
    assert wide is not None and wide["width"] > 440
    page.locator("#split-agent").dblclick()
    expect(page.locator("#agent")).to_have_attribute("style", re.compile(r"width: 360px"))


def test_f11_f12_a_new_note_planned_first_then_built_then_deleted(page: Page) -> None:
    page.locator("#notes-btn").click()
    page.locator("#new-note").click()
    expect(page.locator("#state")).to_contain_text("New note")  # a new note has its own tables (G4)
    page.set_input_files("input[type=file]", [str(FIXTURES / name) for name in FILES])
    expect(page.locator("#state")).to_contain_text(f"{len(FILES)} tables, nothing built")
    page.get_by_text("Plan first", exact=True).click()  # the switch draws over a hidden checkbox
    expect(page.locator("#plan-first")).to_be_checked()
    turns("save_note", NOTE, "Here is the plan.")
    ask(page, "Price each ocean carrier.")
    expect(page.locator("#build-it")).to_be_visible(timeout=BUILD_MS)
    expect(page.locator("#state")).to_contain_text("A plan, nothing run")
    expect(page.locator('[data-el="s1"]')).to_have_class(re.compile(r"\bplan\b"))
    page.locator("#build-it").click()
    expect(page.locator('[data-el="o1"]')).to_contain_text("912", timeout=BUILD_MS)
    page.locator("#notes-btn").click()
    page.locator("#delete-note").click()
    expect(page.locator("#state")).to_contain_text("Version 1")
    expect(page.locator("#title h1")).to_contain_text(NOTE["title"])
