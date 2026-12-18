"""Record a captioned local Chrome walkthrough on Windows."""

import json
import math
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from playwright.sync_api import Page, expect, sync_playwright

if __package__ or TYPE_CHECKING:
    from .demo_server import demo_server
else:
    from demo_server import demo_server

OUTPUT = Path(".local/release").resolve()
LINES = [
    "In DecayLab, both packages installed. Why did both tests fail?",
    "The label formatter expected a string. Core 2.0 returned a dictionary.",
    "Start with the baseline. Both packages used version 1.0. Both tests passed.",
    "Change just Core to 2.0, and the same two tests fail.",
    "One fix is to patch Core to 2.1. It returns a string again.",
    "Or keep Core 2.0 and upgrade the adapter. It understands the dictionary.",
    "Both repairs pass with one change each. Upgrading both takes two changes.",
    "What if there are no tests? The result stays untested.",
    "Could package metadata have predicted the failure?",
    "Compare this earlier snapshot with the later Python 3.13 trials.",
    "Metadata predicted all nine installation outcomes correctly.",
    "For application behavior, it matched seven of eight. The empty suite is excluded.",
    "The one miss is our original pair. Installation alone could never prove it worked.",
]


def narrate(tmp: Path) -> list[bytes]:
    (tmp / "lines.json").write_text(json.dumps(LINES))
    subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-Command",
            """
        $ErrorActionPreference = 'Stop'
        Add-Type -AssemblyName System.Speech
        $voice = [System.Speech.Synthesis.SpeechSynthesizer]::new()
        $voice.SelectVoice('Microsoft Zira Desktop')
        $voice.Rate = 1
        $i = 0
        foreach ($line in (Get-Content -Raw lines.json | ConvertFrom-Json)) {
            $voice.SetOutputToWaveFile("$PWD/$i.wav")
            $voice.Speak($line.Replace('DecayLab', 'Decay Lab'))
            $voice.SetOutputToNull()
            $i++
        }
        $voice.Dispose()
        """,
        ],
        cwd=tmp,
        check=True,
    )
    clips = []
    for i in range(len(LINES)):
        with wave.open(str(tmp / f"{i}.wav")) as source:
            if source.getparams()[:3] != (1, 2, 22050):
                raise ValueError("Expected mono 16-bit 22050 Hz speech")
            clips.append(source.readframes(source.getnframes()))
    return clips


def scene(page: Page, i: int) -> None:
    cases = {
        2: ("Baseline", "2 passed"),
        3: ("Core upgrade", "2 failed"),
        4: ("Core patch", "2 passed"),
        5: ("Adapter upgrade", "2 passed"),
        6: ("Upgrade both", "2 passed"),
        7: ("No test suite", "0 passed"),
    }
    target = ".trialDetail section"
    if i in cases:
        title, result = cases[i]
        page.locator("button.trialLine").filter(has_text=title).click()
        expect(page.locator(".trialDetail h2")).to_have_text(title)
        expect(page.locator(target)).to_contain_text(result)
        if title == "No test suite":
            expect(page.locator(".trialDetail .outcome")).to_have_text("Untested")
        page.locator(".trialGrid").evaluate(
            "el => el.scrollIntoView({behavior:'instant'})"
        )
        page.mouse.move(0, 0)
    elif i == 8:
        page.get_by_role("button", name="Historical backtest").click()
        page.get_by_label("Commit cutoff").select_option("1")
        page.locator(".replayInputs select").last.select_option("3.13")
        expect(page.locator(".mismatch")).to_contain_text("2.0 / 1.0")
        expect(page.locator(".replayStats strong")).to_have_text(
            ["9 / 9", "7 / 8", "Python 3.13.18"]
        )
        page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
        target = ".replayInputs"
    elif i >= 9:
        target = [
            ".replayStats article:last-child",
            ".replayStats article:first-child",
            ".replayStats article:nth-child(2)",
            ".mismatch",
        ][i - 9]
    page.locator(target).evaluate("""el => {
        document.querySelector('[data-demo]')?.removeAttribute('data-demo');
        el.setAttribute('data-demo','');
    }""")
    page.locator("#subtitle").evaluate("(el,text) => el.textContent=text", LINES[i])


def stamp(seconds: float) -> str:
    minutes, ms = divmod(round(seconds * 1000), 60000)
    return f"00:{minutes:02}:{ms // 1000:02}.{ms % 1000:03}"


def record(tmp: Path, url: str, clips: list[bytes]) -> None:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1440, "height": 810})
        page.set_default_timeout(6000)
        page.route(
            "**/*",
            lambda r: (
                r.continue_()
                if urlsplit(r.request.url).netloc == urlsplit(url).netloc
                else r.abort()
            ),
        )
        page.goto(url)
        page.get_by_role("button", name="Trials", exact=True).click()
        expect(page.locator(".trialDetail section")).to_contain_text("2 failed")
        expect(page.get_by_label("Run history")).to_have_value("")
        page.add_style_tag(
            content="""
            html {scroll-behavior:auto!important}
            [data-demo] {outline:3px solid #60e1c3; outline-offset:-3px}
            #subtitle {position:fixed;inset:auto 0 0;z-index:999;height:90px;
              background:#0d151e;border-top:3px solid #60e1c3;display:flex;
              align-items:center;justify-content:center;color:white;font:29px 'Segoe UI'}
        """
        )
        page.evaluate(
            "document.body.appendChild(document.createElement('div')).id='subtitle'"
        )
        page.mouse.move(0, 0)
        for i in range(len(LINES)):
            scene(page, i)
            page.screenshot(path=tmp / f"{i}.png", animations="disabled")
        browser.close()

    # At 25 fps each frame spans exactly 882 mono samples. Keep all three
    # timelines on this grid regardless of page latency or speech duration.
    cues = ["WEBVTT\n"]
    frames = []
    with wave.open(str(tmp / "speech.wav"), "wb") as out:
        out.setparams((1, 2, 22050, 0, "NONE", ""))
        for i, clip in enumerate(clips):
            start = out.tell()
            out.writeframes(bytes(2 * 882 * 3))
            out.writeframes(clip)
            end = (math.ceil(out.tell() / 882) + 5) * 882
            out.writeframes(bytes(2 * (end - out.tell())))
            frames.append(f"file {i}.png\nduration {(end - start) / 22050:.2f}")
            cues.append(
                f"{stamp(start / 22050)} --> {stamp(end / 22050)}\n{LINES[i]}\n"
            )
    frames.append(f"file {len(clips) - 1}.png")
    (tmp / "frames.txt").write_text("\n".join(frames))
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-i",
            tmp / "frames.txt",
            "-i",
            tmp / "speech.wav",
            "-vf",
            "fps=25",
            "-shortest",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-movflags",
            "+faststart",
            tmp / "demo.mp4",
        ],
        check=True,
    )
    (tmp / "demo.mp4").replace(OUTPUT / "DecayLab-demo.mp4")
    (OUTPUT / "DecayLab-demo.vtt").write_text("\n".join(cues), encoding="utf-8")


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=".local") as work:
        folder = Path(work).resolve()
        audio = narrate(folder)
        with demo_server(folder) as address:
            record(folder, address, audio)
        print("Saved video and captions to", OUTPUT)
