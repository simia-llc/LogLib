"""Test-harness source generator, called by build.py.

Writes generated/Core.cs and generated/NativeFunctions.cs, the sources the local
verification DLL and test host compile (LogLib.csproj, tests/). build.py calls it after
writing the native bodies; the package bytes do not depend on it."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path): return Path(path).read_text(encoding='utf-8')
def write(path, text): Path(path).write_text(text, encoding='utf-8', newline='\n')


def write_local_sources(core, return_carrier, usings, contract, native_dir):
    # Expose other maintained capabilities to the test host without adding remote endpoints.
    ferry = 'Func<string, DataSet, (DataSet, string, bool, string, string, bool, bool, string)>'
    storage = '(Func<string, DataSet> Read, Action<string, byte[], string> Write, Func<string, string, DataSet> Maintain, Func<string, long, int, DataSet> Range, Func<DataTable> Pending)'
    exposed = [
        ('Fragments', 'Func<TextReader, int, IEnumerable<Tuple<string, bool>>>', '((reader,maximum)=>ServerRecordFragments(reader,new XmlReaderSettings{ConformanceLevel=ConformanceLevel.Fragment,DtdProcessing=DtdProcessing.Prohibit,XmlResolver=null,CloseInput=false},maximum,true))'),
        ('Table', 'Func<string, DataTable>', 'NewTable'),
        ('Parameters', 'Func<DataTable, DataSet>', 'NormalizeParameters'),
        ('Cached', 'Func<string, string, string, bool, bool, Func<DataSet>, Func<bool>, Func<long>, Func<DateTime>, DataSet>', 'Cached'),
        ('ReadFile', f'Func<{ferry}, string, string, string, DataSet>', 'ReadFerry'),
        ('Filter', 'Func<DataSet, string, string, string>', 'NativeWhere'),
        ('Validate', 'Action<DataSet, Dictionary<string, string>, Dictionary<string, int>>', 'Validate'),
        ('Render', 'Func<DataSet, int, string>', 'RenderRecord'),
        ('TimedQuery', 'Func<DataSet, DataSet, Func<long>, DataSet>', 'QueryParsedTimed'),
        ('Expand', 'Func<TextReader, DataSet, Func<DataSet, bool>, long, DataSet>', '((reader,options,consume,budget)=>ExpandFile(reader,options,consume,budget))'),
        ('Visit', 'Func<DataSet, Func<DataSet, bool>, int, int, DataSet>', '((expanded, consume, first, last) => VisitExpansion(expanded, consume, first, last))'),
        ('Snapshot', 'Func<string, string, string, Func<bool>, Func<long>, Func<DateTime>, DataSet>', 'CachedSnapshot'),
        ('ReadArtifact', f'Func<{ferry}, string, string, string, long, bool, DataSet>', '((invoke,plugin,folder,path,maximum,nativeCopy)=>ReadFerryArtifact(invoke,plugin,folder,path,maximum,nativeCopy))'),
        ('FastExpand', 'Func<TextReader, DataSet, Func<DataSet, bool>, long, DataSet>', '((reader,options,consume,budget)=>ExpandFile(reader,options,consume,budget,true))'),
        ('Lease', 'Func<string, string, bool, Action>', 'StorageLease'),
        ('Storage', f'Func<{ferry}, {storage}>', '((invoke)=>FerryStorage(invoke))'),
        ('Manage', 'Func<DataSet, bool, string, Func<bool>, Func<string, DataSet>, Action<string, byte[], string>, Func<string, string, DataSet>, DataSet>', 'ManageLogCache'),
        ('Purge', 'Func<bool, string, Func<bool>, Func<string, DataSet>, Action<string, byte[], string>, Func<string, string, DataSet>, DataSet>', 'PurgeLogCache'),
        ('Sweep', 'Action<string, Func<string, DataSet>, Action<string, byte[], string>, Func<string, string, DataSet>, Action<string, Exception>>', '((principal,read,write,maintain,report)=>SweepSavedCache(principal,read,write,maintain,report))'),
        ('Worker', 'Func<string>', 'StorageWorker'),
        ('WorkerId', 'Func<string>', 'StorageWorkerId'),
        ('SearchScan', 'Func<TextReader, DataSet, Func<DataSet, bool>, DataSet>', 'ParseSearchBatched'),
    ]
    # These tests call the very same source bodies embedded into native Functions.
    test_exposure = ('public static (' + ', '.join(t + ' ' + n for n, t, _ in exposed) + ') Testing()\n{\n'
                     + core + 'return (' + ', '.join(a for _, _, a in exposed) + ');\n}\n')
    server_test = 'public static DataSet Server(string operation, DataSet selection, DataSet query, int ordinal, int radius, string recordHash, bool refresh, DataSet baseline, string principal, string generation, Func<bool> authorize, Func<string, DataSet, (DataSet, string, bool, string, string, bool, bool, string)> ferry, Func<string, DataSet> storageRead = null, Action<string, byte[], string> storageWrite = null, Func<string, string, DataSet> storageMaintain = null, Func<string, long, int, DataSet> storageRange = null)\n{\n' + core + 'return ServerLogs(operation,selection,query,ordinal,radius,recordHash,refresh,baseline,principal,generation,authorize,ferry,storageRead,storageWrite,storageMaintain,storageRange);\n}\n'
    write(ROOT / 'generated/Core.cs', '#pragma warning disable CS8321, CA1416\n' + usings + 'namespace LogLib\n{\npublic static class Core\n{\npublic static DataSet GetParser()\n{\n' + core + return_carrier + 'return carrier;\n}\n' + test_exposure + server_test + '}\n}\n')
    harness = []
    for f in contract['functions']:
        declarations = '\n'.join('public ' + p['type'] + ' ' + p['name'] + ';' for p in f['inputs'] + f['outputs'])
        body = read(native_dir / (f['id'] + '.cs'))
        harness.append('public class ' + f['id'] + ' : FunctionHost\n{\n' + declarations + '\npublic void Run()\n{\n' + body + '\n}\n}\n')
    write(ROOT / 'generated/NativeFunctions.cs', '#pragma warning disable CS8321, CA1416\n' + usings + 'namespace LogLib.NativeHarness\n{\n' + ''.join(harness) + '}\n')
