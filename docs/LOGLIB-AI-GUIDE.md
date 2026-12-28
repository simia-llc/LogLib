# LogLib integration and maintenance guide for AI agents

This is an operational guide for **LogLib 1.0.0**, **API 1**, **parser contract 1**, and record identity scheme **`loglib.record.v1`**, and server record model **`server-records-v2`**. It describes maintained source, not a grant to deploy. In these documents, *evidence* means the diagnostic records LogLib reads: server-log records, Windows events, posting logs, change history, captured activity, tasks, mail, CRM calls and alerts. Start with the [human developer guide](guide/loglib-guide.md) when explaining the library to a person; use the [generated API reference](LOGLIB-API.md) for exact columns and signatures.

## Locate and identify the requested work

The library source distribution contains `LogLib/`, `skills/loglib/`, and `docs/`. The proprietary Log app source is not required. Use the checkout the user selected. Inspect its current instructions, package manifests, and relevant source before editing. A package manifest describes the package that was built, not what is currently installed.

Choose the narrow route:

| Task | Primary sources |
|---|---|
| Add a remote consumer | `contracts/contract.json`, `contracts/client-validation.mjs`, this guide, `docs/examples/loglib-browser.mjs` |
| Add a native parser consumer | `src/ParserAcquisition.cs`, [Pure parser contract](#pure-parser-contract-and-ownership) below and [Ownership and cache](LOGLIB-API.md#ownership-and-cache) in the API reference |
| Change parsing/querying | `src/Parser.csfrag`, `src/Query.csfrag`, `src/Common.csfrag` |
| Change server acquisition/cache | `src/Ferry.csfrag`, `src/Server.csfrag`, `src/Expansion.csfrag`, `src/Cache.csfrag` |
| Change a native source | `scripts/native.py`, `src/NativeValidation.csfrag`, the native table projections in `scripts/define_contract.py` |
| Change a contract | `scripts/define_contract.py`, producer, consumers and `contracts/emit_reference.py` output together |
| Import, publish, recover | [Installation and recovery](LOGLIB-INSTALL.md), exact authorized native target, available Epicor Kinetic tooling |
| Documentation only | Source; do not deploy anything only to write documentation |

There is no custom DLL deployment dependency. The application server receives the generated custom-code Function package. Log is a separate app; it must not package an app-owned duplicate of the shared LogLib backend.

## Remote contract

There are **25 remote data Functions** plus **GetParser**, which is native/in-process only. `PurgeLogCache` requires Security Manager; a consumer that does not offer cache administration can leave it unbound. Every remote Function returns:

```text
oData         System.Data.DataSet
oSuccess      System.Boolean
oPartial      System.Boolean
oMessage      System.String
oErrorCode    System.String
oErrorData    System.Data.DataSet
```

Read all outputs. An HTTP 200 does not mean success. Empty complete evidence is success. Partial usable evidence is success with `oPartial=true`; retain Coverage, Page, Scope and ErrorData. Fatal authorization/integrity failures discard evidence. Do not relabel a partial scan as complete because a page contains rows.

In an Inlay consumer:

1. Declare the needed dependencies using exact Function IDs and Notes markers from the contract.
2. Await `inlay.ready()` and read `inlay.application.bindings()`.
3. Resolve each returned `installedLibrary`/Function binding; do not hardcode an invented transport or library route.
4. Call GetContract. Validate API/parser versions, record scheme, needed markers and ordered input types, and nonempty server-returned EnvironmentId/Company/UserId.
5. Call `epicor.functions.call(binding.installedLibrary, binding.function, namedInputs)` using the exact public input names.
6. Fence asynchronous responses with the connection generation and authenticated context. Discard a stale response; it must not repopulate cleared evidence.

The [browser example](examples/loglib-browser.mjs) is an importable, non-auto-running consumer example. A different remote host needs its own authorized native Function transport, not a fabricated Inlay object.

## Schema traps to avoid

- `Query` aliases **ServerQuery**, **NativeQuery**, **ChangeQuery**, or **WindowsQuery**, depending on the Function.
- GetContract's returned `Sources` uses **SourceCatalog**. A server request's `Sources` uses the **Sources** selection schema.
- Detail `Keys` uses **EmailKeys**, **AuditKeys**, **TaskDetailKeys**, **AlertKeys**, or **CallDetailKeys**. The corresponding `iSource` values are `email`, `audit`, `task`, `alert`, and `call`.
- Optional `RecordKeys` uses **TaskKeys** for `task-messages`, **CallKeys** for `calls`, and **ChangeKeys** for change history. Task messages require their actual parent task number.
- A non-file CheckSourceAccess request uses an empty DataSet for `iLocation`, not a made-up Location row.
- Build all required columns with their exact names and types. Do not serialize a sparse criteria object as though it were a valid DataSet row.
- JSON may arrive with Decimal/Int64 integral columns or all-null String columns. Accept only the documented exact conversions; never silently round, clamp, or mutate borrowed inputs.
- Preserve `DBNull`/null, zero, false, empty strings, GUIDs, Int64/Decimal text companions, and empty key parts. Current scalar key parameters are Int32; a larger returned key is not permission to truncate it.
- User-facing `changes` is mapped to library source `change`. User-facing task/alert/call lists do not use the same plural names for detail calls.

## Server workflow and identity

LogLib has no `MaxFiles` policy maximum; per-file admission, request/response sizes and investigation time checks still apply. Honor any limit advertised by an older installed contract. Use returned `Files` rows from ListLogFiles. Provider pages may filter to zero supported filenames while still returning a continuation. Preserve provider/options with the cursor; reject repeated cursors rather than looping indefinitely.

An initial selection row has `SourceId`, `Plugin`, `Folder`, `Path`, and `ExpectedContentSha256: ""`. Copy the canonical SourceId from the library. Allowed providers are exactly `FerryFileTransfer/FerryPlugin_FileTransfer` and `FerrySandbox/FerryPlugin_SandboxFolder`. Folder is a named root; Path is relative and canonical. Supported files match `ServerLog-*.txt`. Direct disk, FileTransferSvc, ServerPathSvc, or Silica reads inside LogLib bypass its intended boundary.

InvestigateServerLogs inputs are **`iSelection`**, **`iQuery`**, and **`iRefresh`**. Its Query table uses:

```json
{
  "Text": "", "User": "", "Action": "", "Correlation": "",
  "FromUtc": "", "ToUtc": "", "MinDurationMs": null,
  "ExceptionsOnly": false, "HidePolling": true,
  "Category": "errors", "ExceptionType": "",
  "Skip": 0, "MaxRows": 100,
  "ReferenceField": "", "ReferenceValue": ""
}
```

Categories are `all`, `errors`, `slow`, `baq`, `bpm`, and `undated`. `slow` requires a nonnegative MinDurationMs. UTC boundaries need an explicit UTC marker/offset. Supported reference fields are empty, User, Action, Correlation, BAQ, BPM, Exception, or ErrorMessage; a nonempty field and value are a pair. Native filters are a separate allowlist; do not reuse server query fields there.

For repeated filters and paging, retain accepted Coverage content hashes in ExpectedContentSha256, the same file selection, and the same criteria; increase Skip. For a deliberate fresh investigation set `iRefresh=true`, discard previous paging continuity, and accept the new identity. A changing default newest-file search should refresh its inventory when starting a new search, not halfway through a pinned page sequence.

`Records.RecordHash` is the parsed-record fingerprint. `Records.ContentSha256` carries the trusted Ferry snapshot identity. LogLib acquires native snapshots, with range fallback up to 16 MiB and checks location, snapshot, offset, length and consistent content identity; it does not recompute per-range or whole-file SHA-256. The provider remains responsible for its content hash. GetServerLogRecord requires exactly one pinned source, `iOrdinal`, `iRecordHash`, and a `RecordIdentity` row inside `iSelection`. Set `RecordIdentity.Generation` to the generation retained from the search (`server-records-v2`); there is no separate generation Function parameter. A model mismatch requires a new search. GetSurroundingRecords also checks the model and needs the center record hash in `RecordIdentity.RecordHash`. It first reuses an available pinned snapshot without source I/O. On a cache miss it may return current detail after a whole-file change only if the same ordinal and complete parsed-record hash still match. Preserve the original selected file hash in the parent search; detail Coverage must not silently replace it. This is not a proof of append.

GetSurroundingRecords, pinned investigation paging, and ResolveLogDownload enforce full-file identity. CheckServerLog uses the accepted Baseline (Bytes, Records, ContentSha256, ModifiedText); caller counts do not prove added records. Append classification requires a matching old-length prefix hash. Watch reports change; it does not refresh a user's selection.

ResolveLogDownload returns **DownloadSource**, not bytes. Resolve it with current permissions and expected full hash, then use Ferry and verify location, length, ranges and final SHA-256 before publication. It can work on malformed XML because it does not parse or access the parsed cache. A descriptor does not freeze a source; a later transfer can correctly refuse changed bytes. Stop/cancel and release owned transfer resources when the context changes.

## Ferry providers and lane capabilities

FerryEvidence.csfrag adapts FerryWindowsEvents and FerryPostingLogs: Windows event and posting-log acquisition goes through those Ferry providers. Setup discovery uses the installed Ferry client. My report history is an optional app consumer of FerrySsrs/FerryPlugin_Ssrs and does not add LogLib Functions. Recorded job interval is not individual SSRS phase timing. The 2024.2 lane omits SysActivityReportRender and reports unavailable rendering statistics explicitly; the newer lanes retain them.

## Native source invariants

QueryRecords supports `audit`, `tasks`, `task-messages`, `email`, `calls`, `tracking`, `alerts`, and `alert-errors`. QueryChangeHistory and QueryActivity have separate contracts. Native pages are 1-based, live, and bounded; they are not a cross-page transaction snapshot. History sources page newest first: `tasks` by StartedOn then SysTaskNum, `audit` by LastActivityOn then ActivitySeq, `email` by SentOn then LogNum, `alert-errors` by SentDate, SentTime then ErrLogNum, and `calls` by OrigDate and OrigTime, all descending with a unique tie key; `Page.Ordering` states it. A task without a StartedOn sorts last. `tracking`, `alerts` and `task-messages` keep the service order. Filters are typed, allowlisted, ANDed, and applied before native paging. Repeated change filters remain separate predicates.

Keep the actual business-record GUID for GetRecordHistory, all three change/CRM key parts, actual posting parent/node IDs, and separate posting Found/Next continuation. Never replace a business key with a change-row GUID or infer a parent from a label.

Activity detail requires the recorded type and sequence and its authorized current-company parent. Rendering metadata with no company column must have a unique authorized parent; do not broaden that lookup. Parent checks for task parameters and messages also remain enforced.

GetContract and source prerequisite checks are not a promise of future read authority. Native role/company, BO/provider, and Windows channel rights apply to the actual read. Reading Windows events requires a Windows Kinetic host. Log's HAR/Event XML imports and console capture are browser functionality, not new LogLib APIs.

## Pure parser contract and ownership

GetParser outputs `oParser: DataSet` and `oContractVersion: Int32`. The carrier contains one table named Parser, one object column named Capabilities, and one row containing exactly:

```csharp
ValueTuple<
    Func<TextReader, DataSet, DataSet>,
    Func<DataSet, DataSet, DataSet>,
    Func<string, string, bool, DataSet>>
```

Use the maintained `ParserAcquisition.Acquire` helper to validate once and expose named `ParseFile`, `QueryParsed`, and `CompareXml` delegates. Acquire once per native request. Do not cache the delegates across requests, serialize the carrier, return it to a browser, or add fallback tuple casts. Parser closures carry pure helpers, not Session, Db, source authorization or service proxies.

ParseFile borrows its TextReader and options; the caller disposes the reader. ParseOptions requires SourceId and FileName with a nullable SourceContentSha256; optional Limits may only lower supported ceilings. A provided hash is the caller's assertion, not an authentication performed by the pure parser. Returned DataSets are caller-owned. Preserve ParseCoverage. QueryParsed borrows the model and Query; do not modify either concurrently.

CompareXml is positional with expanded XML names. `ignoreVolatile` removes only Utc, correlationId, pid, tid and machine attributes. DTD/external entities are refused. Parsed detail is not original file bytes. Do not introduce arbitrary XML evaluation or a claim of semantic canonicalization.

## Cache, bounds, and failure handling

An accepted log has two cache layers: a bounded memory expansion and a saved source plus versioned searchable expansion in Ferry UserData. Reads resolve memory first, then the saved expansion, then a rebuild from the saved source. Only when those are unavailable does LogLib reacquire the original; pinned pages and nearby records still reject changed contents. Normal application access and authenticated installation/company/user partitioning remain in force.

Both cache layers use a ten-minute sliding window. Saved data is age-checked against Ferry's timestamps before any reuse or extension, on every path including Refresh and CheckServerLog; only fresh data is reused. With no Ferry timestamps the copy is unavailable (`TIMESTAMP_UNAVAILABLE`) and never deleted automatically. Existence and ownership come from Ferry (stat plus `PublishedSha256`), never from the per-process manifest cache. Use extends a saved snapshot at most once per five minutes per server (the slot is claimed atomically) through a Ferry metadata edit that carries its own `Request.OperationId` when FerrySandbox advertises `metadataRecoveryVersion`. An uncertain extension is observed once with `metadata.status` under that ID, closed when settled and never replayed; a successful one needs no close; any extension that did not definitely complete is an ErrorData row (Stage `Retention`, Code `RETENTION_FAILED` or `RETENTION_UNCERTAIN`, SnapshotId = the operation ID). Cleanup is lazy: cache work triggers a sweep of at most 32 expired snapshots, at most once a minute per user per server. No timer, background job, or deletion of original logs is involved. the app's Clear results clears its workspace; ManageLogCache previews artifact count/space and deletes the selected saved snapshot, and an incomplete Ferry listing is reported as incomplete rather than empty.

A saved snapshot's owner is the server plus its IIS site, so recycled workers clean up their own snapshots. Ownership is checked before anything is written; another server's snapshots are never deleted automatically. PurgeLogCache (Security Manager, `iDelete` false to preview) removes only the caller's own expired snapshots that cleanup leaves (orphans, interrupted deletions, and copies another server saved for that caller), rechecking each age under its lease.

A saved-cache failure other than a verified integrity failure never fails the request: it is an ErrorData row (Stage `CacheExpiry`, `CacheRead`, `CacheCleanup` or `Retention`) and the original source is read instead. A verified publication whose transfer close failed is `STORAGE_CLEANUP_PENDING` on a successful save. Ferry error codes outside LogLib's table map to the nearest documented code, `ProviderCode` keeps Ferry's code, and Ferry's own error tables arrive in `oErrorData` as `Provider__<table>`.

Expansion format search-first-v5 is independent of the UI/library build. Data is published before the completion manifest; incomplete generations are ignored. The accepted source remains available for a parser-format rebuild. Prepared source/packed buffers are temporarily held in memory: Ferry upload.acquire accepts a complete known-size/hash source and is not an incremental producer API. Native copying uses request-scoped delegates, with 16 MiB server range fallback/upload requests; browser transfers use 4 MiB. No per-range or whole-source rehash is added by LogLib; Ferry supplies the source identity and verifies its own transport/storage.

The search-first scan retains exact search values, record identities, reference values, exception summaries and canonical record fragments. It scans the complete file and preserves value boundaries. XML detail tables and stack frames are produced only for selected records. Disk detail uses the batch directory to read one contiguous required window; a partial window is never admitted as a complete memory expansion. Public ParseFile remains the separate full-model contract.

A failed cache write does not make a complete search partial; Cache.Reason, diagnostics and an ErrorData row disclose that reuse was not saved, with the transfer's SnapshotId when it is uncertain. Missing artifacts, malformed data and access errors are distinct. Compatible code updates reuse saved expansions. Refresh reacquires current contents, resets paging and can reuse a matching saved expansion. The 256 MiB original-source policy does not limit larger cache artifacts; see [LogLib limits](LOGLIB-LIMITS.md) for separate admission and transport policies.

## Build

Run from the repository root with Python 3.10 or later. Replace `<company>`, `<owner>` and `<environment-id>` with your values; see [native lanes](LOGLIB-NATIVE-LANES.md) for every lane:

```text
python LogLib/scripts/build.py --lane 2026.100 --company <company> --owner <owner> --environment-id <environment-id>
```

After a contract change in `scripts/define_contract.py`, regenerate the contract, the API reference and the client validation module:

```text
python LogLib/scripts/define_contract.py
python LogLib/contracts/emit_reference.py
```

The build writes a local EFXJ package; it never imports or publishes a native library. If changing native shapes, inspect the current target's table metadata rather than guessing a projection.

If a contract change affects a consumer, that consumer is rebuilt and released with a new version of its own. Documentation-only work does not require a new consumer version or native import.

## Native updates and completion claims

Existing user authorization governs target and scope. For an owned native update: inspect current identity and target; preserve a valid before-image (export the installed library); import once through the supported route; export the installed library again and compare bodies/signatures/Notes/references/mappings; check compiler diagnostics and publish/enable state; then check the relevant runtime behavior. A timeout blocks the dependent retry until reconciled, not unrelated local work.

Keep separate what was built locally, what an export from the server showed, what ran on the server, what was seen in the browser, and what an ordinary user (not an administrator) can do. A result on one environment does not grant authority on another. Do not change shared Inlay, Ferry or provider installations as incidental cleanup.

Finish with the changed contract/source, checks performed, exact package identity when relevant, actual native scope, cleanup, and unverified conditions.

### Server batch path

`ParseFileBatched` is a private helper, not a remote or public delegate. `ExpandFile` uses the search-first scan, derives search values and diagnostic counts once, packs compact searchable tables and canonical record fragments, and consumes the current request in that same pass. `QueryBatches` combines all batch summaries while returning the requested page. `RangeBatches` retains the requested detail/nearby rows. `VisitExpansion` reads only overlapping batches for detail, and skips XML detail tables for searches. Text values keep their original boundaries; concatenating them could create false matches. Cold fills finish the file even if the requested detail is early. Server expansions retain the verified source byte length in a private Snapshot table. CachedSnapshot is lookup-only and cannot fill an entry without acquisition. Search/detail/nearby can use it when ExpectedContentSha256 is present and refresh is false; the app preserves that hash across filter changes. Refresh explicitly bypasses the snapshot lookup and starts page one. If compact retention crosses the entry policy, retained batches are discarded while the full scan and current result continue. Incomplete expansions are never admitted. Cache copies explicitly clone binary cells to preserve ownership. ManageLogCache, DownloadOpenedLog and PurgeLogCache are narrowly scoped remote cache operations; they do not change the parser tuple or the other Function signatures.

Detail and nearby `Coverage.RecordsScanned` report the records examined when building the reused file expansion; `Matches` counts the returned range rows. A hit does not imply that those records were reparsed during this request. Detail completeness remains scoped to the requested range; search coverage describes the full file.

A server-log record larger than `MaxRecordChars` is skipped and keeps its ordinal. The file's Query Coverage is Partial with `FailureCode` `LIMIT_REACHED` and a `LimitReason` giving the count and ordinals; paging over the other records is unaffected. `GetServerLogRecord` on a skipped ordinal fails with `LIMIT_REACHED` ("too large to show"), not `NOT_FOUND`. See [LogLib limits](LOGLIB-LIMITS.md#oversized-records).


### Native change-history edge cases

The database represents SysRevID as eight big-endian bytes; native BO rows may represent it as an unsigned integer. SysRevIDText preserves the exact decimal revision. The legacy nullable Int64 column is null if the unsigned value exceeds Int64.MaxValue. Never cast or stringify a binary rowversion as an ordinary signed integer. GetChgLog can return null when no history is retained; return a complete empty ChgLog table, not a failed source or invented evidence. Code must handle both Db binary and BO numeric revisions and a null history response.

Epicor is a trademark or registered trademark of Epicor Software Corporation registered in the United States and other countries. Kinetic is a brand of Epicor Software Corporation. Simia is independent and not affiliated with Epicor.
