# LogLib developer guide

Implementation notes for LogLib 1.0.0. Start with the [developer manual](guide/loglib-guide.md) or the [AI integration guide](LOGLIB-AI-GUIDE.md); exact public shapes are in the [generated API reference](LOGLIB-API.md). Building and the native lanes are in [native lanes](LOGLIB-NATIVE-LANES.md).

## Server continuation records

Server scans join untimed XML entries and text to the preceding top-level record with a `Utc` attribute. A new `Utc` attribute starts another record, even if its value is invalid; an invalid recorded time remains unknown. Entries before the first timestamp are retained as separate untimed records. The selected record's XML includes every continuation. Matched and Hotspots count the combined record once, not each stack line. A combined record above `MaxRecordChars` is skipped as one record, with Partial coverage; the next timestamp starts a new record.

The hash scheme remains `loglib.record.v1`: SHA-256 of canonical record XML. Unchanged standalone records keep their hashes. Combining entries changes that record's XML and hash, and later ordinals count combined records. Start a new search after upgrading; do not reuse old ordinal/hash pairs. The saved expansion format changes to `search-first-v4`, so old expansions are not reused. Retained original bytes can be parsed again. File hashes and original downloads do not change.

The public full-model `GetParser.ParseFile` contract still returns physical top-level XML elements. Server search, full server scans, nearby records and detail share the combined-record interpretation. Detail parses the combined XML as one element.

## Source layout

The implementation is `LogLib/src/*.csfrag`, with native compositions in `LogLib/scripts/native.py`. `define_contract.py` maintains the API, schemas, filters, search fields, polling exclusions and limits, including the field names and .NET types of each native table projection. `build.py` embeds the fragments into the native Functions, emits signatures and Notes, and hashes its inputs into the build ID. Generated C#, EFXJ and contract JSON are never edited by hand. `emit_reference.py` generates `docs/LOGLIB-API.md` and `contracts/client-validation.mjs`; run it after changing the contract.

## Parsing and identity

The public parser builds a full per-file model before filters or paging: nodes, attributes, record facts, exceptions, frames, metrics and exact recorded references. It keeps no source byte array or per-record raw string. A record hash is SHA-256 over the bounded `XmlReader` representation, which matches `ReadOuterXml`; file identity is the SHA-256 Ferry reports for the verified bytes. Unknown times, identities and units stay unknown.

The caller owns the reader. `GetParser` returns one exact version-1 tuple in one object cell; `ParserAcquisition.cs` validates it once and returns named delegates. Delegates hold only pure helper behavior, never Session, Db, services or permissions, and are never kept between requests or sent to a browser.

## Server investigation and cache

Server investigation uses a search-first expansion, separate from the public full-model contract: compact search facts plus lossless record fragments, with detail hydrated on demand. Reuse order: memory, a compatible saved expansion, a rebuild from the saved source, then the original source. Pinned reuse avoids current-source I/O; Refresh and current-source downloads reacquire the original.

Saved artifacts live in principal-scoped FerrySandbox UserData and are published create-only, data before the completion manifest. Each snapshot has an owner: this server plus its IIS site. Snapshot rules:

- **Age before use.** Saved data is age-checked (fresh, missing, expired, retained) against Ferry's timestamps before any reuse or extension, on every path: pinned, unpinned, changed hash, Refresh and CheckServerLog. Only fresh data is reused or extended. A busy deletion lease is never read as fresh. Without Ferry timestamps the copy is unavailable (`TIMESTAMP_UNAVAILABLE`) and never deleted automatically.
- **Ferry decides existence and ownership.** The per-process manifest cache serves content only. Whether `complete.json` or `owner.json` exists, and who owns a snapshot, comes from a Ferry stat whose `PublishedSha256` must match the cached bytes; otherwise the file is read again.
- **Ownership before writing.** Retirement checks the owner before writing `retiring.json`. Only this server's snapshots are deleted automatically. Deletion order is completion pointer, data and markers, owner, retiring fence last. The fence wins over a missing owner, and this server resumes its own interrupted deletion.
- **Lazy, bounded cleanup.** Cleanup runs on cache work, at most once a minute per user per server, deletes at most 32 snapshots, rechecks each one's age under its lease, reports and skips a failing one, and remembers snapshots it may not delete so they never use up that budget. `PurgeLogCache` removes the caller's own expired snapshots it leaves, including copies another server saved for that caller.
- **Uncertain stays uncertain.** A failed or malformed reconcile, or a malformed publish receipt, never cancels a transfer. Pending cleanup rows and Ferry's error rows reach `oErrorData` on failure as well as success.
- **Throttled extension.** A snapshot is touched at most once per half lifetime per server; the slot is claimed atomically. Each touch carries a Ferry operation ID when metadata recovery is available. An uncertain touch is observed once and closed when settled; it is never replayed. A successful touch is not closed.
- **Failures degrade.** A saved-cache failure other than a verified integrity failure becomes an ErrorData row and the original source is read instead. An incomplete Ferry listing never proves an empty cache.

Readers share a source lease; retirement and explicit deletion take a nonblocking exclusive lease (lazy retirement skips busy sources; explicit deletion returns BUSY). Same-content fills coalesce. Memory cleanup scans the whole registry, and deleting a snapshot removes its memory entries and registry rows. Leases coordinate requests within one worker process; they are not a distributed lock.

## Detail and change handling

Refresh accepts current verified bytes. File-scoped pinned calls reject changed bytes. `GetServerLogRecord` also pins the ordinal and complete record hash: a changed file is accepted only when that exact record still matches, and the result says so. Clients keep the search snapshot for paging, nearby records and downloads. Append detection hashes the original-length prefix of the current bytes; caller-supplied record counts are not trusted.

## Native sources and errors

Windows and posting acquisition go through FerryWindowsEvents and FerryPostingLogs in `FerryEvidence.csfrag`. Native business reads use fixed BOs or read-only company-scoped table expressions with typed, allowlisted filters; literal text escapes backend metacharacters. Task children and rendering metadata are checked against their native parent. The 2024.2 lane omits `SysActivityReportRender` and reports rendering as unsupported coverage.

Ferry codes map onto LogLib's documented codes (`PublicCode` in `Common.csfrag`); `ProviderCode` keeps the original and Ferry's structured error tables arrive as `Provider__<table>` in `oErrorData`. ErrorData rows from the shared fragments move into the Function's `oErrorData` in the generated envelope. Mixed-success requests keep per-source provider codes, uncertainty, snapshot IDs and cleanup codes. Every limit is listed in [LogLib limits](LOGLIB-LIMITS.md).
