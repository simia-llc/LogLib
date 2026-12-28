# Installing and updating LogLib

LogLib 1.0.0 is an Epicor Kinetic Function Library with 26 Functions: 25 remote data Functions and the in-process `GetParser`. You install it with Kinetic Function Library import. You need Kinetic administrator rights to import, publish and assign libraries.

The recommended route is to install the released packages as they are, through Simia Setup. This guide covers the alternative: building a package for your own company and owner and importing it yourself.

## Before you start

1. **Find your native lane.** Check your environment's Kinetic version and pick the matching lane in [native lanes](LOGLIB-NATIVE-LANES.md): 2026.100, 2025.2 or 2024.2.
2. **Install [Ferry](https://github.com/simia-llc/Ferry) first.** LogLib needs the Ferry library with its `Dispatch` Function. FerryFileTransfer is required for server logs. FerrySandbox holds the saved search cache. FerryPostingLogs and FerryWindowsEvents are needed only for posting-log and Windows-event evidence. The [README](../README.md#requirements) lists each provider and what uses it. LogLib does not install or upgrade Ferry. If FerrySandbox reports `metadataRecoveryVersion` 1 or later, LogLib uses it; older Ferry still works.
3. **Know your values.** You need your company ID (`<company>`), the library owner user (`<owner>`), a short name for the environment (`<environment-id>`), and, when updating, the existing library's GlobalID and revision.
4. **Windows events** also need a Windows Kinetic server and read rights to the event channels.

## Build the package

From the repository root (see [native lanes](LOGLIB-NATIVE-LANES.md) for requirements):

```text
python LogLib/scripts/build.py --lane <lane> --company <company> --owner <owner> --environment-id <environment-id> [--global-id <guid>] [--revision <n>]
```

The package is `LogLib/release/lanes/<lane>/LogLib.efxj`; its SHA-256 is in the `SHA256SUMS` file beside it. To rebuild the released packages byte for byte, use the sample values in the README's [Rebuilding the released packages](../README.md#rebuilding-the-released-packages).

## Install for the first time

1. In Kinetic software, open **Function Library Maintenance** and confirm no library named `LogLib` exists.
2. Import `LogLib.efxj` into your company.
3. Open the imported library and check that it compiles without errors. Warnings are expected; errors are not.
4. Check that it has 26 Functions and references the `Ferry` library.
5. Publish the library and allow it for your company.
6. Give users access: Security Managers can always use LogLib; other users need membership in the `LogView` security group. Create that group in Kinetic Security Group maintenance if it does not exist. LogView grants company-wide read of change-log and captured-activity records, including before and after values, so grant it only to people allowed to see them. `GetContract` and `GetParser` work without LogView. See [What LogView allows](#what-logview-allows).
7. Verify: call `GetContract`. It should return API version 1 and your company and user in its `Context` table.

## Update an existing installation

1. **Export the installed library first** and keep the file. It is your rollback. Note its GlobalID and revision.
2. Build with `--global-id` and `--revision` set to those values, so the import replaces the same library.
3. Import with the overwrite option.
4. Check compilation, the Function count and the `Ferry` reference, as above.
5. Publish, then call `GetContract` and check that `BuildId` matches the `buildId` in the package's `manifest.json`.

If an import times out, do not import again straight away. Open the library and check whether the import already happened. Imports can finish after the tool reports a timeout.

If an update breaks a working library, import the exported file from step 1 and check it again.

## What LogView allows

**LogView membership grants company-wide read access to change history and captured activity.** Read this before you add users.

- The Functions `ListChangeLogTables`, `QueryChangeHistory`, `QueryActivity` and `GetActivityDetails` read the `Ice.ChgLog` and `Ice.SysActivity` tables directly. They filter only by the current company.
- A LogView member can therefore read every change-log and captured-activity record in that company, including the recorded before and after values. Kinetic table and field security does not narrow these two sources.
- A Security Manager has the same access without the group.
- Grant LogView only to people who are allowed to see that data.

Other sources go through Kinetic services or Ferry providers and apply their own checks, so a user may see less there than an administrator.

Two Functions work without LogView, so a consumer can explain a missing permission:

- `GetContract` returns connection metadata only: the library contract, the current company and the current user.
- `GetParser` returns the in-process parser. It reads no data.

## Purging saved cache

Saved snapshots that ordinary cleanup cannot remove (for example ones another server saved) are never reused once expired and never deleted automatically. A Security Manager can call `PurgeLogCache` with `iDelete=false` to list them and `iDelete=true` to remove the expired ones. Purge removes only the calling user's own saved cache, including copies another server saved for that user; it never removes a snapshot still within its ten-minute lifetime or one whose age is unknown.

## Removing

Removing the Log app keeps LogLib and Ferry. Before removing LogLib, check that no other app or library uses it. Removing LogLib never requires removing Ferry, its providers or anything they depend on. Other apps may use them.

Epicor is a trademark or registered trademark of Epicor Software Corporation registered in the United States and other countries. Kinetic is a brand of Epicor Software Corporation. Simia is independent and not affiliated with Epicor.
