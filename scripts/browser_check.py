"""Exercise the built client against a real server and disposable SQLite database."""

import json
import os
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

from playwright.sync_api import expect, sync_playwright

if __package__ or TYPE_CHECKING:
    from .demo_server import demo_server
else:
    from demo_server import demo_server

channel = os.getenv("BROWSER_CHANNEL", "chrome")
if channel not in {"chrome", "msedge", "firefox", "webkit", "chromium"}:
    raise ValueError("Unsupported BROWSER_CHANNEL")
output = Path(".local") if channel == "chrome" else Path(".local") / channel
output.mkdir(parents=True, exist_ok=True)


def verify(url: str):
    with sync_playwright() as runtime:
        if channel in ("firefox", "webkit"):
            browser = getattr(runtime, channel).launch()
        else:
            browser = runtime.chromium.launch(channel=channel)
        print(f"Testing {channel} {browser.version}")
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "console",
            lambda msg: errors.append(msg.text) if msg.type == "error" else None,
        )
        page.set_default_timeout(4000)
        page.goto(url)

        def click(name):
            page.get_by_role("button", name=name, exact=True).click()

        def screenshot(name):
            page.screenshot(path=output / f"{name}.png", full_page=True)
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            audit(name)

        audited = []

        def audit(name):
            if not page.evaluate("Boolean(window.axe)"):
                page.add_script_tag(path="frontend/node_modules/axe-core/axe.min.js")
            violations = page.evaluate("""async () => (await axe.run()).violations.map(
              rule => [rule.id, rule.nodes.slice(0, 3).map(n => [n.target, n.failureSummary])])""")
            assert not violations, (name, violations)
            audited.append(name)

        expect(page.locator(".node")).to_have_count(8)
        checks = []

        def mock_runtime(route):
            check = route.request.post_data_json
            checks.append(check)
            route.fulfill(
                json={
                    **check,
                    "latest": "2.32.5",
                    "candidate": None,
                    "excluded": {"version": "2.32.5", "requires_python": [">=3.9"]},
                    "status": "blocked",
                    "reason": "Every matching stable release excludes this Python version.",
                    "source": "https://pypi.org/simple/requests/",
                    "retrieved": "2026-12-14T12:00:00Z",
                    "cached": False,
                    "skipped_files": 0,
                }
            )

        page.route("**/api/runtime", mock_runtime)
        screenshot("desktop")
        page.keyboard.press("Tab")
        expect(page.get_by_text("Skip to content")).to_be_focused()
        page.keyboard.press("Enter")
        expect(page.locator("main")).to_be_focused()
        search = page.get_by_label("Find package")
        search.fill("  CHARSET_NORMALIZER ")
        expect(page.locator(".searchFeedback")).to_contain_text("1 match")
        page.keyboard.press("Enter")
        expect(page.locator("#package-details")).to_be_focused()
        page.keyboard.press("Escape")
        expect(page.locator(".node.selected")).to_be_focused()
        page.keyboard.press("Home")
        expect(page.locator(".project.node")).to_be_focused()
        page.keyboard.press("ArrowRight")
        page.keyboard.press("Enter")
        expect(page.locator("#package-details")).to_be_focused()
        click("Back to packages")
        expect(page.locator(".node.selected")).to_be_focused()
        page.get_by_title("Zoom in").focus()
        for _ in range(6):
            page.keyboard.press("Enter")
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Shift+Tab")
        expect(page.locator(".node").last).to_be_focused()
        for key in ["Home", "End", "ArrowLeft"]:
            page.keyboard.press(key)
            page.wait_for_function("""() => {
              const n = document.activeElement.getBoundingClientRect()
              const box = document.querySelector('.canvas').getBoundingClientRect()
              return n.left >= box.left && n.right <= box.right &&
                n.top >= box.top && n.bottom <= box.bottom
            }""")
        page.get_by_title("Fit graph").click()
        click("Trials")
        expect(page.locator("button.trialLine")).to_have_count(9)
        expect(page.locator(".trialDetail")).to_contain_text("AssertionError")
        screenshot("trials")
        page.locator("button.trialLine").first.focus()
        page.keyboard.press("Enter")
        expect(page.locator(".trialDetail")).to_be_focused()
        page.keyboard.press("Escape")
        expect(page.locator("button.trialLine").first).to_be_focused()
        for index in range(9):
            button = page.locator("button.trialLine").nth(index)
            button.click()
            expect(page.locator(".trialDetail h2")).to_have_text(
                button.locator("span").first.inner_text()
            )
        expect(page.locator(".trialDetail")).to_contain_text("no tests ran")
        page.locator("button.trialLine").nth(5).click()
        expect(page.locator(".trialDetail")).to_contain_text("ResolutionImpossible")
        page.get_by_text("Reproducibility", exact=True).click()
        with page.expect_download() as download:
            page.get_by_text("Export evidence").click()
        assert json.loads(download.value.path().read_bytes()) == json.loads(
            Path("frontend/src/label-trials.json").read_bytes()
        )
        page.set_viewport_size({"width": 400, "height": 820})
        assert page.locator("nav").evaluate("n=>n.scrollWidth<=n.clientWidth")
        page.set_viewport_size({"width": 320, "height": 820})
        screenshot("trials-mobile")
        page.locator("button.trialLine").first.click()
        expect(page.locator(".trialDetail")).to_be_focused()
        click("Back to scenarios")
        expect(page.locator("button.trialLine").first).to_be_focused()
        page.set_viewport_size({"width": 1440, "height": 900})
        picker = page.get_by_label("Run history")
        picker.select_option("a" * 32)
        expect(page.locator(".progress")).to_contain_text("1 of 4 trials")
        picker.select_option("a" * 32)
        expect(page.get_by_role("progressbar", name="Completed trials")).to_be_visible()
        audit("cancelled trial")
        expect(page.locator("button.trialLine")).to_have_count(1)
        click("Refresh runs")
        picker.select_option("")
        expect(page.locator("button.trialLine")).to_have_count(9)
        click("Historical backtest")
        cutoff = page.get_by_label("Commit cutoff")
        python = page.locator(".replayInputs select").last
        expect(python.locator("option")).to_have_count(1)
        expect(page.locator(".mismatch")).to_contain_text("2.0 / 1.0")
        cutoff.select_option("0")
        python.select_option("3.12")
        expect(page.locator(".replayStats")).to_contain_text("7 / 8")
        core3 = page.locator(".replayRow").filter(has_text="3.0 / 1.0")
        expect(core3).to_contain_text("Install failed")
        cutoff.select_option("1")
        python.select_option("3.13")
        expect(core3).to_contain_text("Passed")
        screenshot("backtest")
        with page.expect_download() as saved:
            page.locator(".replay a").click()
        report = json.loads(saved.value.path().read_bytes())
        assert (
            report
            == page.request.get(
                f"{url.rstrip('/')}/api/backtests/{report['checkpoint']['commit']}/3.13"
            ).json()
        )
        page.emulate_media(media="print")
        expect(page.locator("body")).to_have_css(
            "background-color", "rgb(255, 255, 255)"
        )
        expect(page.locator(".reportTools")).to_be_hidden()
        if browser.browser_type.name == "chromium":
            page.pdf(
                path=output / "backtest.pdf",
                format="A4",
                margin={"top": "12mm", "bottom": "12mm"},
            )
        page.emulate_media(media="screen")
        page.set_viewport_size({"width": 320, "height": 840})
        screenshot("backtest-mobile")
        expect(page.get_by_role("columnheader")).to_have_count(5)
        cutoff.select_option("0")
        expect(python).to_have_value("3.12")
        expect(core3).to_contain_text("Install failed")
        click("Trial runs")
        page.set_viewport_size({"width": 1440, "height": 900})
        click("Explorer")
        click("Runtime report")
        click("Compare")
        expect(page.locator(".reportRow")).to_have_count(7)
        page.locator(".reportRow summary").filter(has_text="idna").click()
        expect(
            page.get_by_text("weather-cli → requests → idna", exact=True)
        ).to_be_visible()
        screenshot("report")
        click("View idna in graph")
        expect(page.locator("strong")).to_have_text("idna")
        expect(page.locator(".node.selected")).to_be_focused()
        click("Runtime report")
        expect(page.locator(".reportRow[open]")).to_have_count(1)
        click("Blocked · 3")
        expect(page.locator(".reportRow")).to_have_count(3)
        click("Unknown · 0")
        expect(page.locator(".emptyReport")).to_be_visible()
        click("All packages · 7")
        page.locator(".ignored summary").click()
        expect(page.locator(".ignored")).to_contain_text("PySocks")
        page.locator(".ignored summary").click()
        page.set_viewport_size({"width": 320, "height": 820})
        screenshot("report-mobile")
        field = page.get_by_label("Repository target Python")
        field.fill("3.12.10")
        expect(page.get_by_text("Export report")).to_have_count(0)
        click("Compare")
        expect(page.get_by_role("status")).to_have_text("Incomplete evidence")
        click("Back to explorer")
        page.set_viewport_size({"width": 1440, "height": 900})
        page.locator(".node").filter(has_text="requests").click()
        click("Check Python for requests")
        assert not checks
        page.get_by_label("Target Python", exact=True).fill("3.8.0")
        click("Check PyPI")
        expect(page.get_by_role("status")).to_contain_text("blocks")
        assert checks == [
            {
                "name": "requests",
                "target": "3.8.0",
                "requirements": ["requests==2.32.5"],
                "project_python": None,
            }
        ]
        with page.expect_download() as download:
            page.get_by_text("Export check").click()
        assert (
            json.loads(download.value.path().read_bytes())["origin"]["sample"]
            == "weather-cli"
        )
        page.get_by_label("Target Python", exact=True).fill("3.12.0")
        expect(page.get_by_text("Export check")).to_have_count(0)
        page.keyboard.press("Escape")
        expect(
            page.get_by_role("button", name="Check Python for requests")
        ).to_be_focused()
        for w in [1100, 768, 390, 320]:
            page.set_viewport_size({"width": w, "height": 844})
            screenshot(f"view-{w}")
        page.locator(".tree button").filter(has_text="idna").click()
        expect(page.locator("strong")).to_have_text("idna")
        expect(page.locator("#package-details")).to_be_focused()
        click("Back to packages")
        expect(page.locator(".tree [aria-pressed=true]")).to_be_focused()
        page.set_viewport_size({"width": 1366, "height": 850})
        canvas = page.locator(".canvas").bounding_box()
        root = page.locator(".project.node")
        x = root.bounding_box()["x"]
        page.mouse.move(canvas["x"] + 10, canvas["y"] + 10)
        page.mouse.down()
        page.mouse.move(canvas["x"] + 40, canvas["y"] + 10)
        page.mouse.up()
        page.wait_for_function(
            "x => document.querySelector('.project.node').getBoundingClientRect().x > x+25",
            arg=x,
        )
        page.get_by_title("Fit graph").click()
        click("History")
        expect(page.get_by_text("No saved analyses", exact=False)).to_be_visible()
        audit("empty history")
        click("Explorer")
        page.locator(".node").filter(has_text="click").click()
        expect(page.locator("strong")).to_have_text("click")
        click("colorama")
        expect(page.locator("strong")).to_have_text("colorama")
        for title in ["Zoom in", "Zoom out", "Fit graph"]:
            page.get_by_title(title).click()
        search = page.get_by_label("Find package")
        search.fill("nothing")
        expect(page.get_by_text("No matching package")).to_be_visible()
        audit("no package match")
        search.fill("urllib")
        expect(page.locator("strong")).to_have_text("urllib3")
        search.clear()
        click("Packages")
        page.locator(".entry").first.click()
        click("Manifest")
        expect(page.locator("pre")).to_contain_text("requests==")
        audit("manifest")
        click("Graph")
        page.locator(".project.node").click()
        expect(page.locator("pre")).to_be_visible()
        click("Analyze")
        expect(page.locator(".meta")).to_contain_text("Saved")
        expect(page.locator(".meta")).to_be_focused()
        page.get_by_label("Sample project").select_option("markdown-viewer")
        expect(page.locator(".node")).to_have_count(5)
        screenshot("markdown")
        click("Runtime report")
        field.fill("3.10.0")
        click("Compare")
        expect(page.get_by_role("status")).to_have_text("Exclusions found")
        expect(page.get_by_text("Allowed · 4")).to_be_visible()
        expect(page.locator(".projectBounds .blocked")).to_have_count(1)
        screenshot("report-project")
        click("Back to explorer")
        click("Analyze")
        expect(page.locator(".meta")).to_contain_text("Saved")
        with page.expect_download() as download:
            page.get_by_text("Export JSON").click()
        assert (
            json.loads(download.value.path().read_bytes())["sample"]
            == "markdown-viewer"
        )
        page.reload()
        click("History")
        expect(page.locator(".entry")).to_have_count(2)
        audit("saved history")
        page.locator(".entry").last.click()
        expect(page.locator(".meta")).to_contain_text("requirements.txt")
        click("Runtime report")
        click("Compare")
        with page.expect_download() as download:
            page.get_by_text("Export report").click()
        saved_report = json.loads(download.value.path().read_bytes())
        assert (
            saved_report["analysis_id"] == 1 and saved_report["counts"]["blocked"] == 3
        )
        click("Back to explorer")
        click("Import file")
        picker = page.locator('input[type="file"]')
        picker.set_input_files(
            {
                "name": "requirements.txt",
                "mimeType": "text/plain",
                "buffer": b'Fast_API[cli]>=1; python_version >= "3.10"\nfast.api<3\nrequests\n',
            }
        )
        expect(page.locator(".package")).to_have_count(2)
        expect(page.locator(".declaration")).to_have_count(3)
        expect(page.locator(".evidence")).to_contain_text("unknown")
        screenshot("import")
        expect(page.locator(".checkButton")).to_have_count(0)
        page.get_by_label("Filter declarations").fill("fast_api")
        expect(page.locator(".package")).to_have_count(1)
        with page.expect_download() as download:
            page.get_by_text("Export JSON").click()
        exported = json.loads(download.value.path().read_bytes())
        assert exported["transitive"] is None and len(exported["packages"]) == 2
        page.set_viewport_size({"width": 320, "height": 800})
        screenshot("import-mobile")
        picker.set_input_files("samples/markdown-viewer/pyproject.toml")
        expect(page.locator(".evidence")).to_contain_text(">=3.11")
        expect(page.locator(".package")).to_contain_text("rich")
        click("History")
        expect(page.locator(".entry")).to_have_count(2)
        click("Explorer")
        expect(page.locator(".package")).to_contain_text("rich")
        picker.set_input_files(
            {"name": "setup.py", "mimeType": "text/plain", "buffer": b""}
        )
        expect(page.get_by_role("alert")).to_contain_text("Choose a file")
        expect(page.locator(".package")).to_have_count(0)
        click("Sample explorer")
        click("History")
        expect(page.locator(".entry")).to_have_count(2)
        click("Explorer")
        page.set_viewport_size({"width": 1366, "height": 850})
        click("GitHub")
        repo = page.get_by_label("Repository URL")
        repo.fill("https://github.com/example/project")
        fixture = {
            "repository": "example/project",
            "commit": "a" * 40,
            "cached": False,
            "retrieved": "2026-12-14T12:00:00Z",
            "skipped": {},
            "manifests": [
                page.request.post(
                    url + "/api/manifests/" + name,
                    data=body,
                    headers={"Content-Type": "text/plain"},
                ).json()
                for name, body in [
                    ("pyproject.toml", '[project]\ndependencies=["flask"]'),
                    ("requirements.txt", "click==8.2.1"),
                ]
            ],
        }
        page.route("**/api/github", lambda route: route.fulfill(json=fixture))
        click("Analyze repository")
        expect(page.locator(".revision a")).to_have_attribute(
            "href", "https://github.com/example/project/commit/" + "a" * 40
        )
        expect(page.locator(".package")).to_contain_text("flask")
        click("requirements.txt")
        expect(page.locator(".package")).to_contain_text("click")
        with page.expect_download() as download:
            page.get_by_text("Export JSON").click()
        report = json.loads(download.value.path().read_bytes())
        assert (
            report["source"]["commit"] == "a" * 40
            and report["manifest"] == "requirements.txt"
        )
        page.set_viewport_size({"width": 320, "height": 800})
        screenshot("github-mobile")
        click("Check Python for click")
        page.get_by_label("Target Python", exact=True).fill("3.8.0")
        page.unroute("**/api/runtime")
        page.route(
            "**/api/runtime",
            lambda route: route.fulfill(
                json={
                    "status": "blocked",
                    "target": "3.8.0",
                    "reason": "Python requirement excludes this target.",
                    "latest": "8.5.1",
                    "excluded": {"version": "8.2.1", "requires_python": [">=3.10"]},
                    "retrieved": "2026-12-14T12:00:00Z",
                    "source": "https://pypi.org/simple/click/",
                }
            ),
        )
        click("Check PyPI")
        expect(page.get_by_role("status")).to_contain_text("blocks")
        screenshot("runtime-mobile")
        click("Close runtime check")
        click("pyproject.toml")
        expect(page.locator(".package")).to_contain_text("flask")
        click("Sample explorer")
        page.set_viewport_size({"width": 1366, "height": 850})
        assert not errors, errors
        page.route(
            "**/api/runtime/report",
            lambda route: route.fulfill(
                status=409, json={"detail": "Changed snapshot"}
            ),
        )
        click("Runtime report")
        click("Compare")
        expect(page.get_by_role("alert")).to_contain_text("Changed snapshot")
        page.unroute("**/api/runtime/report")
        click("Compare")
        expect(page.get_by_role("status")).to_have_text("Exclusions found")
        click("Back to explorer")
        page.unroute("**/api/runtime")
        page.route(
            "**/api/runtime",
            lambda route: route.fulfill(status=429, json={"detail": "Try later"}),
        )
        click("Check Python for requests")
        click("Check PyPI")
        expect(page.get_by_role("alert")).to_contain_text("Try later")
        audit("runtime error")
        click("Close runtime check")
        page.unroute("**/api/github")
        click("GitHub")
        repo.fill("https://example.org/private")
        click("Analyze repository")
        expect(page.get_by_role("alert")).to_contain_text("public repository URL")
        audit("repository error")
        click("Sample explorer")
        click("Import file")
        picker.set_input_files(
            {
                "name": "requirements.txt",
                "mimeType": "text/plain",
                "buffer": b"-r private.txt",
            }
        )
        expect(page.get_by_role("alert")).to_contain_text("Line 1")
        audit("local file error")
        picker.set_input_files("samples/weather-cli/requirements.txt")
        expect(page.locator(".package")).to_have_count(2)
        click("Sample explorer")
        page.route(
            "**/api/analyses",
            lambda route: route.fulfill(
                status=409, json={"detail": "Snapshot unavailable"}
            ),
        )
        click("Analyze")
        expect(page.get_by_role("alert")).to_contain_text("Snapshot unavailable")
        expect(page.get_by_role("button", name="Reload samples")).to_be_focused()
        audit("save error")
        click("Reload samples")
        expect(page.get_by_role("alert")).to_have_count(0)
        browser.close()
        print(f"Browser workflow and {len(audited)} accessibility checks passed")


with tempfile.TemporaryDirectory() as tmp:
    runs = Path(tmp) / "runs"
    runs.mkdir()
    fixture = json.loads(Path("frontend/src/label-trials.json").read_bytes())
    fixture.update(
        id="a" * 32,
        mode="search",
        runtime="3.12",
        state="cancelled",
        stage="cancelled",
        total=4,
        updated=fixture["recorded"],
        trials=fixture["trials"][:1],
    )
    (runs / ("a" * 32 + ".json")).write_text(json.dumps(fixture))
    with demo_server(Path(tmp)) as url:
        verify(url)
