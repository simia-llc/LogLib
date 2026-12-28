# LogLib native lanes

LogLib 1.0.0 (API 1) is built from one source tree into three native packages, one per Epicor Kinetic native lane. Each package uses the Ferry that is already installed on the receiving environment. LogLib never ships, pins or upgrades Ferry.

The server record model is `server-records-v2` on every lane. Follow-up requests must echo it; positions from another record model are refused before any source read. See [the API reference](LOGLIB-API.md#server-record-identity).

## Lanes

Choose the lane from the receiving environment's current native version, not from its name. Check that version before every build.

| Lane | Native format | Kinetic application family | EFx C# language | Report rendering statistics |
| --- | --- | --- | --- | --- |
| 2026.100 | 5.2.100 / EF Core | 12.2.100 | 12 | Available |
| 2025.2 | 5.1.100 / EF6 | 12.1.100 | 7.2 | Available |
| 2024.2 | 4.3.200 / EF6 | 11.3.200 | 7.2 | Unavailable (see below) |

The lane values live in `LogLib/contracts/native-lanes.json`. A 2026.100 package must never be relabelled for a 2025.2 or 2024.2 server.

## What LogLib uses from Ferry

Current Ferry speaks the native `ferry/2` protocol, ships date-numbered releases, and exposes the providers below through `EfxLib.Ferry.Dispatch`. LogLib references only the `Ferry` library; Ferry dispatches to its providers.

| Provider | Used for | Required |
| --- | --- | --- |
| FerryFileTransfer | Listing and reading server-log files | Yes, for server logs |
| FerrySandbox | The saved snapshot cache in the caller's UserData | Yes, for saved reuse; without it searches still work |
| FerryWindowsEvents | Windows event channels and events | Yes, for Windows events |
| FerryPostingLogs | Posting-log headers, nodes and search | Yes, for posting logs |

LogLib uses these Ferry behaviors:

- **Metadata recovery.** When FerrySandbox advertises `capabilities.metadataRecoveryVersion` 1 or later, every retention touch carries its own `Request.OperationId`. An uncertain touch is observed once with `metadata.status` under the same ID and closed with `metadata.close` once settled. A touch is never replayed. A successful touch is not closed. Without the capability, touches are sent without an ID.
- **Timestamps.** Saved-copy age comes from Ferry's `Provider__MetadataUpdatedAt`, else `Provider__PublishedAt`. If Ferry returns neither, the saved copy is treated as unavailable (ErrorData `TIMESTAMP_UNAVAILABLE`, original source read) and is never deleted automatically.
- **Upload reconcile.** A `notCommitted` reconcile is a definite failure: LogLib cancels and closes the transfer. A failed or malformed reconcile, or a malformed publish receipt, proves nothing, so the publication stays uncertain and is never canceled.
- **Incomplete listings.** A listing page with `Result.Incomplete` makes LogLib report the cache state as incomplete. LogLib never concludes that nothing is saved, and never deletes, from an incomplete listing.
- **Error codes.** Ferry codes outside LogLib's public table map to the nearest documented code (for example `SOURCE_UNAVAILABLE` and `PLUGIN_UNAVAILABLE` to `DEPENDENCY_UNAVAILABLE`, `OPERATION_CLOSED` and `RECOVERY_REQUIRED` to `SOURCE_FAILURE`). ErrorData keeps Ferry's original code in `ProviderCode`, and Ferry's structured error tables arrive in `oErrorData` as `Provider__<table>`.

## Saved snapshot ownership

A saved snapshot belongs to the server and IIS site that saved it: machine name plus a hash of the application's physical path and IIS application pool (`APP_POOL_ID`; without it, the application path alone). A recycled worker process on the same site owns the same snapshots and cleans them up. Another server is a different owner; LogLib never deletes another server's snapshots automatically. Ownership and existence are always read from Ferry, never from a process-local cache.

Lazy cleanup skips snapshots this server does not own. `PurgeLogCache` (Security Manager) previews and removes the caller's own expired snapshots that cleanup cannot remove, including copies another server saved for that caller. The read lease that protects a snapshot from deletion coordinates requests within one worker process only. During an overlapped recycle, or on a site configured as a web garden (several worker processes), another process of the same site can expire or remove a snapshot that a request is reading. Concurrent processes of one site can also leave an incomplete cached entry. A reader whose snapshot was removed falls back to the original source and reports the cache failure. If the original file has rotated or changed since the snapshot was saved, the earlier bytes cannot be recovered: a pinned page or detail request reports `SOURCE_CHANGED`, and Refresh reads the current file, not the earlier contents. LogLib never alters the records it reads. Cross-process coordination is not provided.

## Build

You need Python 3.10 or later. Build lanes one at a time: they share generated folders. From the repository root:

```text
python LogLib/scripts/build.py --lane <lane> --company <company> --owner <owner> --environment-id <environment-id> [--global-id <guid>] [--revision <n>]
```

- `--environment-id` is any short name you choose for the receiving environment. It is recorded in the package manifest.
- `--revision` defaults to 1 and is always recorded, so a build with or without `--revision 1` is byte-identical. Pass the receiving library's exported revision when rebuilding for an update.
- `--global-id` sets the library GlobalID. Without it, the build uses the all-zero example ID; pass the receiving library's GlobalID to update an installed library in place.
- The package is `LogLib/release/lanes/<lane>/LogLib.efxj`, with `manifest.json` and `SHA256SUMS` beside it.

After changing the contract in `LogLib/scripts/define_contract.py`, regenerate `contracts/contract.json`, the API reference and the client validation module:

```text
python LogLib/scripts/define_contract.py
python LogLib/contracts/emit_reference.py
```

Every generated Function must compile in the receiving environment. The Kinetic Function Library compiler is the final check: import the package and confirm it compiles without errors before you publish it.

## Installing on an environment

See [installation and recovery](LOGLIB-INSTALL.md).

## 2024.2 report rendering

The 4.3.200 compiler reports that `SysActivityReportRender` does not exist (CS0246/CS1061). The 2024.2 package omits that reference, returns recorded activity details normally, and reports rendering statistics as unsupported incomplete coverage (`UNSUPPORTED_CAPABILITY`). It never substitutes job duration or reports an empty success. The newer lanes keep the table and its statistics.

## Integer values across lanes

Native DataSet JSON readers can choose different CLR types for an integer. Inputs accept lossless Int32, Int64 and Decimal values, whole finite Double values and exact signed integer text. Fractional, overflowing, nonfinite and malformed values are refused. Exact text and Decimal keep the full Int64 range.

Epicor is a trademark or registered trademark of Epicor Software Corporation registered in the United States and other countries. Kinetic is a brand of Epicor Software Corporation. Simia is independent and not affiliated with Epicor.
