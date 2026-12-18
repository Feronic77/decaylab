# DecayLab HTTP API

Start the [local server](../README.md#start-locally). The base URL is `http://127.0.0.1:8000/api`. Explore [Swagger UI](http://127.0.0.1:8000/docs) or download the [OpenAPI schema](http://127.0.0.1:8000/openapi.json). Keep the unauthenticated API bound to loopback.

## Offline walkthrough

Use PowerShell in a second terminal. Only the save request writes to the local history.

```powershell
$api = 'http://127.0.0.1:8000/api'
Invoke-RestMethod "$api/samples"
$saved = Invoke-RestMethod "$api/analyses" -Method Post -ContentType application/json -Body '{"sample":"weather-cli"}'
Invoke-RestMethod "$api/analyses/$($saved.id)" | Select-Object id, sample, tests
$body = @{sample='weather-cli'; target='3.9.0'; analysis_id=$saved.id} | ConvertTo-Json
$result = Invoke-RestMethod "$api/runtime/report" -Method Post -ContentType application/json -Body $body
$result | Select-Object verdict, counts, tests | ConvertTo-Json
```

The response includes these fields for the bundled snapshot.

```json
{"verdict":"blocked","counts":{"blocked":3,"unknown":0,"match":4,"inactive":0},"tests":"untested"}
```

For a read-only example on Linux or macOS, send the manifest bytes directly.

```sh
curl -fsS -H 'Content-Type: text/plain' --data-binary @samples/weather-cli/requirements.txt http://127.0.0.1:8000/api/manifests/requirements.txt
```

## Request boundaries

| Operation | Data leaving the machine | Local persistence |
|---|---|---|
| Sample previews, reports and backtests | None | Read only |
| Save a sample with `POST /api/analyses` | None | SQLite |
| Import a local manifest | None | No history entry |
| GitHub inspection | Public repository coordinates and revision requests to GitHub | In-memory cache |
| PyPI check | Normalized public distribution name to PyPI | In-memory cache |
| Trial history | None | Reads CLI reports. No execution endpoint |

Errors use a JSON `detail` field. For example, `GET /api/samples/missing` returns HTTP 404 with `{"detail":"Unknown sample"}`.

API responses use Cache-Control no-store. Bodies over 1 MiB return 413 when read. Endpoints may have stricter limits. Request schema errors return 422 with a generic detail string that omits input values. Missing analysis IDs return 404, including positive integers outside SQLite's signed 64-bit range. Database operational errors during requests return 503.

## Local inspection

POST /api/manifests/requirements.txt or /api/manifests/pyproject.toml with a raw UTF-8 text/plain body. Maximum 65,536 bytes, 200 declarations and 512 characters per requirement. A 200 response includes the original byte SHA-256, filename, project Python constraint and packages grouped by normalized ID. Each declaration includes a one-based line or TOML array position, constraint, extras and unevaluated marker. Null constraints mean unpinned. Null resolved_version and transitive fields mean unknown. Tests remain untested.

Oversize requests return 413, wrong media types 415 and invalid or unsupported input 422. No database writes. Responses exclude raw file contents.

## Public GitHub inspection

POST /api/github with JSON `{"url":"https://github.com/pallets/flask"}`. Supply a public HTTPS repository root without credentials, query or fragment. A trailing slash and .git suffix are accepted.

The 200 response includes repository, commit, retrieved (UTC), cached, manifests (local inspection results) and skipped (unsupported files mapped to reasons). Missing files are omitted. Results stay separate because two files may describe different environments. Export includes one selected manifest and a source object with the revision metadata.

Unavailable repositories return 404. Invalid URLs, redirects, empty repositories and no usable root manifests return 422. Access or rate limits return 429. Unexpected upstream responses or transport failures return 502 and timeouts return 504. No private authentication or persistent history.

## Repository runtime report

POST /api/runtime/report with JSON `{"sample":"weather-cli","target":"3.9.0"}`. Optionally supply analysis_id to use an immutable saved record and captured to guard against a changed snapshot. Unknown samples or IDs return 404. Inconsistent snapshots return 409 and malformed requests return 422.

The response includes recorded and target evaluations, project_match, per-package status, issues, incoming constraints, shortest paths and inactive_requirements. Target counts exclude the project. The verdict is blocked, incomplete or no_exclusions. No network, database writes or package installation. The JSON carries snapshot provenance and the tests field stays untested.

## Runtime metadata

POST /api/runtime with JSON `{"name":"requests","target":"3.8.0","requirements":["requests==2.32.5"],"project_python":null}`. Provide a full Python 3 release, a public distribution name of at most 150 characters and 1–200 named requirements of up to 1024 characters each. The optional project constraint is checked separately. Only the normalized package name is sent upstream.

Successful responses include active and conditional declarations, project_match (null if unknown), latest stable version, highest confirmed candidate with file evidence, newest excluded and uncertain releases when present, skipped file count, source URL, retrieved UTC timestamp and cached flag. Status values are candidate, blocked, no_match, unknown, conditional and inactive. All results remain untested. The UI adds origin information to the separate JSON download. No database writes.

Invalid input returns 422. Missing packages return 404, access limits 429, upstream errors or oversized indexes 502 and timeouts 504.

## Sample analyses

| Request | Successful response |
|---|---|
| GET /api/samples | Map of allowed sample IDs to manifest filenames |
| GET /api/samples/weather-cli | Read-only analysis preview |
| POST /api/analyses | Send `{"sample":"markdown-viewer"}` as application/json. Returns 201 with analysis, integer id and UTC created timestamp |
| GET /api/analyses | Up to 50 summary records in descending ID order |
| GET /api/analyses/1 | Full immutable saved payload |

An analysis contains sample, manifest, content, requires_python, runtime_match, provenance, evidence, tests, nodes, edges and cycles. Each edge has source, target, requirement and matches. The root is the sample ID. Node path includes the root. Missing Python bounds yield null runtime_match. Tests stay untested. Export downloads this payload locally.

Unknown IDs return 404, inconsistent sample files 409 and invalid request shapes 422. Read the detail property for errors. Sample endpoints accept no file paths, repository URLs or commands.

## Controlled trial evidence

GET /api/trials returns up to 50 summaries ordered by newest start time. Fields are id, runtime, mode, state and recorded. GET /api/trials/{run_id} returns the snapshot, including stage, updated, total, completed trials and any search results. IDs use 32 lowercase hex characters. Missing, malformed and oversized snapshots return 404. Both successful responses use Cache-Control no-store. Start and cancel are CLI operations.

## Historical replay

GET /api/backtests lists full commit IDs, UTC cutoffs and available runtimes. GET /api/backtests/{commit}/{runtime} returns the selected checkpoint, later observation provenance, row evidence, estimates, scores and limitations. Unsupported selections return 404. Mismatched evidence returns 409. Neither route contacts a live service.
