---
report_id: loglib-guide
generated_from: loglib-guide.json
title: "Working with LogLib"
updated: "2026-11-18"
---
# Working with LogLib

Read diagnostic evidence from Epicor Kinetic software through a defined contract, preserving source facts and incomplete results.

`LogLib 1.0.0` · `API 1` · `Parser contract 1` · `For human developers`


<a id="overview"></a>

## Start here — What the library provides

LogLib is the reusable evidence library behind Log. It can also serve other consumers.

LogLib reads supported Kinetic evidence, meaning the diagnostic records Kinetic software keeps, and returns structured tables. It handles server logs, tasks and messages, system activity, email logs, CRM calls, alerts, posting logs, change history, captured activity, and Windows events on a suitable host. It also provides a parser that a separate native C# consumer can use on text it already owns.

The Log app is one consumer. It supplies the interface, local HAR/Event XML imports, browser comparisons, saved views, redaction, and exports. Those features are not extra LogLib endpoints. LogLib does not provide a general file browser, arbitrary SQL endpoint, business-record update API, or persistent investigation store.

LogLib is read-only with respect to business evidence. Its file reads can create and clean up transient Ferry snapshots, and it maintains bounded memory and saved UserData caches. Read-only does not mean that no temporary infrastructure state exists.

Start with [calling methods](#calling), [server workflow](#server-workflow), [other sources](#native-sources), or [parser ownership](#parser). The [exact API reference](../LOGLIB-API.md) defines every parameter and table column. The [AI guide](../LOGLIB-AI-GUIDE.md) gives agents a concise integration and maintenance procedure.

<a id="architecture"></a>

## Responsibilities — How the pieces fit

The library keeps source access, parsing, and presentation separate.

![Log uses Inlay, LogLib and the installed Ferry client. LogLib uses Ferry source/storage and evidence providers plus fixed Kinetic services. Native consumers acquire the pure parser separately.](assets/loglib-dependencies.svg)

*LogLib dependencies and the two consumer routes. The Mermaid source is in diagrams/loglib-dependencies.mmd.*

| Piece | Responsibility |
| --- | --- |
| Inlay | Launches the Log app and supplies the authenticated bridge, installed bindings, and app configuration. LogLib itself does not require the Log UI. |
| LogLib | Defines supported evidence queries, enforces typed inputs and bounds, checks context/access, parses records, and returns scope and failure facts. |
| Ferry and providers | Own file acquisition, transfer integrity, storage, Windows-event and posting-log acquisition, and source discovery. LogLib retains typed projection and application access policy. The optional app report-history source uses FerrySsrs through the installed browser client. |
| Kinetic services and read-only table access | Read native evidence through fixed service methods or company-scoped expressions. |
| Pure parser | Parses caller-supplied text, queries the parsed model, and compares XML. It has no source-read authority. |

The current file providers allowed by LogLib are **FerryFileTransfer/FerryPlugin_FileTransfer** and **FerrySandbox/FerryPlugin_SandboxFolder**. The Sandbox provider may depend on Silica; LogLib has no direct Silica reference. Shared frameworks remain independently managed. A task to maintain this library is not an instruction to upgrade Inlay or Ferry.

**Access.** Apart from GetContract and GetParser, every Function requires a Security Manager or a member of the `LogView` security group (PurgeLogCache requires a Security Manager). ListChangeLogTables, QueryChangeHistory, QueryActivity and GetActivityDetails read the Ice.ChgLog and Ice.SysActivity tables directly, filtered only by the current company. LogView therefore grants company-wide read of change-log and captured-activity records, including before and after values; Kinetic table and field security does not narrow them. Grant LogView only to people allowed to see that data. GetContract (connection metadata: the library contract, current company and user) and GetParser (the in-process parser, no data) work without LogView, so a consumer can explain a missing permission. See [What LogView allows](../LOGLIB-INSTALL.md#what-logview-allows).

<a id="calling"></a>

## Choose a calling method — Remote data calls or native parser delegates

LogLib 1.0.0 publishes 26 Function definitions: 25 return data, and one returns in-process parser capabilities.

| Route | Use it for | What comes back |
| --- | --- | --- |
| Remote Functions | A browser app or another client reading authorized server evidence. | Named scalar outputs and DataSets. No executable delegate carrier is sent to the browser. |
| GetParser | A separately compiled native C# consumer processing text it already has. | oParser: DataSet containing an exact typed delegate tuple; oContractVersion: Int32. It is valid only in-process. |

For an Inlay app, declare the needed LogLib Function dependencies using their exact Notes markers. Call **inlay.ready()**, resolve **application.bindings()**, and invoke the returned **installedLibrary** and Function with the exact named inputs. Do not assume the installed library name, replace native inputs with a generic JSON dispatcher, or send GetParser through the browser bridge.

Call **GetContract** when connecting. Verify API version 1, parser contract 1, record scheme **loglib.record.v1**, needed Function markers and parameter types, and the returned environment/company/user. The context comes from the library and authenticated session; do not invent it from a browser preference. The included [browser example](../examples/loglib-browser.mjs) shows binding resolution, contract validation, a bounded file search, and partial-result handling.

A non-Inlay remote consumer must use an authorized native Function route and the same named inputs and contract checks. This guide does not supply credentials or change permissions.

<a id="results"></a>

## Read the entire response — Success, partial evidence, and failures

An HTTP success is not the library's evidence result.

| Output | Meaning |
| --- | --- |
| oSuccess | True means the Function returned a usable result. Check partial and coverage before calling it complete. |
| oPartial | True means usable but incomplete evidence or comparison. Retain the warning with the data. |
| oData | The requested tables, often including Scope, Page, Coverage, or Cache. |
| oMessage | A readable explanation of the overall outcome. |
| oErrorCode | The overall failure code when the operation fails. |
| oErrorData | Structured per-source failures and provider/retry/uncertainty/cleanup facts. Inspect it on partial success as well as failure. |

A complete empty result is valid success. Incomplete usable evidence has **oSuccess=true** and **oPartial=true**. Fatal authorization or integrity failures discard evidence. Mixed server-file failures can preserve usable results from other files along with their separate failures.

**Coverage** identifies the source, stage, status, full-content hash when known, bytes, records scanned, matches, completeness, limit reason, failure code, and message. **Page** carries page size, continuation or HasMore, ordering, snapshot consistency, and scan completeness. **Scope** identifies the requested source and authenticated company/user. Do not replace these with a single row count.

An ErrorData row may include **ProviderCode**, **Retryable**, **Uncertain**, **CleanupCode**, and **SnapshotId**. Preserve all of them. A retryable flag is not permission to replay an uncertain snapshot creation or native mutation. Reconcile the same operation/snapshot first. A cleanup failure after a successful read remains a material part of the result.

**ProviderCode** keeps the provider's own code. When Ferry returns a code outside this table, oErrorCode carries the nearest documented code: SOURCE_UNAVAILABLE, PLUGIN_UNAVAILABLE and UNSUPPORTED_OPERATION become DEPENDENCY_UNAVAILABLE; INTEGRITY becomes INTEGRITY_FAILURE; any other unlisted code, including OPERATION_CLOSED and RECOVERY_REQUIRED, becomes SOURCE_FAILURE. Ferry's own structured error tables are added to oErrorData as **Provider__<table>**.

Saved-cache problems never fail an investigation; they arrive as ErrorData rows while the original source is read. Their Stage is **CacheExpiry**, **CacheRead**, **CacheCleanup** or **Retention**. ProviderCode **TIMESTAMP_UNAVAILABLE** means Ferry gave no time for the saved copy, so its age is unknown; it is not reused and never deleted automatically. Retention rows use **RETENTION_FAILED** or **RETENTION_UNCERTAIN** for a lifetime extension that did not definitely complete (SnapshotId is its Ferry operation ID) and **STORAGE_CLEANUP_PENDING** for a verified save whose transfer could not be closed.

| Code or condition | Consumer response |
| --- | --- |
| INVALID_REQUEST | Correct the schema, supported value, key, or bound. Do not silently strip fields until it works. |
| ACCESS_DENIED | Stop that read and surface the current context/access failure. |
| SOURCE_CHANGED | Preserve the accepted evidence. Offer an explicit fresh read rather than silently substituting new bytes. |
| RECORD_MODEL_CHANGED | The request is missing the current record-model Generation, or carries an older one. Search again; never reuse an old ordinal or record hash. |
| LIMIT_REACHED or incomplete coverage | Retain the stated bound and narrow the work. A later page is not automatically a remedy for an incomplete scan. |
| NOT_FOUND | Report that the selected source or record is unavailable in this scope. |
| BUSY | A bounded fill/concurrency gate is occupied. Follow retry metadata without hiding the failure. |
| INTEGRITY_FAILURE / INTEGRITY | Refuse the evidence; investigate identity, hash, or range verification. |
| PARSE_FAILURE | The source could not be parsed. Original-file resolution is a separate operation and does not require successful XML parsing. |
| DEPENDENCY_UNAVAILABLE / SOURCE_FAILURE | Inspect the named dependency or authorized server diagnostics; retain structured provider facts. |
| STORAGE_FAILURE | A saved-cache operation failed: a cache-management or download call that needs the saved copy, or a saved-cache problem reported in ErrorData. Searches never fail for this reason; they read the original source. Keep ProviderCode, Uncertain and SnapshotId; reconcile an uncertain save before saving again. |
| REPRESENTATION_LIMIT | A source value does not fit API 1's type (for example a Windows event scan count above Int32). Narrow the request; the value is refused rather than truncated. |
| UNSUPPORTED_PLATFORM | Use an appropriate source or supported host, such as Event Viewer XML in the Log app instead of live Windows collection. |

<a id="server-workflow"></a>

## Server files — A complete server-log workflow

Use returned identities and hashes rather than reconstructing them from captions.

1. Build **iLocation** with one **Location** row: Plugin, Folder, and Path. Folder is a logical provider root; Path is a canonical relative path using forward slashes. Absolute paths, drive letters, traversal, empty path segments, and unsupported providers are refused.
2. Call **ListLogFiles** with a positive page size and a cursor. Continue while the returned cursor requires it; a filtered provider page can contain no matching files and still have a continuation. Listing is nonrecursive and accepts ServerLog-*.txt files.
3. Copy the returned SourceId, Plugin, Folder, and Path into **iSelection.Sources**. Select at least one file; LogLib has no file-count maximum. The five-minute investigation budget and 256 MiB per-file admission limit still apply. Start **ExpectedContentSha256** as an empty string for an unpinned first read. SourceId is a canonical generated identity, not the filename.
4. Call **InvestigateServerLogs** with **iSelection**, a **Query** table using the ServerQuery schema, and **iRefresh=false**. Preserve results, Coverage, and accepted content hashes together.
5. For another result page, keep the same criteria and files, put accepted hashes into ExpectedContentSha256, and advance **Skip**. Do not reinterpret a changed file as the old result's next page.
6. For selected detail, pass exactly one source with its accepted file hash, the record **Ordinal**, and its **RecordHash** to **GetServerLogRecord**.
7. Use **GetSurroundingRecords** for bounded neighbors, **CheckServerLog** for an explicit change check, and **ResolveLogDownload** for a verified original-file descriptor.
8. A deliberate fresh investigation uses **iRefresh=true** and resets paging. It accepts current source identity; keep this choice visible to the consumer.

The ServerQuery request includes all defined columns, including empty string filters, nullable MinDurationMs, booleans, Skip, and MaxRows. Send every field, not only the ones you filled in. Categories are the supported contract values, not arbitrary UI captions. Duration criteria use milliseconds. UTC boundaries need an explicit UTC marker or offset. Exact user/action/correlation/reference matching differs from literal text searching.

Parsing and filtering occur before paging the available matches. Scan summaries and diagnostics can describe more than the returned page. They still inherit any acquisition, parse, or work-limit gaps. For exact columns and supported categories, use the API reference and maintained Query.csfrag validation.

![The server reuses an opened cached snapshot without source I/O; Refresh or a cache miss reads verified source contents.](assets/loglib-evidence-flow.svg)

*An opened snapshot supports searches and details without a new source read. Refresh explicitly checks current contents.*

<a id="identity"></a>

## Evidence identity — What changes when a file grows?

File identity and record identity answer different questions.

**ContentSha256** identifies the complete verified file bytes. **RecordHash** identifies the complete bounded parsed representation of one record, and **Ordinal** identifies its position in that file. The parsed representation is not the raw byte slice. Never substitute one hash for the other.

Searches, pages, nearby records and details reuse the opened snapshot while it is cached; source changes are picked up by Refresh. GetServerLogRecord requires the original file hash as well as the record position and hash. If that snapshot is no longer cached and a new read is necessary, it may return detail from a changed file only when that exact position still contains the same complete parsed record. The response discloses current acquisition and original-selection information. This proves the selected record still matches; it does not prove the change was an append or that other records stayed unchanged.

Nearby reads, pinned paging, and original downloads keep strict whole-file identity. Detail from current bytes must not replace the consumer's accepted search hash. A locator that intentionally finds a current record also must not silently advance another search's snapshot.

CheckServerLog compares the accepted baseline with verified current bytes. Append detection checks the old-length prefix hash; an added-record count also needs a complete bounded prefix parse. Caller-supplied counts alone are not trusted. A watch result reports change; the consumer decides when to refresh.

![A file hash match permits pinned operations. A changed hash requires explicit refresh except selected detail can proceed when ordinal and parsed-record hash still match.](assets/loglib-file-change.svg)

*These identity rules apply when a new source read is needed. An available opened snapshot is reused directly.*

ResolveLogDownload returns **DownloadSource** with the provider location, file name, byte length, and full content hash. It does not return a byte stream or freeze the file indefinitely. Use Ferry to acquire the bytes, verify descriptor identity and lengths, then verify the final content hash before offering the file. LogLib's acquisition ceiling is 16 MiB even though Log's generic browser download buffer permits up to 64 MiB. A second read can fail if the file changed in between.

<a id="native-sources"></a>

## Native evidence — Use the right Function and key

Source names, table aliases, and parent keys are part of the contract.

| Workflow | Functions and important inputs |
| --- | --- |
| Discovery/access | GetContract; CheckSourceAccess. For a non-file source, iLocation is an empty DataSet. A prerequisite check does not grant future read access. |
| Native lists | QueryRecords for audit, tasks, task-messages, email, calls, tracking, alerts, or alert-errors. iPage is 1-based; iMaxRows is 1-100. Tasks, audit, email, calls and alert-errors come newest first; Page.Ordering names the order. |
| Native record detail | GetRecordDetails uses singular detail source names: task, audit, email, call, alert. Supply the corresponding schema under the table name Keys. |
| Task parameters/messages | GetTaskParameters uses the real task number. QueryRecords task-messages requires RecordKeys with TaskNum. Parent access is checked. |
| Change history | ListChangeLogTables, QueryChangeHistory, GetRecordHistory. A business record's GUID and ERP/ICE table identify its history; a change-log row GUID does not. |
| Captured activity | QueryActivity with recorded iType and order recent, count, or runtime; GetActivityDetails with the exact type and sequence. Detail paging is separate. |
| Posting | ListPostingLogs; GetPostingNode and SearchPostingLog using the posting GUID and exact node text. Preserve distinct Found/Next continuation identifiers. |
| Windows | ListEventChannels and QueryWindowsEvents. This is a bounded scan with platform, channel-right, date, row, byte, and time limits. |
| XML comparison | CompareRecords remotely, or the pure CompareXml delegate. This operation compares supplied XML and does not save it. |

The table name **Query** has different schemas for server, native, change-history, and Windows requests. The table name **Sources** is a catalog in GetContract and a file-selection table in server requests. Use the function-specific alias map instead of assuming same name means same shape.

Native filters are typed allowlisted predicates, combined with AND. Date filters on native BO records use their recorded calendar semantics; they are not automatically UTC. Text search escapes backend metacharacters and searches only the listed fields. The caller cannot provide arbitrary where clauses, table expressions, service names, or SQL.

Use exact native keys. Current scalar key inputs are Int32 even when returned metadata contains Int64 values; do not truncate a larger value to make it fit. Preserve empty key parts, zero, false, DBNull/null, and exact numeric text companions. When related rendering metadata lacks a company column, the adapter verifies its unique authorized parent before returning it.

Native pages are live reads, not a database transaction snapshot. Captured counts depend on what was enabled and retained. Email success is not recipient delivery. Current alert settings do not establish past settings. Keep these source meanings in consuming interfaces.

<a id="parser"></a>

## Native C# reuse — Acquire the pure parser once per request

The carrier is a transport within the native process, not a service endpoint for JavaScript.

Call the published library's GetParser from a native consumer with the declared library reference. Pass **oParser** and **oContractVersion** to **ParserAcquisition.Acquire**. That helper checks version, the single Parser table, its single Capabilities:Object column and row, the exact tuple type, and non-null delegates. Consumer logic then uses named delegates rather than repeating casts.

The tuple contains **ParseFile(TextReader, DataSet) → DataSet**, **QueryParsed(DataSet, DataSet) → DataSet**, and **CompareXml(string, string, bool) → DataSet**. Acquire once during the supported request and reuse the delegates for its work. Do not serialize them, retain them across requests, or capture Session/Db/service proxies in parser closures.

ParseFile takes a required ParseOptions row: SourceId, FileName, and nullable SourceContentSha256. The optional Limits table can lower supported ceilings, not raise them. A supplied source hash is an assertion from the caller's acquisition path; the pure parser does not independently authenticate bytes or permissions. QueryParsed uses the same ServerQuery schema under the table name Query.

The caller owns and disposes the TextReader. The parser does not close it. Inputs are borrowed and must not be mutated while a call is using them. Returned DataSets belong to the caller. The parsed model contains structured records, nodes, attributes, exceptions, frames, metrics, references, and parse coverage; it is not a retained raw byte buffer. Check ParseCoverage and completeness before presenting a whole-file result.

The acquisition helper is [ParserAcquisition.cs](../../LogLib/src/ParserAcquisition.cs). A consumer Function in another library references LogLib, calls GetParser, passes both outputs to Acquire, builds the ParseOptions and Query tables with the exact column names and types from the [API reference](../LOGLIB-API.md), and disposes its own reader. Code that compiles locally still has to compile in the Kinetic Function Library.

XML comparison uses expanded element names and positions. With ignoreVolatile enabled, only **Utc**, **correlationId**, **pid**, **tid**, and **machine** are excluded. It is bounded to MaxRecordChars (1,048,576 characters) per input, 5,000 elements, and 2,000 differences. Read the Comparison completeness result; it is not XML semantic canonicalization.

<a id="cache"></a>

## Performance and ownership — Reuse an accepted snapshot

A warm read can avoid parsing, but it must still prove current access and file contents.

An accepted log has two cache layers: a bounded memory expansion and a saved source plus versioned searchable expansion in Ferry UserData. Reads resolve memory first, then the saved expansion, then a rebuild from the saved source. Only when those are unavailable does LogLib reacquire the original; pinned pages and nearby records still reject changed contents. Normal application access and authenticated installation/company/user partitioning remain in force.

Both cache layers use a ten-minute sliding window. Saved data is age-checked against Ferry's timestamps before it is reused or extended, including on Refresh and change checks. Use extends a saved snapshot at most once every five minutes, so it stays saved for five to ten minutes after its last use. Each extension is a Ferry metadata edit with its own operation ID when Ferry supports metadata recovery; an uncertain one is checked once by that ID and never repeated. Cleanup is lazy: cache work triggers a sweep of at most 32 expired snapshots, at most once a minute per user per server. No timer, background job, or deletion of original logs is involved. The Log app's Clear results clears its workspace; **ManageLogCache** previews artifact count/space and deletes the selected saved snapshot. If Ferry's listing was incomplete, its status says the cache state could not be confirmed instead of claiming nothing is saved.

A saved snapshot belongs to the server and IIS site that saved it, so a recycled worker cleans up its own snapshots. LogLib never deletes another server's snapshots automatically. **PurgeLogCache** (Security Manager; preview with iDelete=false) removes the caller's own expired snapshots that cleanup leaves, including copies another server saved for that caller. It never removes a snapshot in its lifetime or one whose age is unknown.

Expansion format search-first-v5 is independent of the UI/library build. Data is published before the completion manifest; incomplete generations are ignored. The accepted source remains available for a parser-format rebuild. Prepared source/packed buffers are temporarily held in memory: Ferry upload.acquire accepts a complete known-size/hash source and is not an incremental producer API. Native copying uses request-scoped delegates, with 16 MiB server range fallback/upload requests; browser transfers use 4 MiB. No per-range or whole-source rehash is added by LogLib; Ferry supplies the source identity and verifies its own transport/storage.

The search-first scan retains exact search values, record identities, reference values, exception summaries and canonical record fragments. It scans the complete file and preserves value boundaries. XML detail tables and stack frames are produced only for selected records. Disk detail uses the batch directory to read one contiguous required window; a partial window is never admitted as a complete memory expansion. Public ParseFile remains the separate full-model contract.

A failed cache write does not make a complete search partial; Cache.Reason, diagnostics and an ErrorData row disclose that reuse was not saved. Missing artifacts, malformed data and access errors are distinct. Compatible code updates reuse saved expansions. Refresh reacquires current contents, resets paging and can reuse a matching saved expansion. The 16 MiB original-source policy does not limit larger cache artifacts; see [LogLib limits](../LOGLIB-LIMITS.md) for separate admission and transport policies.

<a id="bounds"></a>

## Bounds and types — Work within the limits

Every bound LogLib applies, and what happens when it is reached.

| Area | Important defaults or ceilings |
| --- | --- |
| Server reads | 8 files; 16 MiB per acquired file; up to 500 returned rows per page. Skip and ordinal use their 32-bit type ranges. Server scans are not bound by a total model size, record count or file-set byte budget; a 5-minute investigation bound and a 60-second wait bound apply. |
| Envelopes | 256 KiB request limit; 8 MiB combined response budget with envelope headroom. |
| Native paging | 100 rows per page; any page whose row offset fits a 32-bit integer; at most 8 typed filters. Change-log table lists and task parameters are returned in full. |
| Pure full-model parser | ParseFile retains depth 128, 100,000 records, 1,000,000 nodes, 256 attributes per element, 1,048,576 recorded characters per record, and 128 MiB model accounting. The server batch path retains individual-record/XML protections but releases each batch instead of stopping at cumulative record/node/model ceilings. |
| Nearby records | Radius 0-50; one selected source. |
| Cache | 64 MiB per entry; 128 MiB and 16 entries per principal; 512 MiB and 128 entries per worker. Same-content fills are shared; there is no fill-count limit. |

JSON DataSet transport can represent an integer as Decimal or Int64 and can lose the declared type of an all-null nullable column. The boundary accepts only exact integral values within the declared range. Fractional or overflowing values are rejected. Decimal criteria can use exact invariant text; do not round through a JavaScript Number first. Nullable values remain null/DBNull. Fields with exact text companions should use those for display and identity when JavaScript cannot preserve the native numeric value.

Fields named TimeUtc, AcquiredUtc, LastAccessUtc, or ExpiresUtc use UTC. Native dates retain their source or unknown time-zone semantics. Server durations are milliseconds; the Log UI presents seconds for its slow threshold. Report-rendering time is milliseconds and report size is KB. Do not assign units to other native runtime values without supporting source metadata.

See [LogLib limits](../LOGLIB-LIMITS.md) for every bound and what happens when it is reached. MaxQueryBytes is published in API 1 metadata but is not an enforced cumulative server-investigation budget. A batch target is a memory-reuse point, not a search cutoff.

Windows acquisition bounds and continuation belong to the installed FerryWindowsEvents contract. Log preserves provider completeness and continuation and adds no date-range or event-count limit of its own. Native Int32 key inputs remain type-limited. On 2024.2, report-rendering statistics are explicitly unavailable; newer lanes retain SysActivityReportRender.

<a id="maintenance"></a>

## Maintaining the library — Change the maintained sources, then generate

The package and API reference are outputs, not independent implementations.

| Location | Purpose |
| --- | --- |
| LogLib/src/*.csfrag | Maintained parser, query, server, Ferry, cache, native-validation, posting, parameter, and Windows behavior. |
| LogLib/src/ParserAcquisition.cs | Maintained public parser acquisition helper. |
| LogLib/scripts/define_contract.py | Maintained Functions, schemas, filters, search fields, polling exclusions, and limits. |
| LogLib/scripts/native.py | Native compositions and fixed service/table routes. |
| LogLib/scripts/build.py | Generates native bodies, the package, signatures, Notes, and the input hashes behind the build ID. |
| LogLib/contracts/emit_reference.py | Generates the exact API reference and reusable client validation. |
| LogLib/contracts/native-lanes.json and target.example.json | Native lane identities and the placeholder receiving target. A named-lane build takes company, owner and environment from its arguments. None of this grants deployment permission. |
| LogLib/release | Built packages with their manifest.json and SHA256SUMS. |

Do not hand-edit generated C#, contract.json, EFXJ, or the generated API reference. The native table projections in define_contract.py list each column's name and .NET type; a different Kinetic version needs fresh inspection of its table metadata rather than invented columns. No build should silently pull implementation from a neighboring checkout.

The [AI guide](../LOGLIB-AI-GUIDE.md#build) lists the exact commands. Use Python 3.10 or later. Build with an explicit lane and receiving target, one lane at a time. After a contract change, run define_contract.py and emit_reference.py. Deployment uses generated custom-code Functions, not a custom DLL, and the Kinetic compiler is the final check of every generated Function. Changes to a released contract require explicit compatibility decisions and matching consumers, not fallback casts hidden in a client.

<a id="installation"></a>

## Deploy and verify — Installation is a separate, authorized action

A local build does not prove that the application server compiled or ran the package.

Use the [installation and recovery guide](../LOGLIB-INSTALL.md) for an authorized target. Inspect identity collisions and ownership, export a current before-image for an owned update, import the reviewed package through the supported route, and independently export it again. Compare every Function body, signature, Notes marker, reference, and company mapping, then verify diagnostics and published/enabled state.

GetContract is a runtime compatibility check. A search on real server logs, actual browser behavior and ordinary-user permissions are further, separate checks. Do not collapse these into one claim. Shared LogLib, Ferry, Inlay, providers, and retained user data are not incidental cleanup targets.

If an import, activation, or snapshot operation times out, inspect the same operation and current state before retrying. A timeout is not proof that no write occurred. No documentation or skill grants deployment, security changes, or access to another environment.

Pick the package for your environment's native lane (2026.100, 2025.2 or 2024.2). See [native lanes](../LOGLIB-NATIVE-LANES.md) for the lane table, the Ferry behaviors LogLib relies on and the build commands. A check by an administrator does not prove what an ordinary user or another company can read; check those separately.

<a id="saved-api"></a>

## Snapshot lifecycle — Downloads, cleanup and diagnostics

Keep current-source actions distinct from saved evidence.

DownloadOpenedLog returns verified retained-source chunks up to 4 MiB without exposing UserData locations. ResolveLogDownload retains its existing current-source descriptor contract. ManageLogCache previews the selected snapshot’s artifact count, space and last-use state; iDelete explicitly retires and deletes only a cache this server owns. The app keeps displayed evidence separate from this deletion. PurgeLogCache (Security Manager) lists the caller's saved snapshots and, with iDelete=true, removes expired ones that lazy cleanup cannot: snapshots from another server or left by an interrupted deletion. It never removes a snapshot still within its lifetime.

SnapshotDiagnostics separates original-source calls, artifact reads/writes and bytes, full-file parses, selected-record parses, acquisition, parse/pack, disk I/O and query timing. RequestStats reports actual storage dispatch count and worker identity; its working-set value is the shared process, not memory attributable to one investigation.

<a id="continuations"></a>

## Server record boundaries — One record per stack trace

Stack lines stay with the timed record that precedes them.

Server scans join untimed XML entries and text to the preceding top-level record with a `Utc` attribute. A new `Utc` attribute starts another record, even if its value is invalid; an invalid recorded time remains unknown. Entries before the first operation boundary remain separate records; their own Utc or utc attributes supply any recorded time. The selected record's XML includes every continuation. Matched and Hotspots count the combined record once, not each stack line. A combined record above `MaxRecordChars` is skipped as one record, with Partial coverage; the next timestamp starts a new record.

The hash scheme remains `loglib.record.v1`: SHA-256 of canonical record XML. Unchanged standalone records keep their hashes. Combining entries changes that record's XML and hash, and later ordinals count combined records. Start a new search after upgrading; do not reuse old ordinal/hash pairs. The saved expansion format changes to `search-first-v5`, so old expansions are not reused. Retained original bytes can be parsed again. File hashes and original downloads do not change.

The public full-model `GetParser.ParseFile` contract still returns physical top-level XML elements. Server search, full server scans, nearby records and detail share the combined-record interpretation. Detail parses the combined XML as one element.

<a id="trademarks"></a>

## Legal — Trademark notice

Epicor is a trademark or registered trademark of Epicor Software Corporation registered in the United States and other countries. Kinetic is a brand of Epicor Software Corporation. Simia is independent and not affiliated with Epicor.

Log and LogLib are independent products from Simia LLC.

<a id="timestamp-attributes"></a>

## Parser compatibility — Timestamp attributes

Read recorded time without changing record identity.

Timestamp projection accepts both `Utc` and lowercase `utc`, with `Utc` taking precedence when both exist. A present invalid or empty value is Unknown, not Missing. Record boundaries remain `server-records-v2`: an uppercase `Utc` starts an operation and continuation fragments keep their existing owner. Recognizing a lowercase timestamp on an existing record changes its time fields, not its canonical XML, ordinal or hash. The searchable cache format is `search-first-v5`; earlier expansions are rebuilt from retained source bytes so missing-time results do not survive the upgrade.
