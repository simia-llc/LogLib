"""Emit API/schema documentation and reusable client validation from the contract.

With --check, write nothing and fail when a committed output differs from a fresh generation."""

import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
contract = json.loads((ROOT / 'contracts/contract.json').read_text(encoding='utf-8'))
data_functions = len([f for f in contract['functions'] if f['id'] != 'GetParser'])
lines = [
    '# LogLib API and schema reference',
    '',
    'LogLib '
    + contract['libraryVersion']
    + '. API version ' + str(contract['apiVersion'])
    + ', parser contract ' + str(contract['parserVersion'])
    + ', record scheme `' + contract['recordScheme'] + '`. This reference is generated from the '
    'maintained contract by `LogLib/contracts/emit_reference.py`; do not edit it by hand.',
    '',
    'All '
    + str(data_functions)
    + ' data Functions return `oData:DataSet`, `oSuccess:Boolean`, `oPartial:Boolean`, `oMessage:String`, '
    '`oErrorCode:String`, and `oErrorData:DataSet`. Empty complete evidence is success; '
    'incomplete usable evidence is success plus partial/Coverage; '
    'fatal authorization/integrity failures discard evidence. GetParser is in-process only.',
    '',
    'The native schema is fixed. JSON DataSets can erase the type of all-null nullable columns and represent integer '
    'columns as Decimal or Int64. The boundary accepts only exact, integral values within the declared range. '
    'Fractional/overflowing integer inputs are refused. Decimal criteria accept native Decimal or exact invariant '
    'decimal text, with round-trip checks to refuse rounding. Query objects are borrowed and are not mutated.',
    '',
    'Remote callers receive data, never delegate carriers. XML comparisons are positional with expanded names; '
    'ignoreVolatile excludes only Utc, correlationId, pid, tid, machine. Metadata and parsed detail are not original '
    'bytes; original transfer uses Ferry and pinned full hash.',
    '',
    '## Server record identity\n\n'
    'Server records have a model generation, reported as `RecordModelGeneration` by GetContract and as '
    '`RecordIdentity.Generation` in responses. It names how server-log entries are grouped into records, and so what '
    'an ordinal and a record hash refer to. It is not the file hash, the hash algorithm or an internal cache format.\n\n'
    'The current generation is `' + contract['recordModelGeneration'] + '`. Searches, nearby reads and detail return '
    'one RecordIdentity row with Generation and an empty RecordHash. Keep that generation with every returned record '
    'and page, including Back history and exported references. A new search may omit RecordIdentity only when it '
    'starts at Skip 0 with unpinned sources.\n\n'
    'For InvestigateServerLogs, GetSurroundingRecords and GetServerLogRecord, iSelection accepts the usual Sources '
    'table plus one RecordIdentity row. Echo the kept Generation. Nearby must also supply the selected center '
    'RecordHash in that row; detail supplies iRecordHash. Paging includes previous-page navigation to Skip 0. '
    'Every pinned search and every record follow-up rejects a missing or different generation with '
    '`RECORD_MODEL_CHANGED`: search again. A supplied different generation is rejected even on an unpinned first page. '
    'The check happens before source or cache access. The server never relocates an ordinal by hash.\n\n'
    'Nearby verifies both the pinned file hash and center record hash before returning neighbors. A wrong record hash '
    'returns SOURCE_CHANGED; an oversized skipped center returns LIMIT_REACHED because its identity cannot be '
    'verified. The locator requires the generation, file hash and record hash from a search or ticket. An ordinal '
    'alone is not a safe locator.\n\n'
    'A consumer should reuse snapshot metadata only when source, file hash, ordinal, record hash and generation all '
    'match the returned detail; otherwise use the new result or leave unavailable metadata out. Nearby rows belong '
    'with a record only when their verified center and all row generations match that record.\n\n'
    'Repeated errors counts each matching record once, grouped by its first recorded exception. Nested exceptions and '
    'continuation Exception elements remain in detail and searchable text, but do not add occurrences. Public '
    'ParseFile returns physical top-level elements. Empty Utc attributes start records and have Unknown time, '
    'not Missing time. Timestamp projection accepts Utc and utc (Utc wins if both exist). Records are grouped by the '
    'Utc attribute only: a lowercase utc attribute supplies the time but does not start a record.',
    '',
    '## Functions',
    '',
    '| Function | Ordered inputs | Notes |',
    '|---|---|---|',
]
for f in contract['functions']:
    lines.append(
        '| '
        + f['id']
        + ' | '
        + (', '.join('`' + p['name'] + ':' + p['type'] + '`' for p in f['inputs']) or 'none')
        + ' | `'
        + f['notes']
        + '` |'
    )
lines += [
    '',
    '## Table aliases',
    '',
    'Schema IDs distinguish same-named request tables across workflows. GetContract returns its source catalog in '
    'Sources; selection Sources uses its own canonical location/hash schema.',
    '',
    '| Function | Table | Schema ID |',
    '|---|---|---|',
]
for alias in contract['tableAliases']:
    lines.append('| ' + alias['function'] + ' | ' + alias['table'] + ' | ' + alias['schema'] + ' |')
lines += [
    '',
    'Keys uses EmailKeys/AuditKeys/TaskDetailKeys/AlertKeys/CallDetailKeys according to the singular detail source. '
    'RecordKeys uses TaskKeys for task-messages, CallKeys for calls, ChangeKeys for change. Non-file CheckSourceAccess '
    'uses an empty location DataSet.',
    '',
    '## Source filters',
    '',
    '| Source | Field | Type | Operators |',
    '|---|---|---|---|',
]
for source, fields in contract['filters'].items():
    for field in fields:
        lines.append(
            '| '
            + source
            + ' | '
            + field['name']
            + ' | '
            + field['type']
            + ' | '
            + ('from/to native calendar time' if field['type'] == 'System.DateTime' else 'eq')
            + ' |'
        )
lines += [
    '',
    'Literal server text searches cover recorded values, not XML markup. User/action/correlation and reference values '
    'are exact ordinal matches. Source filters are ANDed. Native text searches use only the published allowlist and '
    'escape backend wildcards. No arbitrary SQL/where/service input is accepted.',
    '',
    '## Limits',
    '',
    '| Name | Value |',
    '|---|---|',
]
for name, value in contract['limits'].items():
    lines.append('| ' + name + ' | ' + str(value) + ' |')
lines += ['', 'Every limit is listed in [LOGLIB-LIMITS.md](LOGLIB-LIMITS.md).']
lines += [
    '',
    '## Typed schemas',
    '',
    'Nullable values remain DBNull/JSON null. Exact Int64/Decimal text companions accompany native numeric fields. '
    'Native dates keep source/unknown timezone semantics; columns named TimeUtc/AcquiredUtc/LastAccessUtc/ExpiresUtc '
    'carry UTC.',
    '',
]
for name, fields in contract['tables'].items():
    lines += ['### ' + name, '']
    if name == 'Groups':
        lines += [
            'Dimension is `User` or `Action`. To find records by correlation ID, use the Query `Correlation` field.',
            '',
        ]
    lines += ['| Column | Native type | Nullable |', '|---|---|---|']
    for p in fields:
        lines.append('| ' + p['name'] + ' | ' + p['type'] + ' | ' + ('yes' if p['nullable'] else 'no') + ' |')
    lines += ['']
lines += [
    '## Ownership and cache',
    '',
    'ParseFile borrows its TextReader and ParseOptions/Limits. QueryParsed borrows its model/query. All returned '
    'DataSets are caller-owned. GetParser has exactly one Parser table, one Capabilities:Object column and one row '
    'containing the version-1 ValueTuple of ParseFile, QueryParsed and CompareXml delegates. The acquisition helper '
    'performs schema/cardinality/version/exact-type/null checks once.',
    '',
    'Cache identity includes authenticated installation/company/user, canonical location, content hash and compatible '
    'parser format. Memory plus Ferry UserData retain accepted sources and searchable expansions. Both use a '
    '600-second sliding window with lazy cleanup. A saved snapshot is extended at most once per five minutes (half its '
    'lifetime), so it stays saved for five to ten minutes after its last use; '
    'each extension carries its own Ferry `Request.OperationId` when Ferry advertises metadata recovery, an uncertain '
    'one is observed once by the same ID and never replayed, and any extension that did not definitely complete is an '
    'ErrorData row (`RETENTION_FAILED` or `RETENTION_UNCERTAIN`, Stage `Retention`). Pinned reads use memory, saved '
    'expansion, saved source, then original-source recovery; normal role/company checks remain. A saved-cache failure '
    'other than a verified integrity failure never fails the read: it is an ErrorData row and the original source is '
    'read instead. Data precedes completion manifests. Source hashes are supplied by Ferry, not independently rehashed '
    'by LogLib. Server transfer requests are 16 MiB; browser chunks are 4 MiB. ManageLogCache previews/deletes exact '
    'owned saved data and reports an incomplete Ferry listing as incomplete, never as empty. Saved snapshots belong to '
    'this server and IIS site; lazy cleanup never deletes another server\'s snapshots. Age, existence and ownership '
    'are always read from Ferry; a saved copy without Ferry timestamps is unavailable (`TIMESTAMP_UNAVAILABLE`) and '
    'never deleted automatically. PurgeLogCache (Security Manager) previews or removes the caller\'s own expired '
    'snapshots that lazy cleanup cannot remove, including copies another server saved for that caller. '
    'DownloadOpenedLog returns saved source chunks without exposing private locations; '
    'ResolveLogDownload remains a current-source descriptor.',
    '',
    'Pinned detail/nearby/download calls require an expected file content SHA256; '
    'detail also requires ordinal and RecordHash. GetServerLogRecord may return current-file detail after a whole-file '
    'change only when that exact ordinal and complete parsed-record hash still match. It discloses the change; '
    'the caller must keep its original search snapshot. Nearby records, pinned paging and downloads retain strict '
    'whole-file identity. Refresh accepts current bytes deliberately. Watch does not replace the caller selection and '
    'proves append using the old-length current-byte prefix hash. Caller baseline record counts are not trusted.',
    '',
    'Recorded units: server dur is milliseconds; rendering times are milliseconds and report sizes KB; '
    'other native runtime units remain native/unknown. Source API metadata is not a promise that every future row/file '
    'is accessible.',
    '',
]
api = '\n'.join(lines)
module = (
    'export const contract = '
    + json.dumps(contract, separators=(',', ':'))
    + ';\n'
    + '''// Validate the published wire schema without losing numeric text.
export function validateRows(schemaId, rows) {
  const columns = contract.tables[schemaId];
  if (!columns || !Array.isArray(rows)) throw new Error('Unknown schema or invalid row collection');
  const names = new Set(columns.map(column => column.name));
  for (const row of rows) {
    if (!row || Array.isArray(row) || Object.keys(row).length !== names.size || Object.keys(row).some(name => !names.has(name))) throw new Error('Unexpected row fields');
    for (const column of columns) {
      const value = row[column.name];
      if (value == null) { if (!column.nullable) throw new Error('Required value: ' + column.name); continue; }
      let valid = false;
      switch (column.type) {
        case 'System.String': valid = typeof value === 'string'; break;
        case 'System.Boolean': valid = typeof value === 'boolean'; break;
        case 'System.Int32': valid = Number.isInteger(value) && value >= -2147483648 && value <= 2147483647; break;
        case 'System.Int64': valid = Number.isSafeInteger(value); break;
        case 'System.Decimal': valid = typeof value === 'string' && /^[+-]?[0-9]+(?:\\.[0-9]+)?$/.test(value); break;
        case 'System.DateTime': valid = typeof value === 'string' && value.length <= 64; break;
        case 'System.Guid': valid = typeof value === 'string' && /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(value); break;
      }
      if (!valid) throw new Error('Invalid wire value: ' + column.name);
    }
  }
  return rows;
}
export function remoteFunction(id) {
  const functionContract = contract.functions.find(value => value.id === id);
  if (!functionContract || id === 'GetParser') throw new Error('Function is unavailable through a remote data bridge');
  return functionContract;
}
'''
)
outputs = {ROOT.parent / 'docs/LOGLIB-API.md': api, ROOT / 'contracts/client-validation.mjs': module}
if '--check' in sys.argv[1:]:
    stale = [
        str(p.relative_to(ROOT.parent)).replace('\\', '/')
        for p, text in outputs.items()
        if not p.exists() or p.read_bytes().replace(b'\r\n', b'\n') != text.encode('utf-8')
    ]
    if stale:
        raise SystemExit('Generated references are stale; run LogLib/contracts/emit_reference.py: ' + ', '.join(stale))
    print('Generated references match a fresh generation')
else:
    for p, text in outputs.items():
        p.write_text(text, encoding='utf-8', newline='\n')
    print('Generated complete API/schema reference and reusable wire validators')
