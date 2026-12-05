# Phase 2 in a browser, model replayed: @ a step, change it, read the draft, reject, accept, undo.
import copy
import re
from collections.abc import Iterator
from typing import Any

import pytest
from playwright.sync_api import Page, expect, sync_playwright

from api.agent.ask.replay import scripted
from e2e.conftest import PASSPHRASE, wipe
from e2e.test_phase1 import BUILD_MS, FILES, FIXTURES, NOTE, WAIT_MS

CHANGE = "Use 2026Q3 instead of 2026Q2"


def turns(name: str, args: dict[str, Any], reply: str) -> None:
    use = {"type": "tool_use", "id": "tu_1", "name": name, "input": args}
    scripted.load(
        [
            {"content": [use], "stop_reason": "tool_use"},
            {"content": [{"type": "text", "text": reply}], "stop_reason": "end_turn"},
        ]
    )


def q3_change() -> dict[str, Any]:
    s2 = copy.deepcopy(NOTE["steps"][1])
    for part in s2["parts"]:
        part["sql"] = part["sql"].replace("2026Q2", "2026Q3")
        part["line"] = part["line"] and part["line"].replace("2026Q2", "2026Q3")
    empty: dict[str, Any] = {k: [] for k in ("delete_steps", "put_outputs", "delete_outputs")}
    rest: dict[str, Any] = {k: [] for k in ("put_checks", "delete_checks", "put_assumptions")}
    return {"say": "Q3 now.", "put_steps": [{"step": s2, "after": ""}], **empty, **rest}


def ask(page: Page, words: str) -> None:
    page.locator("#composer textarea").fill(words)
    page.locator("#send").click()


@pytest.fixture(scope="module")
def page(base_url: str) -> Iterator[Page]:
    wipe()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        # Wide enough for the agent, the page and Details at once: narrower, the agent folds while
        # Details is open (design/src/g_app.jsx), and Accept and Reject fold with it.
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


def test_at_a_step_then_a_change_comes_back_as_a_draft(page: Page) -> None:
    page.hover('[data-el="s2"]')
    page.locator('[data-el="s2"] button.ask:not(.more)').click()
    expect(page.locator("#att")).to_contain_text("Step:")
    turns("change_note", q3_change(), "Changed the quarter to 2026Q3. It waits as a draft.")
    ask(page, CHANGE)
    expect(page.locator("#tray")).to_be_visible(timeout=BUILD_MS)
    expect(page.locator('[data-el="s2"]')).to_have_class(re.compile(r"\bpend modified\b"))
    expect(page.locator('[data-el="s2"]')).to_contain_text("was 256")
    expect(page.locator('[data-el="o1"]')).to_contain_text("was 912")
    expect(page.locator("#state")).to_contain_text("a draft waits")


def test_how_shows_the_line_before_and_after(page: Page) -> None:
    page.click('[data-el="s2"]')
    expect(page.locator("#strip")).to_contain_text("Modified in this draft")
    page.locator(".how-line.modified").first.click()
    expect(page.locator(".codewrap.diff .cl.del")).to_contain_text("2026Q2")
    expect(page.locator(".codewrap.diff .cl.add")).to_contain_text("2026Q3")


def test_reject_puts_everything_back(page: Page) -> None:
    page.locator("#reject").click()
    expect(page.locator("#tray")).to_have_count(0)
    expect(page.locator('[data-el="s2"]')).to_contain_text("256 rows")
    expect(page.locator('[data-el="s2"]')).not_to_contain_text("was")


def test_accept_makes_it_current_and_undo_goes_back(page: Page) -> None:
    turns("change_note", q3_change(), "Changed the quarter again.")
    ask(page, CHANGE)
    expect(page.locator("#accept")).to_be_visible(timeout=BUILD_MS)
    page.locator("#accept").click()
    expect(page.locator("#tray")).to_have_count(0)
    expect(page.locator("#state")).to_contain_text("Version 3")  # 2 was the rejected draft
    expect(page.locator('[data-el="s2"]')).not_to_contain_text("256")
    page.locator("#undo").click()
    expect(page.locator("#state")).to_contain_text("Version 1")
    expect(page.locator('[data-el="s2"]')).to_contain_text("256 rows")
