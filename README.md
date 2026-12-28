# LogLib

LogLib is a read-only Epicor Kinetic Function Library for investigating what happened on a Kinetic server. It reads diagnostic records, which these documents call evidence: server logs, Windows events, posting logs, change history, activity, tasks, mail, calls and alerts. It returns typed DataSets that say exactly how complete each answer is.

LogLib 1.0.0 has 26 Functions: 25 remote data Functions that any Kinetic client can call, and `GetParser`, which hands the server-log parser to other Functions on the same server. It is licensed under the Apache License 2.0.

## Requirements

- **Epicor Kinetic** 2024.2, 2025.2 or 2026.100 (native packages 4.3.200, 5.1.100 and 5.2.100). Each has its own build lane; see [native lanes](docs/LOGLIB-NATIVE-LANES.md).
- **[Ferry](https://github.com/simia-llc/Ferry)**, installed and published first. LogLib calls Ferry's `Dispatch` Function and reads every file through Ferry providers:

  | Provider | Used for | Needed |
  |---|---|---|
  | `FerryFileTransfer` | Listing and reading server logs | Yes, for server logs |
  | `FerrySandbox` | LogLib's saved search cache (UserData) | Yes, for server logs |
  | `FerryWindowsEvents` | Windows event channels | Only for Windows events |
  | `FerryPostingLogs` | Posting logs | Only for posting logs |

  Without an optional provider, that source reports itself unavailable; everything else works.
- **Access:** Security Managers can use every Function. Other users need membership of a security group with the ID `LogView`. Read [What LogView allows](docs/LOGLIB-INSTALL.md#what-logview-allows) before you add anyone.

LogLib does not need the Log app or Inlay.

## Install

The released packages, one per Kinetic version, are built with neutral sample values (see [Rebuilding the released packages](#rebuilding-the-released-packages)). Install them as they are, through Simia Setup. This is the recommended route.

Building a package for your own company and owner and importing it yourself is the alternative: see [Build](#build) below and [Installing and updating](docs/LOGLIB-INSTALL.md).

## Repository layout

| Folder | Contents |
|---|---|
| `LogLib/src/` | The library: C# fragments joined into each Function, and `ParserAcquisition.cs` for native consumers |
| `LogLib/scripts/` | The build (`build.py`), the API and schema definition (`define_contract.py`), native Function compositions (`native.py`) and the build-path guard (`build_guard.py`) |
| `LogLib/contracts/` | The generated contract, the per-lane native settings and the generated browser validation module |
| `tools/` | The scanners the build runs on every package it writes |
| `docs/` | Install guide, developer manual, API reference, limits and examples |
| `skills/loglib/` | A skill file that teaches an AI coding assistant to use LogLib correctly |

## Build

You need Python 3 and Node (tested with Python 3.13 and Node 24). From the repository root, build one lane at a time (lanes share output folders):

```text
python LogLib/scripts/build.py --lane <lane> --company <company> --owner <owner> --environment-id <environment-id> [--global-id <guid>] [--revision <n>]
```

`<lane>` is `2026.100`, `2025.2` or `2024.2`. The package is written to `LogLib/release/lanes/<lane>/LogLib.efxj`, with its manifest and `SHA256SUMS`. The build refuses to write a package that contains folder paths or the account name of the machine that built it. [Installing and updating](docs/LOGLIB-INSTALL.md) explains the values and the import.

### Rebuilding the released packages

The released 1.0.0 packages were built with sample identity values. The same command rebuilds them byte for byte:

```text
python LogLib/scripts/build.py --lane <lane> --company LLDEMO --owner LLOWNER --environment-id neutral --revision 1 --global-id a8c972b8-cd3b-597e-a562-73bc3088e60c
```

| Lane | SHA-256 of `LogLib.efxj` |
|---|---|
| `2024.2` | `ff6223336e988b729e8ffa39caf9615b7f9b6d45a9d6016e888b41f7db9dcaba` |
| `2025.2` | `567c8bc15f5467e920d10638792df7ca9a6ecc305e4c3a5dfd0439294f21e386` |
| `2026.100` | `8dcf16de76106048e383c96653cebdd85fc56f5db4d36e9e45a605c0021031fe` |

Every argument is part of the package: a different company, owner, environment ID, revision or GlobalID gives different bytes and a different `BuildId` in GetContract. To build for your own installation instead of installing the released packages, use your own values as described above.

## Check a build

This repository holds the product source and what building needs; the test suites are not part of it. To check a build:

- Rebuild the released packages with the command above and compare each SHA-256 with the table.
- Run `python LogLib/contracts/emit_reference.py --check` from the repository root. It fails when the API reference or the client validation module differs from the contract.

Neither proves behavior on a Kinetic server: import the package and check it there as the install guide describes. The Kinetic compiler is the final check of every generated Function.

## Documentation

- [Developer manual](docs/guide/loglib-guide.md) for people, and the [AI integration guide](docs/LOGLIB-AI-GUIDE.md) for agents
- [API and schema reference](docs/LOGLIB-API.md), generated from the contract
- [Installing and updating](docs/LOGLIB-INSTALL.md)
- [Limits](docs/LOGLIB-LIMITS.md) and [native lanes](docs/LOGLIB-NATIVE-LANES.md)
- [Implementation notes](docs/LOGLIB-DEVELOPER.md)
- [Browser example](docs/examples/loglib-browser.mjs) and [native parser example](docs/examples/ParserExample.cs)

## License and security

LogLib is licensed under the [Apache License 2.0](LICENSE); see [NOTICE](NOTICE.md). To report a security problem, follow [SECURITY.md](SECURITY.md).

Epicor is a trademark or registered trademark of Epicor Software Corporation registered in the United States and other countries. Kinetic is a brand of Epicor Software Corporation. Simia is independent and not affiliated with Epicor.
