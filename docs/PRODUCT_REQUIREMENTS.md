# DecayLab · Test the future of your software.

Python maintainers, backend and DevOps engineers need to identify which dependency changes let a repository move to a target runtime and what evidence supports that decision.

## First release target

1. Explore controlled samples offline. Select either supported manifest, inspect exact version provenance, follow directed relationships and export the analysis.
2. Read user-selected local files and pinned public GitHub manifests statically. Report unsupported syntax and missing metadata explicitly. Record source revision or content digest.
3. Run only reviewed samples. Compare baseline, runtime-only and selected upgrades with install outcome, pytest counts, elapsed time and sanitized logs. No tests means untested. A broken baseline makes attribution inconclusive.
4. Search a finite candidate set. Demonstrate a passing baseline, regression, installation failure and two possible repairs. Show tested budget, changed packages and reproducibility inputs.
5. Replay controlled Git checkpoints against later trial evidence. Report missing evidence and exclusions separately. Export JSON and provide a printable report that can be saved as a PDF.

Acceptance requires reproducible fixtures, failure tests and a browser walkthrough. Defer other ecosystems, private credentials, arbitrary execution, historical replay of public repositories, hosted accounts and distributed jobs.
