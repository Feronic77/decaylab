# Contributing to DecayLab

Start with the [quick start](README.md#start-locally), [architecture](docs/ARCHITECTURE.md) and [roadmap](docs/DEVELOPMENT_ROADMAP.md). A small reproducible bug report, a clearer explanation of a result or a regression test is a useful first contribution.

## Report a problem

Include the operating system, browser, Python version, sample or synthetic input, steps, expected result and actual result. For compatibility issues, distinguish the metadata verdict, installation exit and test counts. Replace private names and remove tokens, local paths and logs that identify people. For sensitive findings, use a private maintainer channel when available. Keep exploit details and credentials out of public issues.

## Make a change

1. Start a focused branch from the default branch. Discuss changes to file formats, evidence semantics or the execution boundary before implementation.
2. Reproduce the behavior in a test using a disposable database and mocked network responses. Keep parsing independent of storage and HTTP. Update the [API contract](docs/API_SPECIFICATION.md) when behavior changes.
3. Use `uv sync --locked` and `pnpm --dir frontend install --frozen-lockfile`. Include the appropriate lockfile for intentional dependency changes.
4. Run the [verification commands](README.md#testing). For UI changes, check keyboard focus and narrow layouts, then include sanitized before and after screenshots. See [testing](docs/TESTING.md) for browser and Docker prerequisites.
5. Review `git diff --cached --check` and `git diff --cached`. Exclude local history, raw logs, build directories and secrets.

## Protect the execution boundary

Never install or execute an imported project. Keep Docker access outside the API. Read the [trial guide](docs/TRIALS.md) before editing reviewed inputs. Review the actual source diff before changing the digest. Recorded results must come from a real controlled run. Preserve failed and untested outcomes.

## Pull request checklist

- Explain the problem, change and trade-offs. Link an issue if one exists.
- List commands run, results and checks that remain unverified.
- Include a regression test or explain why one does not apply.
- Update relevant examples, architecture decisions and limitations.
- Avoid unrelated formatting changes and generated artifacts.
