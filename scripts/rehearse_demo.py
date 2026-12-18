"""Verify the offline portfolio walkthrough against a running local app."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import Page, expect, sync_playwright

OUTPUT = Path(".local/demo")


def rehearse(page: Page, url: str) -> None:
    def click(label: str) -> None:
        page.get_by_role("button", name=label, exact=True).click()

    def select_case(title: str, expected: str) -> None:
        page.locator("button.trialLine").filter(has_text=title).click()
        expect(page.locator(".trialDetail h2")).to_have_text(title)
        expect(page.locator(".trialDetail section")).to_contain_text(expected)

    page.goto(url)
    expect(page.locator(".node")).to_have_count(8)
    click("Trials")
    expect(page.locator(".trialDetail h2")).to_have_text("Core upgrade")
    expect(page.locator(".trialDetail section")).to_contain_text("2 failed")
    click("Explorer")
    click("Runtime report")
    click("Compare")
    expect(page.get_by_text("Blocked · 3")).to_be_visible()
    page.locator(".reportRow summary").filter(has_text="idna").click()
    expect(
        page.get_by_text("weather-cli → requests → idna", exact=True)
    ).to_be_visible()
    click("View idna in graph")
    expect(page.locator(".node.selected")).to_be_focused()
    page.set_viewport_size({"width": 390, "height": 844})
    page.locator(".tree button").filter(has_text="idna").click()
    expect(page.locator("#package-details")).to_be_focused()
    page.locator("aside").screenshot(path=OUTPUT / "mobile-details.png")
    page.set_viewport_size({"width": 1200, "height": 900})
    click("Trials")
    expect(page.get_by_label("Run history")).to_have_value("")
    select_case("Baseline", "2 passed")
    select_case("Core upgrade", "2 failed")
    expect(page.locator(".trialDetail section")).to_contain_text("Installed")
    expect(page.locator(".trialDetail pre").first).to_contain_text("AssertionError")
    page.locator(".trialDetail summary").first.click()
    page.mouse.move(0, 0)
    page.locator(".trialGrid").screenshot(path=OUTPUT / "comparison.png")
    select_case("Core patch", "2 passed")
    select_case("Adapter upgrade", "2 passed")
    select_case("Upgrade both", "2 passed")
    select_case("No test suite", "0 passed")
    expect(page.locator(".trialDetail .outcome")).to_have_text("Untested")
    with page.expect_download() as save:
        page.get_by_role("link", name="Export evidence").click()
    assert json.loads(save.value.path().read_bytes()) == json.loads(
        Path("frontend/src/label-trials.json").read_bytes()
    )
    click("Historical backtest")
    page.get_by_label("Commit cutoff").select_option("1")
    page.locator(".replayInputs select").last.select_option("3.13")
    expect(page.locator(".replayStats")).to_contain_text("Python 3.13")
    expect(page.locator(".mismatch")).to_contain_text("2.0 / 1.0")
    with page.expect_download() as save:
        page.get_by_role("link", name="Export JSON").click()
    report = json.loads(save.value.path().read_bytes())
    assert report["checkpoint"]["commit"].startswith("c3da9e3")
    assert report["observation"]["runtime"] == "3.13"
    assert report["scores"]["installation_match"] == {
        "matched": 9,
        "scored": 9,
        "excluded": 0,
    }
    assert report["scores"]["compatibility_match"] == {
        "matched": 7,
        "scored": 8,
        "excluded": 1,
    }
    page.mouse.move(0, 0)
    page.locator('[role="table"]').screenshot(path=OUTPUT / "predictions.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, choices=(8000, 8040), default=8040)
    url = f"http://127.0.0.1:{parser.parse_args().port}"
    OUTPUT.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(
            viewport={"width": 1440, "height": 900}, device_scale_factor=2
        )
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.route(
            "**/*",
            lambda route: (
                route.continue_()
                if urlsplit(route.request.url).netloc == urlsplit(url).netloc
                else route.abort()
            ),
        )
        rehearse(page, url)
        assert not errors, errors
        browser.close()
        print("Demo passed. Three captures saved in", OUTPUT)
