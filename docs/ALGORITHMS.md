# How to explain a result

1. Read static project.dependencies with tomllib or one requirement per line. Strip comments, parse using packaging and canonicalize package names so charset_normalizer matches charset-normalizer.
2. Compare the normalized UTF-8 manifest SHA-256 with the recorded digest. Evaluate active Requires-Dist markers against the report environment with no extras enabled. For example, click requires colorama on Windows. Reject missing targets or unreachable distributions. Check the recorded version against every active specifier. A mismatch is local evidence about that edge. It does not prove all possible resolutions unsatisfiable.
3. Draw an arrow from each consumer to its requirement. A root edge makes a dependency direct even if another path exists. Breadth-first search visits layers in order, giving one shortest unweighted explanation per package. The desktop layout uses path length as column. Reverse reachability lists all package ancestors that could be affected by a change.
4. NetworkX strongly connected components group mutually reachable packages. A group of size greater than one or a self-loop indicates a cycle. The JSON records members. Apply topological ordering only to an acyclic graph or condensed components in future scheduling.

For V vertices and E edges, BFS traversal and SCC detection each take O(V + E). Materializing every path may take O(V²) space. Repeating ancestor traversal for each node costs O(V(V + E)) plus sorting. This is acceptable for the two small samples. Evaluate ancestors on demand for large imports.

## Repository comparison

Traverse the original manifest twice, first under the recorded marker environment and again after replacing Python full, minor and CPython implementation versions. Keep platform fields fixed and extras empty. Breadth-first traversal follows only active requirements. Expand each reached package once, keeping every incoming constraint even after a visit. This terminates on cycles and records a shortest explanation path. A newly active dependency absent from the snapshot has unknown metadata. An unreachable recorded node is inactive, even when its Python bound would fail.

Check each active incoming specifier against the recorded version. A mismatch or explicit Python exclusion blocks that package. Missing evidence or unsupported extras make the result unknown unless a definite blocker is present. Project bounds are independent of package counts. A project exclusion or blocked package takes precedence over missing evidence. Otherwise missing project bounds or unknown packages make the report incomplete. No exclusions only means the tested metadata permits the target. Traversal takes O(V + E) plus path materialization and requirement parsing.

## Per-package Python check

1. Normalize the package name. Evaluate Python version markers against the requested release. A marker involving another environment variable makes the result conditional. If no requirements are active, mark the package inactive.
2. Combine active constraints by intersection. Independently compare the project Python constraint to the target.
3. Parse wheel, .tar.gz and .zip filenames with packaging. Group non-yanked stable files by version in descending PEP 440 order. Keep distinct Requires-Python entries within each release. Never infer a bound from a filename.
4. Walk allowed versions newest first. One explicit file match gives a candidate. If all files for a version explicitly disallow the target, record an exclusion. Preserve uncertainty when Python bounds are missing or invalid. Report no_match when the version constraints alone rule out all considered versions. An incomplete index can leave the conclusion unknown.

For F files, V versions and C active constraints, grouping and sorting cost O(F + V log V) for bounded metadata fields. Checking costs up to O(V × C + F). The result only describes metadata. A platform may lack a usable wheel even when a release allows the target.

## Bounded repair search

Start from Core 2.0 and Adapter 1.0. Require a passing baseline and a reproduced regression with matching test names and no skipped tests. Gather strictly newer versions from the reviewed catalog within Core >=2,<3 and Adapter >=1,<3. Enumerate subsets by increasing changed pin count, Core first, then versions in PEP 440 order. Keep only named pairs. This produces three candidates. Installation failures count against the trial budget. Retain all ties with the fewest changed pins among tested passes. An incomplete search can miss ties or repairs.

For n packages with k alternatives each, the space has up to (k+1)^n − 1 changes. The generator builds one tuple at a time. A prefix of B configurations costs O(nB) for nonempty option lists. The small fixture catalog is enumerated fully to count eligible pairs before applying the Docker budget.

Run `uv run python -m scripts.benchmark_search` to compare generating ten candidates with enumerating and sorting all combinations. With ten synthetic packages and two alternatives each, the local median of seven runs was 6.7 µs for ten candidates and 13.7 ms for all 59,048. This measures generation alone. Tests compare generated sets and ordering against exhaustive enumeration and verify all 14 pass/fail patterns across budgets 1 through 3.
