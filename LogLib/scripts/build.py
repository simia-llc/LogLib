"""Deterministic source/native package build. Builds only from files inside LogLib/."""

import argparse, hashlib, json
from pathlib import Path
from define_contract import contract
from native import command
from build_guard import MachinePathError, assert_inside, publish_staged, scan
from local_extras import write_local_sources

ROOT = Path(__file__).resolve().parents[1]
LANES = list(json.loads((ROOT / 'contracts/native-lanes.json').read_text(encoding='utf-8')))
USINGS = '''using System;
using System.IO;
using System.Data;
using System.Linq;
using System.Text;
using System.Xml;
using System.Xml.Linq;
using System.Globalization;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text.RegularExpressions;
using System.Diagnostics;
using System.Threading;
using System.Runtime.Caching;
'''


def read(path):
    return Path(path).read_text(encoding='utf-8')


def write(path, text):
    Path(path).write_text(text, encoding='utf-8', newline='\n')


def lit(value):
    return json.dumps(value, ensure_ascii=True)


def schemas():
    lines = ['long Limit(string name)\n{\n    switch (name)\n    {']
    for key, value in contract['limits'].items():
        lines.append('        case ' + lit(key) + ': return ' + str(value) + 'L;')
    lines += [
        '        default: throw new ArgumentException("Unknown limit.");',
        '    }',
        '}',
        'string[] Polling() { return new[] { ' + ', '.join(lit(x) for x in contract['polling']) + ' }; }',
        'DataTable NewTable(string name)\n{\n    var table = new DataTable(name);\n    switch (name)\n    {',
    ]
    for name, fields in contract['tables'].items():
        lines.append('        case ' + lit(name) + ':')
        for col in fields:
            lines.append(
                '            table.Columns.Add('
                + lit(col['name'])
                + ', typeof('
                + col['type']
                + ')).AllowDBNull = '
                + str(col['nullable']).lower()
                + ';'
            )
            if col['type'] == 'System.DateTime':
                lines.append(
                    '            table.Columns['
                    + lit(col['name'])
                    + '].DateTimeMode = DataSetDateTime.'
                    + ('Utc' if col['name'].endswith('Utc') else 'Unspecified')
                    + ';'
                )
        lines.append('            break;')
    lines += [
        '        default: throw new ArgumentException("Unknown table: " + name);',
        '    }',
        '    return table;',
        '}',
        'DataSet NewSet(params string[] names)\n{\n    var data = new DataSet("LogLibData");\n'
        '    foreach (var name in names) data.Tables.Add(NewTable(name));\n    return data;\n}',
    ]
    lines += [
        'Dictionary<string, Dictionary<string, string>> NativeFilters()\n{\n'
        '    return new Dictionary<string, Dictionary<string, string>>\n    {'
    ]
    for source, fields in contract['filters'].items():
        lines.append(
            '        { '
            + lit(source)
            + ', new Dictionary<string, string> { '
            + ', '.join('{ ' + lit(f['name']) + ', ' + lit(f['type'].split('.')[-1]) + ' }' for f in fields)
            + ' } },'
        )
    lines += ['    };\n}', 'string[] NativeSearch(string source)\n{\n    switch (source)\n    {']
    for source, fields in contract['searches'].items():
        lines.append(
            '        case ' + lit(source) + ': return new string[] { ' + ', '.join(lit(x) for x in fields) + ' };'
        )
    lines += [
        '        case "change": return new[] { "LogText" };',
        '        default: return new string[0];',
        '    }',
        '}',
    ]
    return '\n'.join(lines) + '\n'


def select_target(args, parser):
    """A local build uses contracts/target.json when present, else the public example.
    A named lane takes its native identity from native-lanes.json and its receiving
    identity only from explicit arguments; nothing is inferred from target.json."""
    local = ROOT / 'contracts/target.json'
    target = json.loads(read(local if local.exists() else ROOT / 'contracts/target.example.json'))
    if args.lane:
        if not all([args.company, args.owner, args.environment_id]):
            parser.error(
                'A named lane requires --company, --owner and --environment-id; '
                'receiving identity is never inferred from a version.'
            )
        example = json.loads(read(ROOT / 'contracts/target.example.json'))
        target = dict(example)
        target.update(json.loads(read(ROOT / 'contracts/native-lanes.json'))[args.lane])
        target.update(
            lane=args.lane,
            company=args.company,
            owner=args.owner,
            environmentId=args.environment_id,
            nativeQualified=False,
        )
        target['globalId'] = args.global_id or example['globalId']
        # The example's display name and note describe the example, not this receiving library.
        target.pop('environment', None)
        target.pop('metadataEvidence', None)
    elif any([args.company, args.owner, args.environment_id, args.global_id]):
        parser.error('Identity overrides require an explicit --lane.')
    if args.revision < 1:
        parser.error('Native revision must be positive')
    # Always recorded, so a build with or without --revision 1 is byte-identical.
    target['revision'] = args.revision
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lane', choices=LANES)
    parser.add_argument('--company')
    parser.add_argument('--owner')
    parser.add_argument('--environment-id')
    parser.add_argument(
        '--global-id', help='Receiving library GlobalID (default: the all-zero example ID for local builds)'
    )
    parser.add_argument('--out-dir', type=Path)
    parser.add_argument(
        '--revision',
        type=int,
        default=1,
        help='Preserve the independently exported receiving native revision (default 1)',
    )
    args = parser.parse_args()
    target = select_target(args, parser)
    (ROOT / 'generated').mkdir(exist_ok=True)
    write(ROOT / 'contracts/contract.json', json.dumps(contract, indent=2) + '\n')
    return_carrier = '''var carrier = new DataSet("LogLibParser");
var parserCarrierTable = carrier.Tables.Add("Parser"); parserCarrierTable.Columns.Add("Capabilities", typeof(object));
parserCarrierTable.Rows.Add(new object[] { ((Func<TextReader, DataSet, DataSet>)ParseFile, (Func<DataSet, DataSet, DataSet>)QueryParsed, (Func<string, string, bool, DataSet>)CompareXml) });
'''
    # The build identity covers exactly the files the package is built from.
    source_files = [
        *sorted((ROOT / 'src').glob('*')),
        *(ROOT / 'scripts' / n for n in ['build.py', 'define_contract.py', 'native.py']),
        ROOT / 'contracts/native-lanes.json',
        ROOT / 'contracts/contract.json',
    ]
    # Build-path guard, prevention: the package is built only from files inside LogLib/.
    try:
        assert_inside([*source_files, ROOT / 'contracts/target.example.json'])
    except MachinePathError as error:
        raise SystemExit(str(error))
    findings = scan(source_files, guard=ROOT.parent / 'tools/release-scan.mjs')
    if findings:
        raise SystemExit('Release scan refused source: ' + str(findings))
    # Inputs are hashed as LF text so a checkout's line-ending setting cannot change the build.
    inputs = {
        str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
        for p in source_files
    }
    inputs['selected-native-target'] = hashlib.sha256(json.dumps(target, sort_keys=True).encode()).hexdigest()
    build = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
    prelude = read(ROOT / 'src/NativePrelude.csfrag')
    library = dict(
        OriginalID='LogLib',
        Description='Reusable read-only evidence investigation library ' + contract['libraryVersion'],
        GlobalID=target['globalId'],
        EpicorVersion=target['epicorVersion'],
        Revision=target['revision'],
        Published=False,
        Private=False,
        Disabled=False,
        Mode=0,
        AllowCustomCodeWidgets=False,
        AllowCustomCodeFunctions=True,
        DirectDBAccess=1,
        OwnedByCompany=target['company'],
        Owner=target['owner'],
        SharedWithGroup='',
        Functions=[],
        LibraryReferences=[],
        LibraryMappings=[dict(Company=target['company'], Allowed=True)],
    )

    def signature(params, response):
        result = []
        for i, p in enumerate(params, 1):
            # Native export framing for a generic DataSet parameter has no DataTypeInfo.
            result.append(
                dict(
                    Response=response,
                    ParameterID=i,
                    ArgumentName=p['name'],
                    Order=i,
                    DataType=p['type'],
                    Optional=False,
                    Description='',
                )
            )
        return result

    native_dir = ROOT / 'generated/native'
    native_dir.mkdir(exist_ok=True)
    storage_functions = [
        'Parser',
        'Query',
        'Cache',
        'Ferry',
        'Expansion',
        'SearchParser',
        'Storage',
        'StorageOperations',
    ]
    for f in contract['functions']:
        name = f['id']
        required = ['Common', 'NativeValidation']
        if name == 'GetParser':
            required = ['Common', 'Parser', 'Query']
        elif name in [
            'InvestigateServerLogs',
            'GetServerLogRecord',
            'GetSurroundingRecords',
            'CheckServerLog',
            'ResolveLogDownload',
        ]:
            required += storage_functions + ['Server']
        elif name in ['ManageLogCache', 'DownloadOpenedLog', 'PurgeLogCache']:
            required += storage_functions
        elif name == 'CompareRecords':
            required += ['Parser']
        elif name in ['ListLogFiles', 'CheckSourceAccess']:
            required += ['Ferry']
        elif name == 'GetTaskParameters':
            required += ['Parameters']
        elif name in [
            'ListPostingLogs',
            'GetPostingNode',
            'SearchPostingLog',
            'ListEventChannels',
            'QueryWindowsEvents',
        ]:
            required += ['FerryEvidence']
        native_core = schemas() + '\n'.join(read(ROOT / 'src' / f'{part}.csfrag') for part in required)
        if name == 'GetParser':
            body = native_core + return_carrier + 'oParser = carrier; oContractVersion = 1;'
        else:
            action = command(name, target, build)
            body = (
                'oData = new DataSet("LogLibData"); oErrorData = new DataSet("LogLibErrors"); oSuccess = false; '
                'oPartial = false; oMessage = ""; oErrorCode = "";\n'
                + native_core
                + prelude
                + '\noErrorData.Tables.Add(NewTable("ErrorData"));\ntry\n{\n'
            )
            if name != 'GetContract':
                body += (
                    'if (!Authorized()) throw Failure("ACCESS_DENIED","Evidence access requires Security Manager '
                    'or existing LogView membership.");\n'
                )
            body += (
                action
                + '\nif(oData.Tables.Contains("ErrorData")) { foreach(DataRow row in oData.Tables["ErrorData"].Rows) '
                'oErrorData.Tables["ErrorData"].ImportRow(row); oData.Tables.Remove("ErrorData"); }\n'
                'if(EncodedSize(oData)+EncodedSize(oErrorData)+2048>Limit("MaxResponseBytes"))throw '
                'Failure("LIMIT_REACHED","Combined response envelope exceeds the byte budget."); oSuccess = true;\n'
            )
            body += (
                'if (oData.Tables.Contains("Coverage")) oPartial = oData.Tables["Coverage"].AsEnumerable().Any(x '
                '=> !x.IsNull("Complete") && !(bool)x["Complete"]);\n'
            )
            body += (
                'if (oData.Tables.Contains("Comparison")) oPartial = '
                '!(bool)oData.Tables["Comparison"].Rows[0]["Complete"];\n'
                'oMessage = oPartial ? "Usable incomplete evidence; '
                'inspect Coverage." : "Complete requested result.";\n}\ncatch(Exception error)\n{\n'
            )
            body += (
                'oData = new DataSet("LogLibData"); oSuccess=false; oPartial=false; '
                'oErrorCode=Convert.ToString(error.Data["LogLib.Code"]); '
                'if(oErrorCode.Length==0) oErrorCode=error is UnauthorizedAccessException ? "ACCESS_DENIED" : '
                '"SOURCE_FAILURE"; oMessage=error.Data.Contains("LogLib.Code")?error.Message:"Native source '
                'failed; consult authorized server diagnostics.";\n'
            )
            body += (
                'if(error.Data["LogLib.Errors"] is DataTable && '
                '((DataTable)error.Data["LogLib.Errors"]).Rows.Count>0) { foreach(DataRow row in '
                '((DataTable)error.Data["LogLib.Errors"]).Rows) oErrorData.Tables[0].ImportRow(row); '
                '} else oErrorData.Tables[0].Rows.Add(DBNull.Value,"Function",oErrorCode,error.Data["LogLib.ProviderCode"]??DBNull.Value,oMessage,'
                'Flag(error,"LogLib.Retryable"),Flag(error,"LogLib.Uncertain"),'
                'error.Data["LogLib.CleanupCode"]??DBNull.Value,error.Data["LogLib.SnapshotId"]??DBNull.Value);\n'
                'AddProviderErrors(oErrorData,error.Data["LogLib.ProviderErrors"]);\n}\n'
                'AddProviderErrors(oErrorData,ferryProviderErrors);\n'
            )
        # Canonical LF prevents Windows text translation from doubling embedded
        # CRLF fragments and keeps the generated source identical to package code.
        body = body.replace('\r\n', '\n')
        write(native_dir / f'{name}.cs', body)
        library['Functions'].append(
            dict(
                FunctionID=name,
                Description='LogLib ' + name,
                Notes=f['notes'],
                Kind=2,
                RequireTransaction=False,
                SingleRowMode=False,
                Private=False,
                Disabled=False,
                Invalid=False,
                Thumbnail=None,
                FunctionSignature=signature(f['inputs'], False) + signature(f['outputs'], True),
                Body=json.dumps(dict(Code=body, Usings=USINGS), separators=(',', ':')),
            )
        )
    # Test-harness sources: every fragment in one class, so the local tests run the same bodies.
    fragments = [
        'Common',
        'Parser',
        'Query',
        'Parameters',
        'Cache',
        'Ferry',
        'Expansion',
        'SearchParser',
        'Storage',
        'StorageOperations',
        'Server',
        'NativeValidation',
    ]
    core = schemas() + '\n'.join(read(ROOT / 'src' / f'{name}.csfrag') for name in fragments)
    write_local_sources(core, return_carrier, USINGS, contract, native_dir)
    findings = scan([ROOT / 'generated'], guard=ROOT.parent / 'tools/release-scan.mjs')
    if findings:
        raise SystemExit('Release scan refused generated source: ' + str(findings))
    refs = {
        0: [
            'System.IO.Compression.dll',
            'System.Runtime.Caching.dll',
            'System.Xml.XDocument.dll',
            'Newtonsoft.Json.dll',
        ],
        1: ['ICE.UserFile', 'ICE.ChgLog', 'ICE.SysActivity', 'ICE.SysActivityDetail', 'ICE.SysActivityReportRender'],
        2: [
            'ICE:BO:SysActivityLog',
            'ICE:BO:SysTask',
            'ICE:BO:SysTaskLog',
            'ICE:BO:MailLog',
            'ERP:BO:CRMCall',
            'ICE:BO:SysActivityTracker',
            'ERP:BO:GlbAlert',
            'ERP:BO:AlertLog',
            'ICE:BO:ChgLog',
        ],
        3: ['Ferry'],
    }
    if target.get("reportRendering") is False:
        refs[1].remove("ICE.SysActivityReportRender")
    for kind, names in refs.items():
        for name in names:
            row = dict(ReferenceType=kind, ReferenceID=name)
            if kind == 1:
                row['Updatable'] = False
            library['LibraryReferences'].append(row)
    package = dict(
        Mode='Backup', Version=target['exportVersion'], SystemCode='ERP', LibraryId='LogLib', Library=library
    )
    release = args.out_dir or (ROOT / 'release' / 'lanes' / args.lane if args.lane else ROOT / 'release')
    payload = (json.dumps(package, ensure_ascii=False, separators=(',', ':')) + '\n').encode('utf-8-sig')
    manifest = dict(
        libraryVersion=contract['libraryVersion'],
        apiVersion=contract['apiVersion'],
        buildId=build,
        nativeQualified=False,
        inputs=inputs,
        packageSha256=hashlib.sha256(payload).hexdigest(),
        dependency='Ferry typed Dispatch; FerrySandbox, FerryWindowsEvents and FerryPostingLogs providers; '
        'no direct Silica reference',
        target=target,
    )
    # Build-path guard, search: the package, its manifest and checksum are staged, searched (with the
    # package decoded) for this machine's folders and account name, and moved into place only when
    # nothing is found. A refusal leaves the existing files byte-identical.
    outputs = {
        'LogLib.efxj': payload,
        'manifest.json': (json.dumps(manifest, indent=2) + '\n').encode('utf-8'),
        'SHA256SUMS': (hashlib.sha256(payload).hexdigest() + '  LogLib.efxj\n').encode('utf-8'),
    }
    try:
        publish_staged(release, outputs, 'LogLib.efxj')
    except MachinePathError as error:
        raise SystemExit(str(error))
    print(
        f"Generated maintained core, contract, and {len(contract['functions'])}-function native candidate "
        f"{manifest['packageSha256']}"
    )


if __name__ == '__main__':
    main()
