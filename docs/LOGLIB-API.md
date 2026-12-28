# LogLib API and schema reference

LogLib 1.0.0. API version 1, parser contract 1, record scheme `loglib.record.v1`. This reference is generated from the maintained contract by `LogLib/contracts/emit_reference.py`; do not edit it by hand.

All 25 data Functions return `oData:DataSet`, `oSuccess:Boolean`, `oPartial:Boolean`, `oMessage:String`, `oErrorCode:String`, and `oErrorData:DataSet`. Empty complete evidence is success; incomplete usable evidence is success plus partial/Coverage; fatal authorization/integrity failures discard evidence. GetParser is in-process only.

The native schema is fixed. JSON DataSets can erase the type of all-null nullable columns and represent integer columns as Decimal or Int64. The boundary accepts only exact, integral values within the declared range. Fractional/overflowing integer inputs are refused. Decimal criteria accept native Decimal or exact invariant decimal text, with round-trip checks to refuse rounding. Query objects are borrowed and are not mutated.

Remote callers receive data, never delegate carriers. XML comparisons are positional with expanded names; ignoreVolatile excludes only Utc, correlationId, pid, tid, machine. Metadata and parsed detail are not original bytes; original transfer uses Ferry and pinned full hash.

## Server record identity

Server records have a model generation, reported as `RecordModelGeneration` by GetContract and as `RecordIdentity.Generation` in responses. It names how server-log entries are grouped into records, and so what an ordinal and a record hash refer to. It is not the file hash, the hash algorithm or an internal cache format.

The current generation is `server-records-v2`. Searches, nearby reads and detail return one RecordIdentity row with Generation and an empty RecordHash. Keep that generation with every returned record and page, including Back history and exported references. A new search may omit RecordIdentity only when it starts at Skip 0 with unpinned sources.

For InvestigateServerLogs, GetSurroundingRecords and GetServerLogRecord, iSelection accepts the usual Sources table plus one RecordIdentity row. Echo the kept Generation. Nearby must also supply the selected center RecordHash in that row; detail supplies iRecordHash. Paging includes previous-page navigation to Skip 0. Every pinned search and every record follow-up rejects a missing or different generation with `RECORD_MODEL_CHANGED`: search again. A supplied different generation is rejected even on an unpinned first page. The check happens before source or cache access. The server never relocates an ordinal by hash.

Nearby verifies both the pinned file hash and center record hash before returning neighbors. A wrong record hash returns SOURCE_CHANGED; an oversized skipped center returns LIMIT_REACHED because its identity cannot be verified. The locator requires the generation, file hash and record hash from a search or ticket. An ordinal alone is not a safe locator.

A consumer should reuse snapshot metadata only when source, file hash, ordinal, record hash and generation all match the returned detail; otherwise use the new result or leave unavailable metadata out. Nearby rows belong with a record only when their verified center and all row generations match that record.

Repeated errors counts each matching record once, grouped by its first recorded exception. Nested exceptions and continuation Exception elements remain in detail and searchable text, but do not add occurrences. Public ParseFile returns physical top-level elements. Empty Utc attributes start records and have Unknown time, not Missing time. Timestamp projection accepts Utc and utc (Utc wins if both exist). Records are grouped by the Utc attribute only: a lowercase utc attribute supplies the time but does not start a record.

## Functions

| Function | Ordered inputs | Notes |
|---|---|---|
| GetContract | none | `loglib.getcontract.v1` |
| CheckSourceAccess | `iSource:System.String`, `iLocation:System.Data.DataSet` | `loglib.checksourceaccess.v1` |
| ListLogFiles | `iLocation:System.Data.DataSet`, `iPageSize:System.Int32`, `iCursor:System.String` | `loglib.listlogfiles.v1` |
| InvestigateServerLogs | `iSelection:System.Data.DataSet`, `iQuery:System.Data.DataSet`, `iRefresh:System.Boolean` | `loglib.investigateserverlogs.v1` |
| GetServerLogRecord | `iSelection:System.Data.DataSet`, `iOrdinal:System.Int32`, `iRecordHash:System.String` | `loglib.getserverlogrecord.v1` |
| GetSurroundingRecords | `iSelection:System.Data.DataSet`, `iOrdinal:System.Int32`, `iRadius:System.Int32` | `loglib.getsurroundingrecords.v1` |
| CheckServerLog | `iSelection:System.Data.DataSet`, `iBaseline:System.Data.DataSet` | `loglib.checkserverlog.v1` |
| ResolveLogDownload | `iSelection:System.Data.DataSet` | `loglib.resolvelogdownload.v1` |
| ManageLogCache | `iSelection:System.Data.DataSet`, `iDelete:System.Boolean` | `loglib.managelogcache.v1` |
| DownloadOpenedLog | `iSelection:System.Data.DataSet`, `iOffset:System.Int64`, `iLength:System.Int32` | `loglib.downloadopenedlog.v1` |
| PurgeLogCache | `iDelete:System.Boolean` | `loglib.purgelogcache.v1` |
| CompareRecords | `iAXml:System.String`, `iBXml:System.String`, `iIgnoreVolatile:System.Boolean` | `loglib.comparerecords.v1` |
| QueryRecords | `iSource:System.String`, `iQuery:System.Data.DataSet`, `iPage:System.Int32`, `iMaxRows:System.Int32` | `loglib.queryrecords.v1` |
| GetRecordDetails | `iSource:System.String`, `iKeys:System.Data.DataSet` | `loglib.getrecorddetails.v1` |
| GetTaskParameters | `iTaskNum:System.Int32` | `loglib.gettaskparameters.v1` |
| ListPostingLogs | `iPage:System.Int32` | `loglib.listpostinglogs.v1` |
| GetPostingNode | `iPosting:System.Guid`, `iNodeId:System.String` | `loglib.getpostingnode.v1` |
| SearchPostingLog | `iPosting:System.Guid`, `iNodeId:System.String`, `iText:System.String` | `loglib.searchpostinglog.v1` |
| ListChangeLogTables | none | `loglib.listchangelogtables.v1` |
| QueryChangeHistory | `iQuery:System.Data.DataSet`, `iPage:System.Int32`, `iMaxRows:System.Int32` | `loglib.querychangehistory.v1` |
| GetRecordHistory | `iSystem:System.String`, `iTable:System.String`, `iRecord:System.Guid` | `loglib.getrecordhistory.v1` |
| QueryActivity | `iType:System.Int32`, `iText:System.String`, `iOrder:System.String`, `iPage:System.Int32`, `iMaxRows:System.Int32` | `loglib.queryactivity.v1` |
| GetActivityDetails | `iType:System.Int32`, `iSequence:System.Int32`, `iPage:System.Int32`, `iMaxRows:System.Int32` | `loglib.getactivitydetails.v1` |
| ListEventChannels | none | `loglib.listeventchannels.v1` |
| QueryWindowsEvents | `iQuery:System.Data.DataSet` | `loglib.querywindowsevents.v1` |
| GetParser | none | `loglib.getparser.v1` |

## Table aliases

Schema IDs distinguish same-named request tables across workflows. GetContract returns its source catalog in Sources; selection Sources uses its own canonical location/hash schema.

| Function | Table | Schema ID |
|---|---|---|
| GetContract | Sources | SourceCatalog |
| InvestigateServerLogs | Query | ServerQuery |
| QueryRecords | Query | NativeQuery |
| QueryChangeHistory | Query | ChangeQuery |
| QueryWindowsEvents | Query | WindowsQuery |
| GetParser.ParseFile | Limits | ParseLimits |

Keys uses EmailKeys/AuditKeys/TaskDetailKeys/AlertKeys/CallDetailKeys according to the singular detail source. RecordKeys uses TaskKeys for task-messages, CallKeys for calls, ChangeKeys for change. Non-file CheckSourceAccess uses an empty location DataSet.

## Source filters

| Source | Field | Type | Operators |
|---|---|---|---|
| audit | UserID | System.String | eq |
| audit | ActivityType | System.String | eq |
| audit | TableName | System.String | eq |
| audit | Key1 | System.String | eq |
| audit | LastActivityOn | System.DateTime | from/to native calendar time |
| tasks | SysTaskNum | System.Int32 | eq |
| tasks | TaskStatus | System.String | eq |
| tasks | SubmitUser | System.String | eq |
| tasks | StartedOn | System.DateTime | from/to native calendar time |
| tasks | EdgeCorrelationID | System.String | eq |
| task-messages | IsError | System.Boolean | eq |
| task-messages | MsgType | System.String | eq |
| task-messages | EnteredOn | System.DateTime | from/to native calendar time |
| email | Success | System.Boolean | eq |
| email | Origin | System.String | eq |
| email | CorrelationInfo | System.String | eq |
| email | UserID | System.String | eq |
| email | SentOn | System.DateTime | from/to native calendar time |
| calls | OrigDcdUserID | System.String | eq |
| calls | RelatedToFile | System.String | eq |
| calls | Key1 | System.String | eq |
| calls | OrigDate | System.DateTime | from/to native calendar time |
| tracking | ActivityType | System.Int32 | eq |
| tracking | Enabled | System.Boolean | eq |
| tracking | LogDetail | System.Boolean | eq |
| alerts | Alertnum | System.Int32 | eq |
| alerts | Active | System.Boolean | eq |
| alert-errors | Alertnum | System.Int32 | eq |
| alert-errors | ErrLogNum | System.Int32 | eq |
| change | UserID | System.String | eq |
| change | DateStampedOn | System.DateTime | from/to native calendar time |

Literal server text searches cover recorded values, not XML markup. User/action/correlation and reference values are exact ordinal matches. Source filters are ANDed. Native text searches use only the published allowlist and escape backend wildcards. No arbitrary SQL/where/service input is accepted.

## Limits

| Name | Value |
|---|---|
| MaxFileBytes | 268435456 |
| MaxQueryBytes | 100663296 |
| WorkMilliseconds | 20000 |
| MaxRows | 500 |
| MaxSkip | 2147483647 |
| MaxResponseBytes | 8388608 |
| NativeRows | 100 |
| MaxRadius | 50 |
| MaxDepth | 128 |
| MaxRecords | 100000 |
| MaxNodes | 1000000 |
| MaxAttributes | 256 |
| MaxRecordChars | 1048576 |
| MaxDocumentChars | 33554432 |
| MaxParsedBytes | 134217728 |
| CompareElements | 5000 |
| CompareDifferences | 2000 |
| CacheEntryBytes | 67108864 |
| CachePrincipalBytes | 134217728 |
| CacheWorkerBytes | 536870912 |
| CachePrincipalEntries | 16 |
| CacheWorkerEntries | 128 |
| CleanupCandidates | 32 |
| CacheSeconds | 600 |
| MaxRequestBytes | 262144 |
| MaxSearchPatternChars | 4000 |
| WaitMilliseconds | 60000 |
| InvestigationMilliseconds | 300000 |

Every limit is listed in [LOGLIB-LIMITS.md](LOGLIB-LIMITS.md).

## Typed schemas

Nullable values remain DBNull/JSON null. Exact Int64/Decimal text companions accompany native numeric fields. Native dates keep source/unknown timezone semantics; columns named TimeUtc/AcquiredUtc/LastAccessUtc/ExpiresUtc carry UTC.

### RecordIdentity

| Column | Native type | Nullable |
|---|---|---|
| Generation | System.String | no |
| RecordHash | System.String | no |

### RequestStats

| Column | Native type | Nullable |
|---|---|---|
| StorageCalls | System.Int32 | no |
| Worker | System.String | no |
| WorkingSetBytes | System.Int64 | no |

### SnapshotDiagnostics

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Reuse | System.String | no |
| SourceCalls | System.Int32 | no |
| CacheReads | System.Int32 | no |
| CacheWrites | System.Int32 | no |
| CacheReadBytes | System.Int64 | no |
| CacheWriteBytes | System.Int64 | no |
| FullFileParses | System.Int32 | no |
| DetailParses | System.Int32 | no |
| DetailCacheHits | System.Int32 | no |
| SourceBytes | System.Int64 | no |
| RetainedBytes | System.Int64 | no |
| AcquisitionMs | System.Decimal | no |
| ParseAndPackMs | System.Decimal | no |
| PackingMs | System.Decimal | no |
| DiskReadMs | System.Decimal | no |
| DiskWriteMs | System.Decimal | no |
| QueryMs | System.Decimal | no |
| Retention | System.String | no |

### CacheManagement

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| ContentSha256 | System.String | no |
| ArtifactCount | System.Int32 | no |
| ByteLength | System.Int64 | no |
| LastUseUtc | System.DateTime | yes |
| Expired | System.Boolean | no |
| Deleted | System.Boolean | no |
| Status | System.String | no |

### SnapshotChunk

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| ContentSha256 | System.String | no |
| FileName | System.String | no |
| Offset | System.Int64 | no |
| ByteLength | System.Int64 | no |
| Base64 | System.String | no |
| Complete | System.Boolean | no |

### TaskKeys

| Column | Native type | Nullable |
|---|---|---|
| TaskNum | System.Int32 | no |

### CallKeys

| Column | Native type | Nullable |
|---|---|---|
| RelatedToFile | System.String | no |
| Key1 | System.String | no |
| Key2 | System.String | no |
| Key3 | System.String | no |

### ChangeKeys

| Column | Native type | Nullable |
|---|---|---|
| Key1 | System.String | no |
| Key2 | System.String | no |
| Key3 | System.String | no |

### EmailKeys

| Column | Native type | Nullable |
|---|---|---|
| LogNum | System.Int32 | no |

### AuditKeys

| Column | Native type | Nullable |
|---|---|---|
| Sequence | System.Int32 | no |

### TaskDetailKeys

| Column | Native type | Nullable |
|---|---|---|
| TaskNum | System.Int32 | no |

### AlertKeys

| Column | Native type | Nullable |
|---|---|---|
| AlertNum | System.Int32 | no |

### CallDetailKeys

| Column | Native type | Nullable |
|---|---|---|
| RelatedTo | System.String | no |
| Key1 | System.String | no |
| Key2 | System.String | no |
| Key3 | System.String | no |
| CallNum | System.Int32 | no |

### Location

| Column | Native type | Nullable |
|---|---|---|
| Plugin | System.String | no |
| Folder | System.String | no |
| Path | System.String | no |

### Sources

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Plugin | System.String | no |
| Folder | System.String | no |
| Path | System.String | no |
| ExpectedContentSha256 | System.String | no |

### ServerQuery

| Column | Native type | Nullable |
|---|---|---|
| Text | System.String | no |
| User | System.String | no |
| Action | System.String | no |
| Correlation | System.String | no |
| FromUtc | System.String | no |
| ToUtc | System.String | no |
| MinDurationMs | System.Decimal | yes |
| ExceptionsOnly | System.Boolean | no |
| HidePolling | System.Boolean | no |
| Category | System.String | no |
| ExceptionType | System.String | no |
| Skip | System.Int32 | no |
| MaxRows | System.Int32 | no |
| ReferenceField | System.String | no |
| ReferenceValue | System.String | no |

### Baseline

| Column | Native type | Nullable |
|---|---|---|
| Bytes | System.Int64 | no |
| Records | System.Int32 | no |
| ContentSha256 | System.String | no |
| ModifiedText | System.String | no |

### ParseOptions

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| FileName | System.String | no |
| SourceContentSha256 | System.String | yes |

### ParseLimits

| Column | Native type | Nullable |
|---|---|---|
| MaxDepth | System.Int32 | no |
| MaxRecords | System.Int32 | no |
| MaxNodes | System.Int32 | no |
| MaxAttributes | System.Int32 | no |
| MaxRecordChars | System.Int32 | no |
| MaxDocumentChars | System.Int64 | no |

### NativeQuery

| Column | Native type | Nullable |
|---|---|---|
| Text | System.String | no |

### Filters

| Column | Native type | Nullable |
|---|---|---|
| Field | System.String | no |
| Operator | System.String | no |
| ValueType | System.String | no |
| ValueText | System.String | no |

### ChangeQuery

| Column | Native type | Nullable |
|---|---|---|
| Text | System.String | no |
| Table | System.String | no |

### WindowsQuery

| Column | Native type | Nullable |
|---|---|---|
| Channel | System.String | no |
| Provider | System.String | no |
| Text | System.String | no |
| Level | System.Int32 | yes |
| EventId | System.Int32 | yes |
| FromUtc | System.String | no |
| ToUtc | System.String | no |
| MaxRows | System.Int32 | no |

### Schema

| Column | Native type | Nullable |
|---|---|---|
| FileVersion | System.Int32 | no |
| RecordHashScheme | System.String | no |
| Complete | System.Boolean | no |

### File

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| FileName | System.String | no |
| ContentSha256 | System.String | yes |
| AccountedBytes | System.Int64 | no |

### Records

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| FileName | System.String | no |
| ContentSha256 | System.String | yes |
| RecordHash | System.String | no |
| Kind | System.String | no |
| TimeText | System.String | no |
| TimeStatus | System.String | no |
| Ordinal | System.Int32 | no |
| TimeUtc | System.DateTime | yes |
| User | System.String | yes |
| Action | System.String | yes |
| Correlation | System.String | yes |
| ExceptionType | System.String | yes |
| Message | System.String | yes |
| DurationMs | System.Decimal | yes |
| MessageTruncated | System.Boolean | no |

### Nodes

| Column | Native type | Nullable |
|---|---|---|
| Ordinal | System.Int32 | no |
| NodeId | System.Int32 | no |
| ParentNodeId | System.Int32 | yes |
| Order | System.Int32 | no |
| Kind | System.String | no |
| Name | System.String | no |
| LocalName | System.String | no |
| Namespace | System.String | no |
| Prefix | System.String | no |
| Text | System.String | no |
| IsEmpty | System.Boolean | no |

### Attributes

| Column | Native type | Nullable |
|---|---|---|
| Ordinal | System.Int32 | no |
| NodeId | System.Int32 | no |
| Order | System.Int32 | no |
| Name | System.String | no |
| LocalName | System.String | no |
| Namespace | System.String | no |
| Prefix | System.String | no |
| Value | System.String | no |

### Exceptions

| Column | Native type | Nullable |
|---|---|---|
| Ordinal | System.Int32 | no |
| ExceptionId | System.Int32 | no |
| ParentExceptionId | System.Int32 | yes |
| NodeId | System.Int32 | no |
| Type | System.String | yes |
| Message | System.String | yes |

### ExceptionFrames

| Column | Native type | Nullable |
|---|---|---|
| Ordinal | System.Int32 | no |
| ExceptionId | System.Int32 | no |
| Order | System.Int32 | no |
| Text | System.String | no |
| Method | System.String | yes |
| File | System.String | yes |
| Line | System.Int32 | yes |

### Metrics

| Column | Native type | Nullable |
|---|---|---|
| Ordinal | System.Int32 | no |
| NodeId | System.Int32 | no |
| Name | System.String | no |
| ValueText | System.String | no |
| NormalizedValue | System.Decimal | yes |
| Unit | System.String | yes |

### ReferenceValues

| Column | Native type | Nullable |
|---|---|---|
| Ordinal | System.Int32 | no |
| NodeId | System.Int32 | no |
| Field | System.String | no |
| Value | System.String | no |

### ParseCoverage

| Column | Native type | Nullable |
|---|---|---|
| Complete | System.Boolean | no |
| Records | System.Int32 | no |
| Nodes | System.Int32 | no |
| Status | System.String | no |
| Reason | System.String | no |

### Coverage

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Stage | System.String | no |
| Status | System.String | no |
| ContentSha256 | System.String | yes |
| Bytes | System.Int64 | no |
| RecordsScanned | System.Int32 | no |
| Matches | System.Int32 | no |
| Complete | System.Boolean | no |
| LimitReason | System.String | yes |
| FailureCode | System.String | yes |
| Message | System.String | no |

### Cache

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Hit | System.Boolean | no |
| Admitted | System.Boolean | no |
| AcquiredUtc | System.DateTime | no |
| LastAccessUtc | System.DateTime | yes |
| ExpiresUtc | System.DateTime | yes |
| Freshness | System.String | no |
| AccountedBytes | System.Int64 | no |
| Reason | System.String | no |

### Page

| Column | Native type | Nullable |
|---|---|---|
| PageNumber | System.Int32 | yes |
| PageSize | System.Int32 | no |
| HasMore | System.Boolean | no |
| Cursor | System.String | yes |
| Ordering | System.String | no |
| SnapshotConsistent | System.Boolean | no |
| ScanComplete | System.Boolean | no |

### Scope

| Column | Native type | Nullable |
|---|---|---|
| SourceKind | System.String | no |
| Company | System.String | no |
| UserScope | System.String | no |
| Freshness | System.String | no |
| ContentIdentityScheme | System.String | no |
| Notes | System.String | no |
| AcquiredUtc | System.DateTime | yes |

### Files

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Plugin | System.String | no |
| Folder | System.String | no |
| Path | System.String | no |
| FileName | System.String | no |
| ByteLength | System.Int64 | yes |
| ModifiedAt | System.DateTime | yes |
| ModifiedText | System.String | no |
| Revision | System.String | yes |
| MetadataAuthority | System.String | no |

### Detail

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| ContentSha256 | System.String | no |
| RecordHash | System.String | no |
| Ordinal | System.Int32 | no |
| Xml | System.String | no |
| XmlRepresentation | System.String | no |
| Truncated | System.Boolean | no |
| Description | System.String | no |

### DiagnosticNodes

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Ordinal | System.Int32 | no |
| NodeId | System.Int32 | no |
| ParentNodeId | System.Int32 | yes |
| Order | System.Int32 | no |
| Kind | System.String | no |
| Name | System.String | no |
| LocalName | System.String | no |
| Namespace | System.String | no |
| Prefix | System.String | no |
| Text | System.String | no |
| IsEmpty | System.Boolean | no |

### NodeAttributes

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Ordinal | System.Int32 | no |
| NodeId | System.Int32 | no |
| Order | System.Int32 | no |
| Name | System.String | no |
| LocalName | System.String | no |
| Namespace | System.String | no |
| Prefix | System.String | no |
| Value | System.String | no |

### Summary

| Column | Native type | Nullable |
|---|---|---|
| Matched | System.Int32 | no |
| Timed | System.Int32 | no |
| TotalMs | System.Decimal | yes |
| MaxMs | System.Decimal | yes |
| Scope | System.String | no |

### Groups

Dimension is `User` or `Action`. To find records by correlation ID, use the Query `Correlation` field.

| Column | Native type | Nullable |
|---|---|---|
| Dimension | System.String | no |
| Value | System.String | no |
| Count | System.Int32 | no |
| Timed | System.Int32 | no |
| TotalMs | System.Decimal | yes |
| MaxMs | System.Decimal | yes |

### ErrorTypes

| Column | Native type | Nullable |
|---|---|---|
| Type | System.String | no |
| Message | System.String | no |
| Occurrences | System.Int32 | no |
| Files | System.Int32 | no |
| FirstUtc | System.DateTime | yes |
| LastUtc | System.DateTime | yes |

### Hotspots

| Column | Native type | Nullable |
|---|---|---|
| Action | System.String | no |
| Occurrences | System.Int32 | no |
| Timed | System.Int32 | no |
| TotalMs | System.Decimal | yes |
| MaxMs | System.Decimal | yes |

### FileFacts

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Scanned | System.Int32 | no |
| Exceptions | System.Int32 | no |
| Timed | System.Int32 | no |
| FirstUtc | System.DateTime | yes |
| LastUtc | System.DateTime | yes |

### RecordFacts

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Ordinal | System.Int32 | no |
| BAQCount | System.Int32 | no |
| BPMCount | System.Int32 | no |
| ExceptionCount | System.Int32 | no |

### FileCoverageFacts

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Records | System.Int32 | no |
| Timed | System.Int32 | no |
| Untimed | System.Int32 | no |
| WithDuration | System.Int32 | no |
| WithBAQ | System.Int32 | no |
| WithBPM | System.Int32 | no |
| WithException | System.Int32 | no |

### ExceptionTexts

| Column | Native type | Nullable |
|---|---|---|
| Ordinal | System.Int32 | no |
| ExceptionId | System.Int32 | no |
| Xml | System.String | no |

### ActivityStats

| Column | Native type | Nullable |
|---|---|---|
| Action | System.String | no |
| Count | System.Int32 | no |
| Timed | System.Int32 | no |
| TotalMs | System.Decimal | yes |
| MaxMs | System.Decimal | yes |

### LogComparison

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Matched | System.Int32 | no |
| Timed | System.Int32 | no |
| TotalMs | System.Decimal | yes |
| MaxMs | System.Decimal | yes |
| Scope | System.String | no |

### Differences

| Column | Native type | Nullable |
|---|---|---|
| Path | System.String | no |
| A | System.String | yes |
| B | System.String | yes |
| Change | System.String | no |

### Comparison

| Column | Native type | Nullable |
|---|---|---|
| Complete | System.Boolean | no |
| Truncated | System.Boolean | no |
| Differences | System.Int32 | no |
| Policy | System.String | no |
| IgnoredAttributes | System.String | no |

### Watch

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Change | System.String | no |
| Verification | System.String | no |
| OldHash | System.String | no |
| NewHash | System.String | yes |
| Bytes | System.Int64 | yes |
| Records | System.Int32 | yes |
| AddedRecords | System.Int32 | yes |
| BaselineAvailable | System.Boolean | no |
| ModifiedText | System.String | no |

### DownloadSource

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | no |
| Plugin | System.String | no |
| Folder | System.String | no |
| Path | System.String | no |
| ContentSha256 | System.String | no |
| ByteLength | System.Int64 | no |
| FileName | System.String | no |

### AccessChecks

| Column | Native type | Nullable |
|---|---|---|
| Source | System.String | no |
| Stage | System.String | no |
| Status | System.String | no |
| AccessCheckKind | System.String | no |
| CheckedUtc | System.DateTime | no |
| Message | System.String | no |

### ErrorData

| Column | Native type | Nullable |
|---|---|---|
| SourceId | System.String | yes |
| Stage | System.String | no |
| Code | System.String | no |
| ProviderCode | System.String | yes |
| Message | System.String | no |
| Retryable | System.Boolean | no |
| Uncertain | System.Boolean | no |
| CleanupCode | System.String | yes |
| SnapshotId | System.String | yes |

### TaskParameters

| Column | Native type | Nullable |
|---|---|---|
| Parameter | System.String | no |
| Label | System.String | no |
| DeclaredType | System.String | no |
| Resolution | System.String | no |
| StorageSlot | System.String | yes |
| ValueText | System.String | yes |
| IsNull | System.Boolean | no |
| BooleanValue | System.Boolean | yes |
| DecimalValue | System.Decimal | yes |
| DateValue | System.DateTime | yes |
| Int64Text | System.String | yes |

### ParameterSlots

| Column | Native type | Nullable |
|---|---|---|
| Parameter | System.String | no |
| Slot | System.String | no |
| NativeType | System.String | no |
| ValueText | System.String | yes |
| IsNull | System.Boolean | no |

### PostingNodes

| Column | Native type | Nullable |
|---|---|---|
| NodeId | System.String | no |
| ParentNodeId | System.String | yes |
| HasChildren | System.Boolean | yes |
| NodeStatus | System.String | yes |
| Data | System.String | yes |
| Order | System.Int32 | no |

### PostingLogs

| Column | Native type | Nullable |
|---|---|---|
| GPostingUID | System.Guid | no |
| PostDate | System.DateTime | yes |
| PostMode | System.String | yes |
| Description | System.String | yes |

### Continuation

| Column | Native type | Nullable |
|---|---|---|
| FoundNodeId | System.String | no |
| NextNodeId | System.String | no |

### ChangeTables

| Column | Native type | Nullable |
|---|---|---|
| TableName | System.String | no |

### ChgLog

| Column | Native type | Nullable |
|---|---|---|
| Company | System.String | yes |
| Identifier | System.String | yes |
| SchemaName | System.String | yes |
| TableName | System.String | yes |
| Key1 | System.String | yes |
| Key2 | System.String | yes |
| Key3 | System.String | yes |
| DateStampedOn | System.DateTime | yes |
| LogText | System.String | yes |
| LogNum | System.Int32 | yes |
| UserID | System.String | yes |
| ChgLogMethod | System.String | yes |
| ChgLogSeq | System.Int32 | yes |
| SysRowID | System.Guid | yes |
| SysRevID | System.Int64 | yes |
| SysRevIDText | System.String | yes |

### Activity

| Column | Native type | Nullable |
|---|---|---|
| ActivitySeq | System.Int64 | yes |
| ActivitySeqText | System.String | yes |
| Company | System.String | yes |
| ActivityType | System.Int32 | yes |
| ActivityID | System.String | yes |
| Key1 | System.String | yes |
| Key2 | System.String | yes |
| Key3 | System.String | yes |
| Key4 | System.String | yes |
| Key5 | System.String | yes |
| Key6 | System.String | yes |
| Key7 | System.String | yes |
| Key8 | System.String | yes |
| Key9 | System.String | yes |
| Key10 | System.String | yes |
| ActivityCount | System.Int64 | yes |
| ActivityCountText | System.String | yes |
| CreatedOn | System.DateTime | yes |
| LastUpdated | System.DateTime | yes |
| Description | System.String | yes |
| SysRowID | System.Guid | yes |
| AvgRunTime | System.Int32 | yes |
| MinRunTime | System.Int32 | yes |
| MaxRunTime | System.Int32 | yes |
| AvgRows | System.Int32 | yes |
| MinRows | System.Int32 | yes |
| MaxRows | System.Int32 | yes |

### RecordedDetails

| Column | Native type | Nullable |
|---|---|---|
| ActivitySeq | System.Int64 | yes |
| ActivitySeqText | System.String | yes |
| CreatedOn | System.DateTime | yes |
| Company | System.String | yes |
| ActivityType | System.Int32 | yes |
| ActivityID | System.String | yes |
| UserID | System.String | yes |
| SysRowID | System.Guid | yes |

### ReportRendering

| Column | Native type | Nullable |
|---|---|---|
| ActivitySeq | System.Int64 | yes |
| ActivitySeqText | System.String | yes |
| AvgRenderingTime | System.Int32 | yes |
| MinRenderingTime | System.Int32 | yes |
| MaxRenderingTime | System.Int32 | yes |
| AvgReportSize | System.Int32 | yes |
| MinReportSize | System.Int32 | yes |
| MaxReportSize | System.Int32 | yes |
| SysRowID | System.Guid | yes |

### Events

| Column | Native type | Nullable |
|---|---|---|
| Channel | System.String | no |
| EventRecordId | System.Int64 | yes |
| EventRecordIdText | System.String | yes |
| TimeText | System.String | yes |
| TimeUtc | System.DateTime | yes |
| Provider | System.String | yes |
| EventId | System.Int32 | yes |
| Xml | System.String | no |
| Message | System.String | yes |
| MessageStatus | System.String | no |

### Channels

| Column | Native type | Nullable |
|---|---|---|
| Name | System.String | no |

### Platform

| Column | Native type | Nullable |
|---|---|---|
| Supported | System.Boolean | no |
| Platform | System.String | no |

### Contract

| Column | Native type | Nullable |
|---|---|---|
| ApiVersion | System.Int32 | no |
| ParserContract | System.Int32 | no |
| RecordIdentityScheme | System.String | no |
| Library | System.String | no |
| BuildId | System.String | no |
| RecordModelGeneration | System.String | no |

### Context

| Column | Native type | Nullable |
|---|---|---|
| EnvironmentId | System.String | no |
| Company | System.String | no |
| UserId | System.String | no |
| Library | System.String | no |
| BuildId | System.String | no |

### Functions

| Column | Native type | Nullable |
|---|---|---|
| FunctionId | System.String | no |
| Notes | System.String | no |
| InProcessOnly | System.Boolean | no |

### Parameters

| Column | Native type | Nullable |
|---|---|---|
| FunctionId | System.String | no |
| Name | System.String | no |
| Direction | System.String | no |
| Order | System.Int32 | no |
| Type | System.String | no |

### Tables

| Column | Native type | Nullable |
|---|---|---|
| Table | System.String | no |
| SchemaId | System.String | no |
| FunctionId | System.String | no |

### Columns

| Column | Native type | Nullable |
|---|---|---|
| Table | System.String | no |
| Column | System.String | no |
| Type | System.String | no |
| Nullable | System.Boolean | no |
| Order | System.Int32 | no |
| SchemaId | System.String | no |
| FunctionId | System.String | no |
| WireEncoding | System.String | no |

### SourceCatalog

| Column | Native type | Nullable |
|---|---|---|
| Source | System.String | no |
| DetailSource | System.String | no |
| Unit | System.String | no |
| DateSemantics | System.String | no |

### SourceFilters

| Column | Native type | Nullable |
|---|---|---|
| Source | System.String | no |
| Field | System.String | no |
| Type | System.String | no |
| Operators | System.String | no |
| DateSemantics | System.String | no |

### Limits

| Column | Native type | Nullable |
|---|---|---|
| Name | System.String | no |
| Value | System.Int64 | no |
| Unit | System.String | no |

### Audit

| Column | Native type | Nullable |
|---|---|---|
| ActivitySeq | System.Int32 | yes |
| Company | System.String | yes |
| TableName | System.String | yes |
| Key1 | System.String | yes |
| Key2 | System.String | yes |
| Key3 | System.String | yes |
| Key4 | System.String | yes |
| Key5 | System.String | yes |
| Key6 | System.String | yes |
| Key7 | System.String | yes |
| Key8 | System.String | yes |
| Key9 | System.String | yes |
| Key10 | System.String | yes |
| LastActivityOn | System.DateTime | yes |
| UserID | System.String | yes |
| ActivityType | System.String | yes |
| ActivityProject | System.String | yes |
| ActivityComment | System.String | yes |
| OrigCompany | System.String | yes |
| SysRowID | System.Guid | yes |

### Tasks

| Column | Native type | Nullable |
|---|---|---|
| SysTaskNum | System.Int64 | yes |
| SysTaskNumText | System.String | yes |
| TaskDescription | System.String | yes |
| TaskType | System.String | yes |
| StartedOn | System.DateTime | yes |
| EndedOn | System.DateTime | yes |
| SubmitUser | System.String | yes |
| TaskStatus | System.String | yes |
| Company | System.String | yes |
| AgentID | System.String | yes |
| AgentSchedNum | System.Int64 | yes |
| AgentSchedNumText | System.String | yes |
| AgentTaskNum | System.Int32 | yes |
| RunProcedure | System.String | yes |
| InitiatorSource | System.String | yes |
| ActivityMsg | System.String | yes |
| History | System.Boolean | yes |
| TaskNote | System.String | yes |
| LastActivityOn | System.DateTime | yes |
| UserPIDInfo | System.String | yes |
| ProcessID | System.String | yes |
| IsSystemTask | System.Boolean | yes |
| SysRowID | System.Guid | yes |
| ProgressPercent | System.Int32 | yes |
| EdgeCorrelationID | System.String | yes |
| HostServerID | System.String | yes |

### TaskMessages

| Column | Native type | Nullable |
|---|---|---|
| SysTaskNum | System.Int64 | yes |
| SysTaskNumText | System.String | yes |
| EntryNum | System.Int32 | yes |
| EnteredOn | System.DateTime | yes |
| IsError | System.Boolean | yes |
| MsgText | System.String | yes |
| SysRowID | System.Guid | yes |
| MsgType | System.String | yes |

### Email

| Column | Native type | Nullable |
|---|---|---|
| LogNum | System.Int64 | yes |
| LogNumText | System.String | yes |
| Company | System.String | yes |
| UserID | System.String | yes |
| SentOn | System.DateTime | yes |
| MessageID | System.Guid | yes |
| MailerType | System.String | yes |
| Origin | System.String | yes |
| CorrelationInfo | System.String | yes |
| Success | System.Boolean | yes |
| ErrorMessage | System.String | yes |
| Subject | System.String | yes |
| From | System.String | yes |
| To | System.String | yes |
| ToCount | System.Int32 | yes |
| Cc | System.String | yes |
| CcCount | System.Int32 | yes |
| Bcc | System.String | yes |
| BccCount | System.Int32 | yes |
| ReplyTo | System.String | yes |
| ReplyToCount | System.Int32 | yes |
| SysRowID | System.Guid | yes |

### Calls

| Column | Native type | Nullable |
|---|---|---|
| Company | System.String | yes |
| RelatedToFile | System.String | yes |
| Key1 | System.String | yes |
| Key2 | System.String | yes |
| Key3 | System.String | yes |
| CallSeqNum | System.Int32 | yes |
| CallDesc | System.String | yes |
| CallText | System.String | yes |
| SalesRepCode | System.String | yes |
| CallTypeCode | System.String | yes |
| CallContactType | System.String | yes |
| CallCustNum | System.Int32 | yes |
| CallShipToNum | System.String | yes |
| CallConNum | System.Int32 | yes |
| CallVendorNum | System.Int32 | yes |
| CallPurPoint | System.String | yes |
| CallVConNum | System.Int32 | yes |
| OrigDcdUserID | System.String | yes |
| LastDcdUserID | System.String | yes |
| OrigDate | System.DateTime | yes |
| OrigTime | System.Int32 | yes |
| LastDate | System.DateTime | yes |
| LastTime | System.Int32 | yes |
| CallQuoteNum | System.Int32 | yes |
| CallQuoteLine | System.Int32 | yes |
| ChangedBy | System.String | yes |
| ChangeDate | System.DateTime | yes |
| ChangeTime | System.Int32 | yes |
| CallEmpID | System.String | yes |
| CallBuyerID | System.String | yes |
| CallOrderNum | System.Int32 | yes |
| CallInvoiceNum | System.Int32 | yes |
| CallRMANum | System.Int32 | yes |
| CallFSCallNum | System.Int32 | yes |
| PerConID | System.Int32 | yes |
| CallHDCaseNum | System.Int32 | yes |
| CallTaskID | System.String | yes |
| SysRowID | System.Guid | yes |
| CallPerConID | System.Int32 | yes |
| RelatedToSysRowID | System.Guid | yes |
| CallProjectID | System.String | yes |

### Tracking

| Column | Native type | Nullable |
|---|---|---|
| Company | System.String | yes |
| ActivityType | System.Int32 | yes |
| ActivityID | System.String | yes |
| ActivityDesc | System.String | yes |
| Frequency | System.Int32 | yes |
| CompanyVisibility | System.Int32 | yes |
| RetentionDurationDays | System.Int32 | yes |
| Enabled | System.Boolean | yes |
| LogDetail | System.Boolean | yes |
| ActivityRetentionDays | System.Int32 | yes |
| SystemFlag | System.Boolean | yes |
| SysRowID | System.Guid | yes |

### Alerts

| Column | Native type | Nullable |
|---|---|---|
| Company | System.String | yes |
| Alertnum | System.Int32 | yes |
| Description | System.String | yes |
| Active | System.Boolean | yes |
| Memo | System.Boolean | yes |
| AlertFlag | System.Boolean | yes |
| AlertText | System.String | yes |
| EMailAddr | System.String | yes |
| EMailCC | System.String | yes |
| EmailFromAddr | System.String | yes |
| EmailFromLabel | System.String | yes |
| SysRowID | System.Guid | yes |

### AlertErrors

| Column | Native type | Nullable |
|---|---|---|
| Company | System.String | yes |
| Alertnum | System.Int32 | yes |
| ErrLogNum | System.Int32 | yes |
| ErrorType | System.String | yes |
| Description | System.String | yes |
| EMailAddr | System.String | yes |
| EMailCC | System.String | yes |
| Sender | System.String | yes |
| SentDate | System.DateTime | yes |
| SentTime | System.Int32 | yes |
| AlertText | System.String | yes |
| EmailFromAddr | System.String | yes |
| EmailFromLabel | System.String | yes |
| MimeHeader | System.String | yes |
| ErrorText | System.String | yes |
| AlertDate | System.DateTime | yes |
| AlertTime | System.Int32 | yes |
| Plant | System.String | yes |
| SysRowID | System.Guid | yes |

## Ownership and cache

ParseFile borrows its TextReader and ParseOptions/Limits. QueryParsed borrows its model/query. All returned DataSets are caller-owned. GetParser has exactly one Parser table, one Capabilities:Object column and one row containing the version-1 ValueTuple of ParseFile, QueryParsed and CompareXml delegates. The acquisition helper performs schema/cardinality/version/exact-type/null checks once.

Cache identity includes authenticated installation/company/user, canonical location, content hash and compatible parser format. Memory plus Ferry UserData retain accepted sources and searchable expansions. Both use a 600-second sliding window with lazy cleanup. A saved snapshot is extended at most once per five minutes (half its lifetime), so it stays saved for five to ten minutes after its last use; each extension carries its own Ferry `Request.OperationId` when Ferry advertises metadata recovery, an uncertain one is observed once by the same ID and never replayed, and any extension that did not definitely complete is an ErrorData row (`RETENTION_FAILED` or `RETENTION_UNCERTAIN`, Stage `Retention`). Pinned reads use memory, saved expansion, saved source, then original-source recovery; normal role/company checks remain. A saved-cache failure other than a verified integrity failure never fails the read: it is an ErrorData row and the original source is read instead. Data precedes completion manifests. Source hashes are supplied by Ferry, not independently rehashed by LogLib. Server transfer requests are 16 MiB; browser chunks are 4 MiB. ManageLogCache previews/deletes exact owned saved data and reports an incomplete Ferry listing as incomplete, never as empty. Saved snapshots belong to this server and IIS site; lazy cleanup never deletes another server's snapshots. Age, existence and ownership are always read from Ferry; a saved copy without Ferry timestamps is unavailable (`TIMESTAMP_UNAVAILABLE`) and never deleted automatically. PurgeLogCache (Security Manager) previews or removes the caller's own expired snapshots that lazy cleanup cannot remove, including copies another server saved for that caller. DownloadOpenedLog returns saved source chunks without exposing private locations; ResolveLogDownload remains a current-source descriptor.

Pinned detail/nearby/download calls require an expected file content SHA256; detail also requires ordinal and RecordHash. GetServerLogRecord may return current-file detail after a whole-file change only when that exact ordinal and complete parsed-record hash still match. It discloses the change; the caller must keep its original search snapshot. Nearby records, pinned paging and downloads retain strict whole-file identity. Refresh accepts current bytes deliberately. Watch does not replace the caller selection and proves append using the old-length current-byte prefix hash. Caller baseline record counts are not trusted.

Recorded units: server dur is milliseconds; rendering times are milliseconds and report sizes KB; other native runtime units remain native/unknown. Source API metadata is not a promise that every future row/file is accessible.
