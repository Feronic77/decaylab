# DecayLab walkthrough

Start with the [one-minute walkthrough](../README.md#try-the-regression-in-one-minute) or jump to the [three-minute script](#three-minute-recording-script) and [screenshot gallery](#screenshot-index). The captures show the actual application. The phone view uses a simulated viewport.

![Backtest table showing a missed Core 2.0 and Adapter 1.0 regression and one excluded test suite](predictions.png)

## Generate the narrated short demo

After [setup](SETUP.md), use Windows PowerShell with Chrome, FFmpeg with libx264 on PATH and the Microsoft Zira Desktop speech voice installed. Run from the repository root.

```powershell
pnpm.cmd --dir frontend build
uv run python scripts/record_demo.py
```

This replaces `.local/release/DecayLab-demo.mp4` and `.local/release/DecayLab-demo.vtt`. The MP4 has visible captions. The WebVTT file provides separate timed text. Both stay outside Git.

The script captures 13 Chrome views from a temporary loopback server using empty history and the reviewed trial recording. It checks the displayed results, adds highlights and captions only in that browser, then times each still to local speech. No Docker run or external service is needed. Review the narration against the evidence before regenerating after a fixture change.

**Opening line**

“Two packages installed successfully. The application still broke. I’ll show how to find the failing pair and compare two repairs.”

## Before recording

Start [the local app](DEPLOYMENT.md) and use a fresh browser tab at [localhost:8040](http://127.0.0.1:8040). The walkthrough runs offline after setup. It uses the two bundled datasets below. Keep them distinct when narrating.

- **weather-cli** is a recorded Windows dependency graph. It provides metadata evidence.
- **Label formatter** is a synthetic Linux Docker fixture with two real assertions. It provides execution evidence.

Use a 1440 × 900 browser viewport for the recording. Hide bookmarks and personal notifications. Keep the terminal off camera unless demonstrating the optional runner. Show one selection at a time and caption the version numbers. The demo does not require a saved analysis or a populated run directory.

## Three-minute recording script

| Time | Action | Narration |
|---|---|---|
| 0:00–0:20 | Open **Trials** and point to **Core upgrade**, then **Installed** and **2 failed**. | “The label formatter expected an uppercase string. It got a dictionary. pip had no reason to reject these versions.” |
| 0:20–0:50 | Choose **Explorer** with weather-cli selected. Open **Runtime report**, leave Python at `3.9.0`, select **Compare**, expand idna and choose **View idna in graph**. | “On this separate sample, three packages have metadata blockers. I can follow weather-cli through requests to idna. This tells me where the requirement came from. The sample has no test evidence.” |
| 0:50–1:25 | Return to **Trials**. Select **Baseline**, then **Core upgrade**. Open the pytest log if collapsed. | “Core 1.0 and Adapter 1.0 passed both assertions. I changed only Core. Both assertions failed with Core 2.0, including the blank-string case.” |
| 1:25–1:55 | Select **Core patch**, **Adapter upgrade**, then **Upgrade both**. | “Core 2.1 restores the original return type. Adapter 2.0 can read the new type. Either change passes both tests. The third option changes two pins, so it ranks behind them.” |
| 1:55–2:15 | Select **No test suite** and **Export evidence**. | “Zero collected tests gives me an untested result. The export preserves all nine rows, their logs and the fixture digest.” |
| 2:15–2:50 | Open **Historical backtest**, select commit `c3da9e3`, choose Python 3.13 and point to the highlighted miss. | “At this checkpoint, the metadata matched nine installation outcomes. It matched seven of eight scorable application outcomes. This one miss is the regression we just saw. The empty suite stays out of that denominator.” |
| 2:50–3:00 | Choose **Export JSON**, then finish on the comparison. | “The same distinction shapes the architecture. The web app reads evidence. Only a host command can launch the reviewed experiments.” |

**One-minute version.** Skip the explorer and export actions. Spend 20 seconds on the failure, 20 seconds comparing the two repairs and 20 seconds explaining the highlighted backtest miss.

## Optional live search

Run this before presenting if image preparation might be slow.

```powershell
uv run python scripts/run_trials.py --python 3.13 --budget 3
```

Choose **Trials → Trial runs**, refresh **Run history**, select the matching search and open both **View passing tests** buttons. Three candidates plus the baseline and regression produce five trial rows. The bundled demo shows the full matrix separately. If the Docker engine is unavailable, use the [recorded search screenshot](search.png) and label it as a previous run.

## Rehearse and capture

Run `uv run python scripts/rehearse_demo.py` with Chrome installed and Compose serving port 8040. For the [standalone server](../README.md#start-locally), append `--port 8000`. The script checks the graph path, both repairs, the untested control and both exports. It uses the default recording and blocks external browser requests. It writes comparison, phone and backtest captures under `.local/demo`. Review the images before updating the gallery. It never replaces the reviewed JSON.

## Screenshot index

| Scene | Full-resolution image |
|---|---|
| Dependency path | [Desktop graph](explorer.png) · [Phone details](mobile-details.png) · [Runtime report](repository-report.png) |
| Static import | [Public Flask declarations](github.png) · [Python metadata check](runtime.png) |
| Controlled experiment | [Comparison](comparison.png) · [Assertion log](trials.png) · [Search](search.png) |
| Historical comparison | [Full report](backtest.png) · [Prediction rows](predictions.png) |

[Case study](../output/pdf/DecayLab-case-study.pdf) · [Presentation and interview guide](PORTFOLIO.md)
