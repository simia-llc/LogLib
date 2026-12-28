# LogLib limits

This page lists the limits LogLib applies. The Log app's own limits are on a separate page. Every limit is published in the contract (`GetContract`, `contract.limits`).

A limit never silently shortens a result. When one applies, the result says so in Coverage, Page or ErrorData. Responses are bounded by `MaxResponseBytes`, which fails explicitly rather than truncating.

## Server-log files

| Limit | Value | When it applies |
| --- | --- | --- |
| `MaxFileBytes` | 256 MiB per original file | A larger file is refused explicitly, never searched in part. |
| Source count | At least one; no policy maximum | There is no `MaxFiles` limit. File processing remains sequential, with per-file admission and investigation time checks. |
| `MaxQueryBytes` | 96 MiB across selected files | Published in API 1 metadata. Server investigation processes files one at a time and does not enforce it. |
| `MaxRows` | 500 result rows per page | A page size, not a scan size. Summaries cover the whole scanned file. |
| `MaxSkip` | 2,147,483,647 | `Skip` is a 32-bit integer in API 1. |
| `MaxRadius` | 50 records each side | Context around a selected record. |
| `WorkMilliseconds` | 20 s | One Ferry acquisition (original source or saved artifact), one query batch, or one call of the public full-model parser. A saved-cache read that reaches it falls back to the original source with an ErrorData row. |
| `InvestigationMilliseconds` | 5 minutes per investigation | After this time no further file that needs source or storage work is started; a file already in memory is still searched. Files already searched are returned; each later file gets a Partial Coverage row with code `LIMIT_REACHED`, and the result is marked incomplete. Searching the remaining files again reuses what was already read. The check runs between files. |
| `WaitMilliseconds` | 60 s | The longest a request waits behind another request's shared fill of the same file, or for a source being retired, before `BUSY`. In a multi-file investigation that file gets a Partial Coverage row and an ErrorData row with code `BUSY`, and the other files are still returned; single-file operations fail with `BUSY`. |
| Search batch flush | 512 records or 2 MiB | When batch memory is reused. Never ends a scan or hides records. |
| Message field | 16,384 characters | Display field only, marked `MessageTruncated`. The full record is still searched and available in detail. |

Native source pages continue for any row offset that fits a 32-bit integer. `ListChangeLogTables` returns every table name, `GetTaskParameters` returns every parameter, and `ListLogFiles` accepts any positive page size.

### Investigation-time budget

`InvestigationMilliseconds` is 300,000 ms (five minutes). Measured stalls were 539 s and 1,192 s; the longest legitimate search was 3 min 26 s. This is a between-file work budget, not a guarantee that an in-flight call ends at five minutes. Removing the unmeasured eight-file default does not change it. Request schema, request-byte and response-byte checks remain in force.

### File-size admission

`MaxFileBytes` is 268,435,456 bytes (256 MiB). This is an admission policy above the tested range, not a measured failure point. Tests completed at 248 MiB locally and 160 MiB on an Epicor Kinetic test server. No failure point was found.

Allow about 2.4 times the file size for peak memory in the Kinetic server. This estimate comes from local peak-memory growth; the server test used FerrySandbox range reads. Native FileTransfer whole-file acquisition and its extra memory were not measured. The server worker's total memory cannot be attributed to LogLib alone.

Above about 78 MiB, the measured expansion exceeded the 64 MiB reuse-cache budget. Searches still completed, but subsequent pages, filters and detail reads parsed the file again. This threshold depends on both the file contents and its length.

Above 256 MiB, LogLib refuses the file with `LIMIT_REACHED`: "Metadata size exceeds acquisition budget before snapshot allocation." If metadata does not give a length, the snapshot length check says "File exceeds acquisition byte budget." Neither refusal returns a partial file search.

The app warns above the server-tested 160 MiB before reading the selected files and offers Continue or Cancel. The 256 MiB cap does not change transport chunks or cache budgets. The measured sizes and memory estimates above describe the tested range, not a guarantee for larger files.

## Public full-model parser (`GetParser.ParseFile`)

`MaxDepth` 128, `MaxAttributes` 256, `MaxRecordChars` 1 MiB, `MaxRecords` 100,000, `MaxNodes` 1,000,000, `MaxDocumentChars` 32 Mi characters, `MaxParsedBytes` 128 MiB. They apply to a caller that asks for one whole in-memory model; `ParseCoverage` reports when one applies. Server investigation parses in batches and is not bound by the record, node, document or model totals. Depth and attribute bounds still apply to each record. A record over `MaxRecordChars` is skipped in a server scan instead of stopping it; see [Oversized records](#oversized-records). DTDs and external entities are always refused.

## Native business sources

| Limit | Value | When it applies |
| --- | --- | --- |
| `NativeRows` | 100 rows per page | Pages continue without a page-number cap. |
| Filter rows, filter values | No maximum of their own since 1.0.0 | Bounded only by `MaxRequestBytes`; see [Request size](#request-size). Values are escaped and quoted in the native where clause. |
| `MaxSearchPatternChars` | 4,000 characters | `QueryRecords` search text, as the database's LIKE pattern in the native where clause: the text with each `[`, `%` and `_` counted as three, plus the two `%` wildcards. A hard limit of the database (SQL Server accepts a LIKE pattern of at most 8,000 bytes); measured on a lab: 3,900 accepted, 4,100 failed. A longer search is refused with `INVALID_REQUEST` before the query runs. |
| `QueryActivity` and `QueryChangeHistory` search text | No maximum of its own since 1.0.0 | These search through Entity Framework, which sends the text as a parameter, not as where-clause text, so `MaxSearchPatternChars` does not apply. See [Search text sent as a parameter](#search-text-sent-as-a-parameter). |
| Change-history table name | 128 characters | `GetRecordHistory` and the `QueryChangeHistory` table filter. SQL Server identifiers are at most 128 characters (Microsoft, "Database identifiers"). The name must also be a letter followed by letters, digits or `_`. |
| Posting header page | 100 headers | `ListPostingLogs` takes a page number only. |
| `MaxRecordChars` / `CompareElements` / `CompareDifferences` | 1,048,576 / 5,000 / 2,000 | Bounds `CompareRecords`: each input may be as large as the largest record LogLib opens. An incomplete comparison is reported as incomplete, never as equal. See [Record comparison cost](#record-comparison-cost). |

### Search text sent as a parameter

`QueryActivity` and `QueryChangeHistory` search with Entity Framework. On the 2024.2 lab (Entity Framework 6, 2026-11-25) the search was sent as `LIKE @p ESCAPE N'~'`, with the text as the parameter. For `QueryActivity`, texts of 4,100 and 1,048,576 characters, and 1,048,576 `~` characters, were accepted in 14–29 ms; the change-history query accepted the same 1,048,576-character text. 1 MiB is the tested range, not a limit. The 2026.100 lane uses Entity Framework Core, whose translation was not measured.

`QueryActivity`'s text is a scalar parameter, so only the REST transport of the Epicor server bounds it. `QueryChangeHistory`'s text arrives in the Query DataSet, so `MaxRequestBytes` (256 KiB) still bounds that request. `QueryChangeHistory` checks its query with the same validation as `QueryRecords` but does not apply `MaxSearchPatternChars`, because no part of its filter is sent as where-clause text.

### Record comparison cost

Before 1.0.0, `CompareRecords` accepted at most 200,000 characters per input (`CompareChars`), so a record LogLib could open could be too large to compare. The inputs are now bounded by `MaxRecordChars` (1,048,576 characters), and `CompareChars` is no longer in the contract. Cost is driven by `CompareElements` (5,000), which stays the real bound.

Measured on the 2024.2 lab (.NET 8.0.31, 2026-11-25), one call each:

| Input pair | Time | Allocated |
| --- | ---: | ---: |
| 1 MiB, 5,000 elements, 2,499 differences (worst shape) | 311 ms | 508 MB |
| 200,000 characters, same shape | 165 ms | 459 MB |
| 1 MiB, one element | 32 ms | — |

Allocated bytes are cumulative managed allocation, not retained memory.

## Transport

| Limit | Value | When it applies |
| --- | --- | --- |
| Server-to-server range read and upload chunk | 16 MiB | Ferry's native copy delegates use their own buffers. |
| `DownloadOpenedLog` chunk | 4 MiB | Browser transfer size. |
| `MaxRequestBytes` | 256 KiB | Request size: the single bound on a request's size. |
| `MaxResponseBytes` | 8 MiB | An oversized response fails with `LIMIT_REACHED`. |
| Relative path | No maximum of its own since 1.0.0 | Ferry checks the path's shape, and the file system limits the full path (root plus relative path), which LogLib cannot see. `MaxPathChars` (1,024) is no longer in the contract. |

### Request size

`MaxRequestBytes` (262,144 bytes, 256 KiB) is the single bound on a request's size. It is the documented operating default for the request transport budget of an Epicor Function call (`define_contract.py` records it as a tunable operating default, not a measured boundary). Before any service call, LogLib checks a running estimate of every request field against it, then the serialized request.

LogLib 1.0.0 removed three request caps that had no recorded reason and no platform constraint behind them:

- `MaxFilters` (8 native filter rows in one query). Each row is an AND-ed clause on an allowlisted field and type, so extra rows can only repeat or narrow the query. The contract no longer lists it; a client that reads `contract.limits` treats a missing limit as unbounded, as with `MaxFiles`.
- 4,096 characters in any one request text field. Neither Ferry nor Epicor imposes it.
- 200 characters in a native filter value or the native search text. Both are escaped and quoted in the where clause, so their length has no safety role. The search text still meets the database's own pattern limit, `MaxSearchPatternChars` above, which a lab measurement confirmed.

### Named inputs (1.0.0)

LogLib 1.0.0 also removed the length caps on named inputs that had no recorded reason. Each keeps its null check, and its required check where it had one:

- `ListLogFiles` cursor (4,096). The cursor is Ferry's own continuation, its length grows with the path, and Ferry validates it.
- `GetRecordDetails` string keys (200), such as a call's `RelatedTo` and `Key1`–`Key3`. They are typed service parameters, not query text. `RelatedTo` is still required.
- Ferry folder name (64). The folder must still be a letter followed by letters or digits, and Ferry accepts only its own root names.
- Relative path (`MaxPathChars`, 1,024). It leaves the contract, as `MaxFilters` did; see Transport above.
- Parser `SourceId` (256) and `FileName` (1,024). They are caller labels echoed into the result; both are still required.
- Server-log query `User`, `Action`, `Correlation`, `ExceptionType` (256), `Text` and `ReferenceValue` (2,000). They are compared in memory with recorded values, which can be as long as a record; the app sends recorded values back for exact-reference searches.
- `QueryActivity` search text (200). See [Search text sent as a parameter](#search-text-sent-as-a-parameter).
- `CompareRecords` inputs (`CompareChars`, 200,000), now `MaxRecordChars`. See [Record comparison cost](#record-comparison-cost).

Kept, with their reason:

- Change-history table name: 128 characters, raised from 64. SQL Server identifiers are at most 128 characters.
- `CheckSourceAccess` source token (32) and `GetRecordHistory` system code (3). These are shape checks: an allowlist decides, and the length check only rejects non-members early.
- `MaxSearchPatternChars` for `QueryRecords`, as measured.

## Memory cache

| Limit | Value | When it applies |
| --- | --- | --- |
| `CacheSeconds` | 600 s sliding | Lifetime of memory and saved snapshots. |
| `CacheEntryBytes` | 64 MiB per expansion | Larger expansions are not kept; the complete search still finishes. |
| `CachePrincipalBytes` / `CachePrincipalEntries` | 128 MiB / 16 per user | Eviction changes speed, never completeness. |
| `CacheWorkerBytes` / `CacheWorkerEntries` | 512 MiB / 128 per worker | As above. Lazy cleanup scans every registered entry. |
| Saved-manifest memory | 1 MiB per document, 32 per user, 128 and 16 MiB per worker | A larger document is still used, only not kept in memory. |

## Saved snapshots (FerrySandbox UserData)

| Limit | Value | When it applies |
| --- | --- | --- |
| Lifetime | 10 minutes sliding | Checked against Ferry's timestamps before any reuse or extension, on every path including Refresh and CheckServerLog. A snapshot without timestamps is never treated as expired. |
| Lifetime extension | At most once per snapshot per 5 minutes per server | Concurrent requests make one extension. A snapshot stays saved for 5 to 10 minutes after its last use, and one past its lifetime is never extended. |
| Capability answer reuse | 10 minutes | Ferry's metadata-recovery capability is read once per lifetime. |
| `CleanupCandidates` | 32 snapshots per sweep | Deletion work added to one request. Snapshots another server owns are skipped and do not count. |
| Sweep interval | Once per minute per user per server | How often expired snapshots are looked for. Not a retention lifetime. |
| Cache listing page | 200 entries | Every page is read until Ferry stops returning a cursor. |
| Saved manifest size | 1 MiB | A larger manifest is refused before parsing. |
| Total saved size | None | A failed save keeps the complete result and reports the failure in ErrorData. |

## Oversized records

A server-log record whose XML is larger than `MaxRecordChars` (1 MiB) is skipped, and the scan of its file continues.

- **Ordinals stay the same.** A skipped record keeps its ordinal, so every later record has the ordinal it would have had anyway. `RecordsScanned` and `ParseCoverage.Records` count skipped records too.
- **Coverage is Partial.** The file's Query Coverage row has `Status` Partial, `Complete` false, `FailureCode` `LIMIT_REACHED`, and a `LimitReason` with the exact count and the skipped ordinals, for example "2 records larger than MaxRecordChars (1,048,576 characters) skipped at ordinals 2, 4." When more than ten are skipped, the reason names the first ten; the count is always exact. The result is marked incomplete, because the skipped records were not searched.
- **Detail.** `GetServerLogRecord` on a skipped ordinal fails with `LIMIT_REACHED` and says the record is too large to show. Download the original file to read it. An ordinal past the end of the file is still `NOT_FOUND`.
- **Nearby records.** `GetSurroundingRecords` around or across a skipped ordinal returns the other records in the range; its Detail Coverage row is Partial and names the skipped ordinals in the range.
- **Watch.** `CheckServerLog` counts skipped records and names them in its Coverage message.
- **Reuse.** The skips are the same for the same bytes, so a scan with skipped records is kept in memory and saved like a complete one, and a saved copy reports the same skips.

The public full-model parser (`GetParser.ParseFile`) still stops at an oversized record with `LimitReached`, as before; its callers ask for one whole model within the published limits.

The 1 MiB value is a tunable operating default, not a measured boundary. It bounds the memory one record can take while it is parsed and rendered.

## Server continuation records

Server scans join untimed XML entries and text to the preceding top-level record with a `Utc` attribute. A new `Utc` attribute starts another record, even if its value is invalid; an invalid recorded time remains unknown. Entries before the first operation boundary remain separate records; their own Utc or utc attributes supply any recorded time. The selected record's XML includes every continuation. Matched and Hotspots count the combined record once, not each stack line. A combined record above `MaxRecordChars` is skipped as one record, with Partial coverage; the next timestamp starts a new record.

The hash scheme remains `loglib.record.v1`: SHA-256 of canonical record XML. Unchanged standalone records keep their hashes. Combining entries changes that record's XML and hash, and later ordinals count combined records. Start a new search after upgrading; do not reuse old ordinal/hash pairs. The saved expansion format changes to `search-first-v4`, so old expansions are not reused. Retained original bytes can be parsed again. File hashes and original downloads do not change.

The public full-model `GetParser.ParseFile` contract still returns physical top-level XML elements. Server search, full server scans, nearby records and detail share the combined-record interpretation. Detail parses the combined XML as one element.

## Long continuation stacks (local measurement, 2026-11-18)

Server grouping appends continuation fragments to one buffer and closes the root once. The root closing tag remains included in every MaxRecordChars check. Oversized records are still skipped with their ordinal; the next timed record remains readable. No size limit changed.

The fragment reader was measured before and after the change on the same machine and .NET runtime. Each size had one warm-up and three measured runs. Input was one timed Trace followed by 10,000 or 40,000 short `<X/>` elements. The canonical records were 140,043 and 560,043 characters. Figures below are medians; allocated bytes are cumulative managed allocation, not retained memory or process peak.

| Continuation lines | Before, ms | After, ms | Before allocation, bytes | After allocation, bytes |
| --- | ---: | ---: | ---: | ---: |
| 10,000 | 319.04 | 17.45 | 2,950,238,104 | 147,006,240 |
| 40,000 | 4,070.80 | 85.67 | 45,416,825,096 | 587,881,984 |

Four times as many lines now gives four times the allocation, rather than about fifteen times. XML readers and writers still allocate per fragment. This measures record assembly only: it is not whole-parser, Kinetic server, network or hosted-browser timing. The tested sizes are examples, not supported maximums. The maintainers' test harness also checks every retained fragment and an 80,000-element stack that exceeds the existing character limit.

Epicor is a trademark or registered trademark of Epicor Software Corporation registered in the United States and other countries. Kinetic is a brand of Epicor Software Corporation. Simia is independent and not affiliated with Epicor.

## Timestamp attributes

Timestamp projection accepts both `Utc` and lowercase `utc`, with `Utc` taking precedence when both exist. A present invalid or empty value is Unknown, not Missing. Record boundaries remain `server-records-v2`: an uppercase `Utc` starts an operation and continuation fragments keep their existing owner. Recognizing a lowercase timestamp on an existing record changes its time fields, not its canonical XML, ordinal or hash. The searchable cache format is `search-first-v5`; earlier expansions are rebuilt from retained source bytes so missing-time results do not survive the upgrade.
