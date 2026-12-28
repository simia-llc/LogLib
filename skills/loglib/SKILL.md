---
name: loglib
description: Integrate, maintain, build, or document the LogLib evidence library and its native parser delegates. Use for LogLib API calls, server-log evidence identity, typed DataSet contracts, source adapters, parser consumers, and LogLib package builds. Use the Inlay workflow for app hosting or lifecycle changes.
---

# LogLib

Work with the user's selected LogLib checkout and authorized target. Explain in plain English what the returned records show. Here *evidence* means the diagnostic records LogLib reads: server logs, Windows events, posting logs, change history, activity, tasks, mail, calls and alerts. The library is separate from the Log app and shared Inlay/Ferry frameworks.

## Version and maintenance

This skill matches **LogLib 1.0.0** and is licensed under **Apache-2.0**, as in `LogLib/LICENSE`. It is shipped with the matching library source and documentation. For every library release, compare this skill and its interface metadata with `LogLib/contracts/contract.json`, the generated API reference and the limits page; update the matched version and affected workflows together. Run the release text scan and skill-contract regression before publishing. An installed version can differ: GetContract is authoritative for that installation.

## Orient once

Locate the user's selected LogLib source distribution containing `LogLib/`, `skills/loglib/`, and `docs/`. The proprietary Log app source and the publisher's tools are not required. With only an installed library, use GetContract and the matching public documentation through the customer's authorized Function client; ask for missing documentation rather than guessing signatures. Verify the specific source files needed for the task before editing or building. Read the repository's own instructions. A built package or manifest does not establish today's deployment or permission to use another environment.

Read the task-specific documentation from that root:

| Need | Read |
|---|---|
| Explain or use the library | `docs/guide/loglib-guide.md` |
| Implement or review a consumer | `docs/LOGLIB-AI-GUIDE.md` and needed sections of `docs/LOGLIB-API.md` |
| Exact Function/column types | `LogLib/contracts/contract.json`; GetContract for a live authorized installation |
| Browser example | `docs/examples/loglib-browser.mjs` |
| Native parser acquisition | `LogLib/src/ParserAcquisition.cs` |
| Native update/recovery | `docs/LOGLIB-INSTALL.md` and available Epicor Kinetic Function tooling |

Do not load the entire large schema reference for a one-Function question; find the relevant Function and table alias. If the checkout is missing, ask for its location before inventing current signatures. Documentation-only work uses source; it does not need deployment.

## All 26 Functions

There are 25 remote Functions with the common outputs below, plus native-only `GetParser`. Exact inputs, Notes markers, table aliases and .NET types are in `LogLib/contracts/contract.json` and `docs/LOGLIB-API.md`.

- `GetContract` — inputs: none.
- `CheckSourceAccess` — inputs: `iSource`, `iLocation`.
- `ListLogFiles` — inputs: `iLocation`, `iPageSize`, `iCursor`.
- `InvestigateServerLogs` — inputs: `iSelection`, `iQuery`, `iRefresh`.
- `GetServerLogRecord` — inputs: `iSelection`, `iOrdinal`, `iRecordHash`.
- `GetSurroundingRecords` — inputs: `iSelection`, `iOrdinal`, `iRadius`.
- `CheckServerLog` — inputs: `iSelection`, `iBaseline`.
- `ResolveLogDownload` — inputs: `iSelection`.
- `ManageLogCache` — inputs: `iSelection`, `iDelete`.
- `DownloadOpenedLog` — inputs: `iSelection`, `iOffset`, `iLength`.
- `PurgeLogCache` — inputs: `iDelete`.
- `CompareRecords` — inputs: `iAXml`, `iBXml`, `iIgnoreVolatile`.
- `QueryRecords` — inputs: `iSource`, `iQuery`, `iPage`, `iMaxRows`.
- `GetRecordDetails` — inputs: `iSource`, `iKeys`.
- `GetTaskParameters` — inputs: `iTaskNum`.
- `ListPostingLogs` — inputs: `iPage`.
- `GetPostingNode` — inputs: `iPosting`, `iNodeId`.
- `SearchPostingLog` — inputs: `iPosting`, `iNodeId`, `iText`.
- `ListChangeLogTables` — inputs: none.
- `QueryChangeHistory` — inputs: `iQuery`, `iPage`, `iMaxRows`.
- `GetRecordHistory` — inputs: `iSystem`, `iTable`, `iRecord`.
- `QueryActivity` — inputs: `iType`, `iText`, `iOrder`, `iPage`, `iMaxRows`.
- `GetActivityDetails` — inputs: `iType`, `iSequence`, `iPage`, `iMaxRows`.
- `ListEventChannels` — inputs: none.
- `QueryWindowsEvents` — inputs: `iQuery`.
- `GetParser` — inputs: none.

## Calling without a private setup

Use the customer's configured, authenticated Function client or the supported Function REST route for their installation. Do not invent a host, credential, library name, transport or permission. GetContract identifies the installed library version, API, parser, record model, schemas, limits and authenticated context. Require API 1 and the exact needed Function markers and types before calling. For an Inlay app, use its public bindings as described below; Inlay is not required for other consumers.

Every remote call returns `oData`, `oSuccess`, `oPartial`, `oMessage`, `oErrorCode`, and `oErrorData`. Check these even after HTTP success. Build the exact typed DataSet tables for that Function, including required columns and nulls; do not send a sparse criteria object. Use `LogLib/contracts/client-validation.mjs` and `docs/examples/loglib-browser.mjs` for public consumer examples. GetParser instead returns `oParser` and `oContractVersion`; it cannot be serialized for remote use.

Typical server investigation:

1. Call GetContract, then CheckSourceAccess for the intended source and canonical location.
2. ListLogFiles and follow every provider cursor, including empty filtered pages. Keep the selected canonical file rows.
3. Call InvestigateServerLogs with `iSelection`, `iQuery`, and `iRefresh`. Put the canonical Sources table in `iSelection` and the ServerQuery schema under the `Query` table name in `iQuery`. A first selection has empty `ExpectedContentSha256`.
4. Retain the returned file hashes, record ordinals, record hashes and `RecordModelGeneration`. Subsequent pages and filters pin the same accepted files. A refresh begins a new sequence.
5. For pinned searches, paging, detail and nearby reads, include one `RecordIdentity` row in `iSelection` beside Sources. Set `RecordIdentity.Generation` to the generation retained from the search. Nearby also needs the center record hash in `RecordIdentity.RecordHash`; detail takes its hash in `iRecordHash`. There is no separate generation Function parameter. A model mismatch requires a new search, not a guessed ordinal conversion.
6. Report rows with Coverage, Page, Scope and errors. Correlation, proximity and matching values are clues, not proof of causation.

## Record model and limits

`server-records-v2` groups untimed XML entries and text with the preceding top-level record having a `Utc` attribute. A new `Utc` attribute starts a record even when its value is invalid. Entries before the first timestamp stay separate. A record hash covers the complete canonical combined XML; the scheme remains `loglib.record.v1`. Never mix ordinal/hash pairs from older models. Public `GetParser.ParseFile` still returns physical top-level XML elements, not these grouped server records.

LogLib has **no MaxFiles** policy maximum. Select at least one file; process files sequentially and preserve per-file coverage. If an installed contract advertises MaxFiles, honor that installation.

Read `docs/LOGLIB-LIMITS.md` and the installed contract for the complete limits and their effects. Important distinctions:

- `MaxFileBytes`: 256 MiB per original file, an admission policy rather than a demonstrated failure point. Local tests reached 248 MiB; server tests reached 160 MiB. Neither proves all larger workloads.
- `MaxRows`: 500 per server result page, not a scan cutoff; native pages use `NativeRows` 100. `MaxQueryBytes` 96 MiB is metadata, not an enforced cumulative investigation budget.
- `WorkMilliseconds`: 20 seconds per acquisition, query batch or full-model parser call. `InvestigationMilliseconds`: 300,000 between files; this does not cancel an already-running file. `WaitMilliseconds`: 60,000 before BUSY on shared work.
- `MaxRequestBytes`: 256 KiB; `MaxResponseBytes`: 8 MiB. Oversized responses fail, never silently truncate. `MaxRadius`: 50 each side; `MaxSkip`: Int32 maximum. Native filter rows and values have no maximum of their own; `MaxRequestBytes` bounds them. QueryRecords search text is refused over `MaxSearchPatternChars` (4,000 characters as the database's LIKE pattern, each `[`, `%` and `_` counted as three), a measured SQL Server limit. Record comparison accepts up to `MaxRecordChars` per side, with `CompareElements` as the cost bound.
- `MaxRecordChars`: 1,048,576 characters. Server scans skip an oversized record with Partial coverage and stable ordinals, then continue. Public full-model parsing stops at its limit. Its separate totals are 100,000 records, 1,000,000 nodes, 32 Mi document characters and 128 MiB parsed bytes; depth 128 and attributes 256 also apply per record.
- Memory retention: 64 MiB per expansion, 128 MiB/16 entries per principal, 512 MiB/128 entries per worker. Eviction affects reuse, not completeness. Snapshot lifetime is 600 seconds sliding. Transfer chunks are 16 MiB server-side and 4 MiB for DownloadOpenedLog, independent of file admission.

Windows acquisition limits and continuation come from the installed Ferry provider; LogLib does not add an event-count or date-range maximum. A tested range is not a supported maximum. Do not invent caps or confuse cache, transfer, page and scan limits.

## Choose the correct boundary

- LogLib 1.0.0: API 1, parser contract 1, record scheme `loglib.record.v1`, server record model `server-records-v2`. There are 25 remote data Functions plus in-process `GetParser`. `PurgeLogCache` requires Security Manager.
- For Inlay clients, declare exact Function Notes markers, await `inlay.ready()`, resolve `application.bindings()`, and call returned installedLibrary/Function bindings with exact named inputs. Validate GetContract and authenticated context. Do not build a replacement bridge or send GetParser to the browser.
- For native parser reuse, acquire once per request with `ParserAcquisition.Acquire`. It validates one Parser table, one Capabilities:Object cell, and the exact versioned ValueTuple. Use named ParseFile, QueryParsed and CompareXml delegates. Do not persist delegates, add fallback tuple casts, or capture Session/Db/services.
- The caller owns the TextReader; parsing does not close it. Inputs are borrowed and returned DataSets are caller-owned. A caller-provided source hash is not independent byte authentication by the pure parser.
- LogLib reads recorded server data. Log's local imports, saved views, console capture, redaction and browser exports belong to the app, not imaginary LogLib endpoints.

## Preserve evidence identity and meaning

- Use returned canonical file identities. Allowed provider IDs are `FerryFileTransfer/FerryPlugin_FileTransfer` and `FerrySandbox/FerryPlugin_SandboxFolder`; use logical roots and canonical relative paths. Do not bypass Ferry with direct disk/native file-service calls.
- Start an unpinned server investigation with an empty ExpectedContentSha256. Pin accepted full-file hashes for changed filters, paging and details. A pinned cache hit intentionally reads the opened snapshot without contacting the provider. A deliberate refresh starts a new page sequence. An empty filtered listing page can still have a continuation.
- ContentSha256 identifies file bytes; RecordHash identifies one parsed record. GetServerLogRecord also requires its ordinal. A changed file is permitted for selected detail only if the exact ordinal and complete record hash still match. Keep the original search hash. Nearby, pinned paging and original downloads retain strict full-file identity.
- ResolveLogDownload returns a descriptor, not bytes or an indefinitely frozen file. Acquire through Ferry and verify location, length/ranges and final hash before publishing a download. Original-file admission is 256 MiB; a 16 MiB transfer chunk is not the file-size limit.
- Preserve oSuccess, oPartial, Coverage, Page, Scope and oErrorData. Empty complete results are valid. Partial evidence is not a complete scan. ProviderCode, Retryable, Uncertain, CleanupCode and SnapshotId survive failures; reconcile uncertain operations by the same ID before any retry.
- Query/Sources/Keys table aliases differ by Function. Native detail source names include singular task/call/alert. Preserve GUIDs, exact numeric text, all key parts, null, zero and false. Never truncate an Int64 identity into an Int32 key input.
- Native filters are typed allowlists combined with AND. Keep actual task, activity and posting parent checks. Native calendar dates are not silently UTC; recorded units remain explicit. Live pages and matching values do not prove a transaction snapshot or causation.
- Cache one complete searchable expansion, keyed by authenticated installation/company/user, canonical source identity, content hash and compatible parser/storage format. Do not key by query or unrelated UI/build changes. `search-first-v5` stores indexed, compressed lossless batches plus canonical record fragments; initial search builds summary/search facts, and selected detail hydrates one verified fragment. Bounded record-detail reuse is also principal/hash/ordinal scoped. Public ParseFile retains its full-model contract.
- Retain the accepted raw source and complete expansion in generated private `LogLibCache/<principal-hash>/sources/<source-id>/<content-hash>/` UserData locations through FerrySandbox. Publish create-only artifacts and the completion manifest last. Memory -> compatible disk expansion -> saved raw source rebuild -> original source is the reuse order. Incomplete acquisition is never admitted. A scan with explicitly skipped oversized records can be retained, preserving its Partial coverage and skipped ordinals. If retention fails, finish the scan and disclose the failure. Never retain request services/delegates/streams in caches; deep-copy arrays.
- Apply the ten-minute sliding lifetime to saved snapshots and memory reuse. Saved data is age-checked against Ferry's timestamps before any reuse or touch, on every path including Refresh and CheckServerLog; only fresh data is reused. Missing timestamps make the copy unavailable (`TIMESTAMP_UNAVAILABLE`), never deletable. Existence and ownership come from Ferry (stat plus `PublishedSha256`), never from the process cache. A snapshot is touched at most once per five minutes per server (slot claimed atomically), with a Ferry `Request.OperationId` when `metadataRecoveryVersion` is advertised; an uncertain touch is observed once with `metadata.status`, closed when settled, never replayed, and reported as an ErrorData row; a successful touch is not closed. Cleanup is lazy and bounded, with no timer. `PurgeLogCache` covers only the caller's own snapshots, including copies another server saved for that caller.
- A snapshot's owner is this server plus its IIS site, so recycled workers clean up their own snapshots. Ownership is checked before `retiring.json` is written; another server's snapshots are never deleted automatically; `PurgeLogCache` removes the caller's expired ones. Leases coordinate within one worker process only; they are not a distributed lock.
- A saved-cache failure other than a verified integrity failure is an ErrorData row, and the original source is read instead. An incomplete Ferry listing never proves an empty cache.
- Complete pinned evidence reuses its accepted snapshot without checking or reading the original provider again. Refresh/watch/current-source download deliberately read current source. `DownloadOpenedLog` returns up to 4 MiB of retained original bytes; the browser verifies the complete hash. `ManageLogCache` previews/deletes only the authenticated selected snapshot cache and is separate from the app's Clear results. Never expose generated UserData locations to the browser.
- Server-to-server range reads and upload chunk requests are 16 MiB; browser transfers are 4 MiB. Ferry native copy delegates own their buffers. Original-source admission is a separate 256 MiB limit; saved artifacts have their own budgets. Trust Ferry source identity without duplicate LogLib source hashing, while validating lengths, offsets, location, format and completion. See docs/LOGLIB-LIMITS.md before changing a limit; retention is not a search cutoff.

## Ferry providers and lanes

Use FerryWindowsEvents and FerryPostingLogs through FerryEvidence.csfrag for native acquisition. Do not read Windows event logs or posting logs directly. The optional app report-history source uses FerrySsrs/FerryPlugin_Ssrs and reports recorded job duration, not SSRS phase timings. Native 2024.2 lacks SysActivityReportRender; its lane reports that rendering capability as unavailable while newer lanes retain it. Match native 5.2.100 to 2026.100, 5.1.100 to 2025.2, and 4.3.200 to 2024.2.

## Build within scope

Edit `LogLib/src/*.csfrag` for behavior, `LogLib/scripts/native.py` for native compositions, `LogLib/scripts/define_contract.py` for contracts and native table projections, and `LogLib/src/ParserAcquisition.cs` for acquisition. Generated bodies, contract JSON and EFXJ are outputs. The application server deploys custom-code Functions, not a custom DLL. Change a native table projection only from the current target's table metadata.

From the repository root (replace `<company>`, `<owner>` and `<environment-id>` with the receiving values):

```text
python LogLib/scripts/build.py --lane <lane> --company <company> --owner <owner> --environment-id <environment-id> [--revision <n>] [--global-id <guid>]
python LogLib/scripts/define_contract.py
python LogLib/contracts/emit_reference.py
```

Build lanes one at a time (they share generated folders). `--revision` defaults to 1 and `--global-id` must come from the receiving library to update it in place. docs/LOGLIB-NATIVE-LANES.md has the lane table and the Ferry behaviors LogLib uses. Run `define_contract.py` and `emit_reference.py` after a contract change. None of these commands imports or publishes. If a contract change affects Log, rebuild the app with a new immutable app version for changed uploaded bytes.

Existing user authorization governs native actions. For an owned update, inspect the exact current target and before-image, import once through supported tooling, export the installed library again and compare bodies/signatures/Notes/references/mappings, check compiler diagnostics and published/enabled state, then check the needed runtime route. A timeout requires reconciliation before repeating the write. Do not modify Inlay, Ferry, providers or security as incidental library maintenance.

Report the local build, the native export comparison, native runtime checks, browser checks and ordinary-user checks separately. State the concrete remaining limits without treating an unavailable native target as a reason to stop independent local work. This skill supplies no deployment or environment permission.

Epicor is a trademark or registered trademark of Epicor Software Corporation registered in the United States and other countries. Kinetic is a brand of Epicor Software Corporation. Simia is independent and not affiliated with Epicor.
