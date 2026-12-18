# Trust boundaries

The API counts incoming body bytes and caps reads at 1 MiB. Manifest imports retain their separate 64 KiB limit. Validation responses omit submitted values, and API responses carry no-store. Application responses disable framing and MIME sniffing and use a no-referrer policy. These controls supplement the loopback-only deployment.

Runtime checks send the normalized package name to a fixed HTTPS path on pypi.org after an explicit request. The UI offers this only on bundled and public GitHub results. Local manifest names never trigger lookups. API callers must use public names only. The backend ignores environment credentials and proxies, refuses redirects, limits the response to 4 MiB and applies a 12-second network deadline. It reads index metadata only and never follows artifact URLs.

Local import sends only the selected file bytes to the same-origin API. Two fixed filenames select a parser. The handler limits incoming bytes while streaming, uses no supplied filesystem paths and returns sanitized parse errors. It never writes to history. Successful responses use Cache-Control no-store. Exported JSON contains dependency information and a file digest, so review it before sharing. Avoid choosing files containing secrets.

Public import extracts an owner and repository from a restricted HTTPS GitHub URL. The backend constructs requests to api.github.com only. It ignores environment proxies and credentials, refuses redirects and applies an 18-second network workflow deadline. Commit metadata is capped at 256 KiB. The two root files are individually capped at 64 KiB. GitHub may resolve in-repository symlinks. Treat every response as untrusted text. The process caches parsed public results temporarily. Do not enter private URLs or tokens.

Only fixed bundled IDs select files on disk. Preview and save read text and JSON. No request runs pip, imports sample code or invokes Docker. The separate maintainer refresh contacts PyPI and must only process reviewed fixtures. Treat changes to fixtures and build dependencies as code review events.

Use loopback only. There is no user authentication, rate limiting or tenant isolation. Keep credentials, raw reports, environments, private code and history out of Git. Swagger UI may fetch third-party assets. The explorer itself uses local assets.

The Compose service runs the analyzer with a read-only root, dropped capabilities, resource caps and a writable data volume. It has network access. It is unsuitable for running untrusted code.

The [controlled trial CLI](TRIALS.md) checks fixture hashes and uses a digest-pinned base and immutable built image ID. Every case runs as UID 10001 with one CPU, 256 MiB RAM, 64 processes, a read-only root, 64 MiB ephemeral /tmp, no external network, all capabilities dropped and no new privileges. The host checks the configuration and rejects unexpected environment names or mounts. The browser cannot launch containers. The CLI requires trusted code and a trusted Docker host. Docker isolation alone is insufficient for arbitrary hostile code. Keep repository execution disabled pending separate sandbox review.

The host CLI builds from a temporary copy of the digest-checked files with an allowlisted base for Python 3.12 or 3.13. Only the web service mounts the trusted history directory read-only at /runs. Keep secrets out of this directory. Anyone with local API access can read trial logs.
