# LogLib

LogLib 1.0.0 is a reusable, read-only library for Epicor Kinetic software (API 1, 26 Functions) for diagnostic records, which these documents call evidence. It reads server logs, Windows events, posting logs, change history, activity, tasks, mail, calls and alerts, and returns typed DataSets with explicit coverage. It needs the installed Ferry; it does not need the Log app.

- Behavior lives in `src/*.csfrag`. Native compositions are in `scripts/native.py`; the API, schemas and limits are in `scripts/define_contract.py`.
- Native Function bodies, `contracts/contract.json`, the API reference and the packages are generated. Do not edit them by hand.
- The application server receives custom-code Functions in `release/lanes/<lane>/LogLib.efxj`. No custom DLL is deployed.
- `src/ParserAcquisition.cs` is the public helper another Kinetic Function uses to acquire and check LogLib's parser.

Build the three native lanes (2026.100, 2025.2, 2024.2) as described in [native lanes](../docs/LOGLIB-NATIVE-LANES.md). The build refuses to write a package that contains paths or account names from the machine that built it. It needs Node for that check; set `LOG_NODE` when Node is not on `PATH`.

Read next:

- [LogLib developer manual](../docs/guide/loglib-guide.md) for people, and the [AI integration guide](../docs/LOGLIB-AI-GUIDE.md) for agents.
- [API and schema reference](../docs/LOGLIB-API.md), generated from the contract.
- [Limits](../docs/LOGLIB-LIMITS.md).
- [Installing and updating](../docs/LOGLIB-INSTALL.md) and [implementation notes](../docs/LOGLIB-DEVELOPER.md).
- [LogLib agent skill](../skills/loglib/SKILL.md).

Epicor is a trademark or registered trademark of Epicor Software Corporation registered in the United States and other countries. Kinetic is a brand of Epicor Software Corporation. Simia is independent and not affiliated with Epicor.
