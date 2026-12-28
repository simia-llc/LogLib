"""Native-specific compositions. The core source remains in src/*.csfrag."""

import json
from define_contract import contract


def lit(v):
    return json.dumps(v)


# Native pages. Rows per page stay bounded by NativeRows (see docs/LOGLIB-LIMITS.md).
# The page number has no fixed maximum: it is bounded only so that the row offset
# (page-1)*rows fits the Int32 that LINQ Skip and the native GetList paging accept.
PAGES = 'Range(iMaxRows,1,(int)Limit("NativeRows")); Range(iPage,1,Int32.MaxValue/iMaxRows+1);'


def wire(p):
    """WireEncoding for one contract column: what a JSON caller may send for its value."""
    if p['type'] == 'System.Decimal':
        return 'Native Decimal or exact invariant decimal text over JSON'
    if p['type'] == 'System.Int32':
        return 'Native integer or exact JSON Decimal/Int64 integer within declared range'
    if p['type'] == 'System.Int64':
        return 'Native integer or exact JSON Decimal integer within Int64 range'
    if p['nullable']:
        return 'Native declared type; JSON all-null nullable columns may have unknown string type'
    return 'Native declared type'


def command(fn, target, build):
    if fn == 'GetContract':
        lines = [
            'oData = NewSet("Contract", "Context", "Functions", "Parameters", "Tables", "Columns", "SourceCatalog", '
            '"SourceFilters", "Limits");',
            f'oData.Tables["Contract"].Rows.Add({lit(contract["apiVersion"])}, {lit(contract["parserVersion"])}, '
            f'{lit(contract["recordScheme"])}, "LogLib", {lit(build)}, {lit(contract["recordModelGeneration"])});',
            f'oData.Tables["Context"].Rows.Add({lit(target["environmentId"])}, Session.CompanyID, Session.UserID, '
            f'"LogLib", {lit(build)});',
        ]
        for f in contract['functions']:
            lines.append(
                f'oData.Tables["Functions"].Rows.Add({lit(f["id"])}, {lit(f["notes"])}, '
                f'{str(f["id"] == "GetParser").lower()});'
            )
            for direction in ['inputs', 'outputs']:
                for i, p in enumerate(f[direction], 1):
                    lines.append(
                        f'oData.Tables["Parameters"].Rows.Add({lit(f["id"])}, {lit(p["name"])}, {lit(direction)}, {i}, '
                        f'{lit(p["type"])});'
                    )
        for name, cols in contract['tables'].items():
            lines.append(f'oData.Tables["Tables"].Rows.Add({lit(name)}, {lit(name)}, "");')
            for i, p in enumerate(cols, 1):
                lines.append(
                    f'oData.Tables["Columns"].Rows.Add({lit(name)}, {lit(p["name"])}, {lit(p["type"])}, '
                    f'{str(p["nullable"]).lower()}, {i}, {lit(name)}, "", {lit(wire(p))});'
                )
        for alias in contract['tableAliases']:
            name = alias['table']
            schema = alias['schema']
            alias_fn = alias['function']
            lines.append(f'oData.Tables["Tables"].Rows.Add({lit(name)}, {lit(schema)}, {lit(alias_fn)});')
            for i, p in enumerate(contract['tables'][schema], 1):
                lines.append(
                    f'oData.Tables["Columns"].Rows.Add({lit(name)}, {lit(p["name"])}, {lit(p["type"])}, '
                    f'{str(p["nullable"]).lower()}, {i}, {lit(schema)}, {lit(alias_fn)}, {lit(wire(p))});'
                )
        for source, cols in contract['filters'].items():
            for p in cols:
                lines.append(
                    f'oData.Tables["SourceFilters"].Rows.Add({lit(source)}, {lit(p["name"])}, '
                    f'{lit(p["type"].split(".")[-1])}, {lit("from,to" if p["type"] == "System.DateTime" else "eq")}, '
                    f'"Native calendar time; timezone unknown");'
                )
        details = dict(tasks='task', audit='audit', email='email', calls='call', alerts='alert')
        for source in list(contract['filters']) + ['server', 'posting', 'activity', 'windows']:
            lines.append(
                f'oData.Tables["SourceCatalog"].Rows.Add({lit(source)}, {lit(details.get(source, ""))}, '
                f'{lit("Rendering ms/KB; other runtime units native/unknown" if source == "activity" else "Duration ms" if source == "server" else "Native recorded units")}, '
                f'"Explicit offsets for server/windows; native calendar elsewhere");'
            )
        for name, value in contract['limits'].items():
            lines.append(
                f'oData.Tables["Limits"].Rows.Add({lit(name)}, {value}L, '
                f'{lit("bytes" if "Bytes" in name else "milliseconds" if "Milliseconds" in name else "seconds" if name == "CacheSeconds" else "count/code units")});'
            )
        lines.append('oData.Tables["SourceCatalog"].TableName="Sources";')
        return '\n'.join(lines)
    if fn in [
        'InvestigateServerLogs',
        'GetServerLogRecord',
        'GetSurroundingRecords',
        'CheckServerLog',
        'ResolveLogDownload',
    ]:
        params = dict(
            operation=lit(fn),
            selection='iSelection',
            query='iQuery' if fn == 'InvestigateServerLogs' else 'null',
            ordinal='iOrdinal' if fn in ['GetServerLogRecord', 'GetSurroundingRecords'] else '0',
            radius='iRadius' if fn == 'GetSurroundingRecords' else '0',
            recordHash='iRecordHash' if fn == 'GetServerLogRecord' else '""',
            refresh='iRefresh' if fn == 'InvestigateServerLogs' else 'false',
            baseline='iBaseline' if fn == 'CheckServerLog' else 'null',
        )
        args = ', '.join(params.values())
        principal = lit(target['environmentId']) + ' + "\\n" + Session.CompanyID + "\\n" + Session.UserID'
        return (
            f'int storageCalls=0; var storage = FerryStorage((op,request)=>{{storageCalls++;return '
            f'InvokeFerry(op,request);}}); try {{ oData = ServerLogs({args}, {principal}, StorageFormat(), Authorized, '
            f'InvokeFerry, storage.Read, storage.Write, storage.Maintain, storage.Range); '
            f'}} finally {{ KeepPending(storage.Pending()); }} oData.Tables.Add(NewTable("RequestStats")); '
            f'oData.Tables["RequestStats"].Rows.Add(storageCalls,StorageWorkerId(),Process.GetCurrentProcess().WorkingSet64);'
            + (
                ' AddScope(oData,"server","Pinned original bytes verified through Ferry; '
                'XML parsing is not required.");'
                if fn == 'ResolveLogDownload'
                else ''
            )
        )
    if fn in ['ManageLogCache', 'DownloadOpenedLog', 'PurgeLogCache']:
        principal = lit(target['environmentId']) + ' + "\\n" + Session.CompanyID + "\\n" + Session.UserID'
        if fn == 'PurgeLogCache':
            return (
                f'var storage=FerryStorage(InvokeFerry); try {{ oData=PurgeLogCache(iDelete, {principal}, '
                f'Administrator, storage.Read, storage.Write, storage.Maintain); '
                f'}} finally {{ KeepPending(storage.Pending()); }}'
            )
        args = 'iSelection, iDelete' if fn == 'ManageLogCache' else 'iSelection, iOffset, iLength'
        extra = '' if fn == 'ManageLogCache' else ', storage.Range'
        return (
            f'var storage=FerryStorage(InvokeFerry); try {{ oData={fn}({args}, {principal}, Authorized, '
            f'storage.Read, storage.Write, storage.Maintain{extra}); }} finally {{ KeepPending(storage.Pending()); '
            f'}}'
        )
    if fn == 'CompareRecords':
        return 'oData = CompareXml(iAXml, iBXml, iIgnoreVolatile);'
    if fn == 'ListEventChannels':
        return 'oData = EvidenceWindows(true, null);'
    if fn == 'QueryWindowsEvents':
        return 'oData = EvidenceWindows(false, iQuery);'
    if fn == 'ListLogFiles':
        return '''Validate(
    iLocation,
    new Dictionary<string, string> { { "Location", "Location" } },
    new Dictionary<string, int> { { "Location", 1 } }
);
var location = Single(iLocation, "Location");
string plugin = Text(location, "Plugin"),
    folder = Text(location, "Folder"),
    path = Text(location, "Path");
Location(plugin, folder, path, false);
Range(iPageSize, 1, Int32.MaxValue);
// No length cap: the cursor is Ferry's own continuation, it grows with the path, and Ferry
// validates it. CheckText only refuses null.
CheckText(iCursor, Int32.MaxValue);
var request = FerryRequest(plugin, folder, path, "list", "", 0, 0);
var opts = request.Tables["Request"];
opts.Columns.Add("PageSize", typeof(int));
opts.Columns.Add("Recursive", typeof(bool));
opts.Columns.Add("Kind", typeof(string));
opts.Columns.Add("Cursor", typeof(string));
opts.Rows[0]["PageSize"] = iPageSize;
opts.Rows[0]["Recursive"] = false;
opts.Rows[0]["Kind"] = "file";
opts.Rows[0]["Cursor"] = iCursor;
var response = InvokeFerry("list", request);
if (!response.Success)
{
    var error = Failure(
        response.Code == "ACCESS_DENIED" ? "ACCESS_DENIED" : "SOURCE_FAILURE",
        "Ferry listing failed."
    );
    error.Data["LogLib.ProviderCode"] = response.Code;
    throw error;
}
oData = NewSet("Files", "Page", "Scope");
var files = Table(response.Data, "Files");
if (files.Rows.Count > iPageSize)
    throw Failure("INTEGRITY_FAILURE", "Ferry listing exceeded the requested page size.");
foreach (DataRow file in files.Rows)
{
    string leaf = Text(file, "FileName");
    if (!Regex.IsMatch(leaf, "^ServerLog-.*\\\\.txt$", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant))
        continue;
    string filePath = Text(file, "Location__Path");
    Location(plugin, folder, filePath, true);
    if (
        Text(file, "Location__Folder") != folder
        || (filePath.Contains('/') ? filePath.Substring(0, filePath.LastIndexOf('/')) : "") != path
    )
        throw Failure("INTEGRITY_FAILURE", "Listing returned an unexpected location.");
    oData
        .Tables["Files"]
        .Rows.Add(
            SourceId(plugin, folder, filePath),
            plugin,
            folder,
            filePath,
            leaf,
            file.IsNull("ByteLength") ? DBNull.Value : file["ByteLength"],
            file.IsNull("ModifiedAt") ? DBNull.Value : file["ModifiedAt"],
            Text(file, "ModifiedAt"),
            file.IsNull("Revision") ? DBNull.Value : file["Revision"],
            "Metadata only; not qualified read authority"
        );
}
oData
    .Tables["Page"]
    .Rows.Add(
        DBNull.Value,
        iPageSize,
        response.Cursor.Length > 0,
        response.Cursor,
        "One provider page; filtered empty pages may continue",
        false,
        true
    );
AddScope(oData, "server", "One nonrecursive directory; continuation preserves provider/options.");'''
    if fn == 'CheckSourceAccess':
        return '''// Shape check: the allowlist below decides; the length check only rejects non-members early.
CheckText(iSource, 32, true);
if (
    !new[]
    {
        "server",
        "posting",
        "change",
        "activity",
        "windows",
        "audit",
        "tasks",
        "task-messages",
        "email",
        "calls",
        "tracking",
        "alerts",
        "alert-errors"
    }.Contains(iSource)
)
    throw Failure("INVALID_REQUEST", "Unsupported source.");
oData = NewSet("AccessChecks", "Scope");
if (iSource == "server")
{
    Validate(
        iLocation,
        new Dictionary<string, string> { { "Location", "Location" } },
        new Dictionary<string, int> { { "Location", 1 } }
    );
    var loc = Single(iLocation, "Location");
    Location(Text(loc, "Plugin"), Text(loc, "Folder"), Text(loc, "Path"), false);
    var reply = InvokeFerry(
        "stat",
        FerryRequest(Text(loc, "Plugin"), Text(loc, "Folder"), Text(loc, "Path"), "stat", "", 0, 0)
    );
    oData
        .Tables["AccessChecks"]
        .Rows.Add(
            iSource,
            "ProviderMetadata",
            reply.Success ? "Unverified"
                : reply.Code == "ACCESS_DENIED" ? "Denied"
                : "Unverified",
            "Metadata prerequisite",
            DateTime.UtcNow,
            "Byte-read authority is checked in the actual operation."
        );
}
else
{
    if (iLocation == null || iLocation.Tables.Count != 0)
        throw Failure("INVALID_REQUEST", "Non-file sources require an empty location DataSet.");
    oData
        .Tables["AccessChecks"]
        .Rows.Add(
            iSource,
            "Prerequisites",
            iSource == "windows" && Environment.OSVersion.Platform != PlatformID.Win32NT ? "Unsupported" : "Unverified",
            "Role/company checked; source call still required",
            DateTime.UtcNow,
            "This check does not grant access to future records."
        );
}
AddScope(oData, iSource, "Source reads repeat authority checks.");'''
    if fn == 'QueryRecords':
        services = {
            'audit': ('Ice.Contracts.SysActivityLogSvcContract', 'SysActivityLogList', 'Audit'),
            'tasks': ('Ice.Contracts.SysTaskSvcContract', 'SysTaskList', 'Tasks'),
            'task-messages': ('Ice.Contracts.SysTaskLogSvcContract', 'SysTaskLogList', 'TaskMessages'),
            'email': ('Ice.Contracts.MailLogSvcContract', 'MailLogList', 'Email'),
            'calls': ('Erp.Contracts.CRMCallSvcContract', 'CRMCallList', 'Calls'),
            'tracking': ('Ice.Contracts.SysActivityTrackerSvcContract', 'SysActivityTrackerList', 'Tracking'),
            'alerts': ('Erp.Contracts.GlbAlertSvcContract', 'GlbAlertList', 'Alerts'),
            'alert-errors': ('Erp.Contracts.AlertLogSvcContract', 'AlertLogList', 'AlertErrors'),
        }
        lines = [
            PAGES,
            'string where = NativeWhere(iQuery,iSource,Session.CompanyID);',
            'if(iSource=="task-messages") RequireTask(InputInt(Single(iQuery,"RecordKeys"),"TaskNum"));',
            'bool more = false;',
            'switch (iSource) {',
        ]
        for source, (svc, native, projection) in services.items():
            lines.append(
                f'case {lit(source)}: CallService<{svc}>(svc => oData = '
                f'ProjectNativeScoped(Newtonsoft.Json.Linq.JToken.FromObject(svc.GetList(where,iMaxRows,iPage,out '
                f'more)),{lit(native)},{lit(projection)},iMaxRows)); break;'
            )
        lines += [
            'default: throw Failure("INVALID_REQUEST","Unsupported native source.");',
            '}',
            'if(iSource=="task-messages") foreach(DataRow row in oData.Tables["TaskMessages"].Rows) '
            'if(Convert.ToInt64(row["SysTaskNum"])!=InputInt(Single(iQuery,"RecordKeys"),"TaskNum")) throw '
            'Failure("ACCESS_DENIED","Task message parent mismatch.");',
            'AddPage(oData,iPage,iMaxRows,more,NativeOrdering(iSource));',
            'AddScope(oData,iSource,"Native BO rights apply; selected typed projection.");',
        ]
        return '\n'.join(lines)
    if fn == 'GetRecordDetails':
        specs = {
            'email': ('EmailKeys', 'Ice.Contracts.MailLogSvcContract', 'MailLog', 'Email', 'InputInt(keys,"LogNum")'),
            'audit': (
                'AuditKeys',
                'Ice.Contracts.SysActivityLogSvcContract',
                'SysActivityLog',
                'Audit',
                'InputInt(keys,"Sequence")',
            ),
            'task': (
                'TaskDetailKeys',
                'Ice.Contracts.SysTaskSvcContract',
                'SysTask',
                'Tasks',
                'InputInt(keys,"TaskNum")',
            ),
            'alert': (
                'AlertKeys',
                'Erp.Contracts.GlbAlertSvcContract',
                'GlbAlert',
                'Alerts',
                'InputInt(keys,"AlertNum")',
            ),
            'call': (
                'CallDetailKeys',
                'Erp.Contracts.CRMCallSvcContract',
                'CRMCall',
                'Calls',
                'Text(keys,"RelatedTo"),Text(keys,"Key1"),Text(keys,"Key2"),Text(keys,"Key3"),InputInt(keys,"CallNum")',
            ),
        }
        lines = ['switch(iSource) {']
        # String keys (call RelatedTo, Key1-Key3) are typed GetByID parameters, not SQL text:
        # no length cap (Int32.MaxValue); CheckText refuses null and an empty RelatedTo.
        for source, (shape, svc, table, projection, args) in specs.items():
            lines += [
                f'case {lit(source)}: {{ Validate(iKeys,new Dictionary<string,string>{{{{"Keys",{lit(shape)}}}}},new '
                f'Dictionary<string,int>{{{{"Keys",1}}}}); var keys=Single(iKeys,"Keys");',
                'foreach(DataColumn col in keys.Table.Columns) { '
                'if(col.DataType==typeof(int)||col.DataType==typeof(long)||col.DataType==typeof(decimal)) '
                'Range(InputInt(keys,col.ColumnName),col.ColumnName=="CallNum"?0:1,Int32.MaxValue); '
                'else CheckText(Text(keys,col.ColumnName),Int32.MaxValue,col.ColumnName=="RelatedTo"); }',
                f'CallService<{svc}>(svc=>oData=ProjectNativeScoped(Newtonsoft.Json.Linq.JToken.FromObject(svc.GetByID({args})),{lit(table)},{lit(projection)},100)); '
                f'break; }}',
            ]
        lines += [
            'default: throw Failure("INVALID_REQUEST","Unsupported detail source.");',
            '}',
            'AddScope(oData,iSource,"Native parent read; related payload is projected and bounded.");',
        ]
        return '\n'.join(lines)
    if fn == 'GetTaskParameters':
        return '''RequireTask(iTaskNum);
CallService<Ice.Contracts.SysTaskSvcContract>(svc =>
{
    var task = svc.GetByID(iTaskNum);
    var raw = Newtonsoft.Json.Linq.JToken.FromObject(task);
    var parameters = raw["SysTaskParam"] as Newtonsoft.Json.Linq.JArray;
    if (parameters == null)
        throw Failure("DEPENDENCY_UNAVAILABLE", "Task parameter table is unavailable.");
    var table = new DataTable("Parameters");
    foreach (var name in new[] { "ParamName", "ParamLabel", "ParamDataType", "ParamCharacter", "ParamToken" })
        table.Columns.Add(name, typeof(string));
    table.Columns.Add("ParamLogical", typeof(bool));
    table.Columns.Add("ParamInteger", typeof(int));
    table.Columns.Add("ParamLong", typeof(long));
    table.Columns.Add("ParamDecimal", typeof(decimal));
    table.Columns.Add("ParamDate", typeof(DateTime));
    table.Columns["ParamDate"].DateTimeMode = DataSetDateTime.Unspecified;
    foreach (Newtonsoft.Json.Linq.JObject item in parameters)
    {
        if ((long?)item["SysTaskNum"] != iTaskNum)
            throw Failure("ACCESS_DENIED", "Task parameter parent mismatch.");
        var row = table.NewRow();
        foreach (DataColumn column in table.Columns)
            row[column] =
                item[column.ColumnName] == null || item[column.ColumnName].Type == Newtonsoft.Json.Linq.JTokenType.Null
                    ? DBNull.Value
                    : item[column.ColumnName].ToObject(column.DataType);
        table.Rows.Add(row);
    }
    oData = NormalizeParameters(table);
});
AddScope(oData, "task", "Declared slots and exact numeric text preserved; native parent rights apply.");'''
    if fn == 'ListPostingLogs':
        return 'oData=EvidencePosting("headers",iPage,Guid.Empty,"0","");'
    if fn == 'GetPostingNode':
        return 'oData=EvidencePosting("node",1,iPosting,iNodeId,"");'
    if fn == 'SearchPostingLog':
        return 'oData=EvidencePosting("find",1,iPosting,iNodeId,iText);'
    if fn == 'ListChangeLogTables':
        return '''var names = Db
    .ChgLog.Where(x => x.Company == Session.CompanyID)
    .Select(x => x.TableName)
    .Distinct()
    .OrderBy(x => x)
    .ToList();
oData = NewSet("ChangeTables", "Coverage", "Scope");
foreach (var name in names)
    oData.Tables["ChangeTables"].Rows.Add(name);
oData
    .Tables["Coverage"]
    .Rows.Add(
        "change",
        "Tables",
        "Complete",
        DBNull.Value,
        0L,
        names.Count,
        names.Count,
        true,
        DBNull.Value,
        DBNull.Value,
        "Sorted distinct current-company names; every table name is returned."
    );
AddScope(oData, "change", "Read-only company table query.");'''
    if fn == 'GetRecordHistory':
        return '''// Shape check: the allowlist below decides; the length check only rejects non-members early.
CheckText(iSystem, 3, true);
// SQL Server identifiers are at most 128 characters (Microsoft, "Database identifiers").
CheckText(iTable, 128, true);
if (
    !new[] { "ICE", "ERP" }.Contains(iSystem)
    || !Regex.IsMatch(iTable, "^[A-Za-z][A-Za-z0-9_]{0,127}$")
    || iRecord == Guid.Empty
)
    throw Failure("INVALID_REQUEST", "Choose a system/table/record GUID.");
CallService<Ice.Contracts.ChgLogSvcContract>(svc =>
{
    var history = svc.GetChgLog(iSystem, iTable, iRecord);
    // The native service returns null when this record has no retained history.
    var rows =
        history == null
            ? (Newtonsoft.Json.Linq.JToken)new Newtonsoft.Json.Linq.JArray()
            : Newtonsoft.Json.Linq.JToken.FromObject(history);
    oData = ProjectNativeScoped(rows, "ChgLog", "ChgLog", 500);
});
AddScope(oData, "change", "Native exact record history authority; empty history does not prove no changes.");'''
    if fn == 'QueryChangeHistory':
        return (
            PAGES
            + '''
// Validation only: the where text is discarded. Every part of this filter (table, keys, user,
// dates, search text) goes to Entity Framework below as a parameter, so NativeWhere does not
// apply MaxSearchPatternChars to the change source.
NativeWhere(iQuery, "change", Session.CompanyID);
var q =
    iQuery.Tables.Contains("Query") && iQuery.Tables["Query"].Rows.Count == 1 ? iQuery.Tables["Query"].Rows[0] : null;
string text = Text(q, "Text"),
    table = Text(q, "Table");
var filtered = Db.ChgLog.Where(x => x.Company == Session.CompanyID);
if (iQuery.Tables.Contains("Filters"))
    foreach (DataRow filter in iQuery.Tables["Filters"].Rows)
    {
        // Each iteration captures its own value; every validated predicate remains an AND.
        if (Text(filter, "Field") == "UserID")
        {
            string user = Text(filter, "ValueText");
            filtered = filtered.Where(x => x.UserID == user);
        }
        else
        {
            DateTime boundary = DateTime.Parse(Text(filter, "ValueText"), CultureInfo.InvariantCulture);
            filtered =
                Text(filter, "Operator") == "from"
                    ? filtered.Where(x => x.DateStampedOn >= boundary)
                    : filtered.Where(x => x.DateStampedOn <= boundary);
        }
    }
var keys =
    iQuery.Tables.Contains("RecordKeys") && iQuery.Tables["RecordKeys"].Rows.Count == 1
        ? iQuery.Tables["RecordKeys"].Rows[0]
        : null;
bool keyed = keys != null;
string key1 = Text(keys, "Key1"),
    key2 = Text(keys, "Key2"),
    key3 = Text(keys, "Key3");
var rows = filtered
    .Where(x =>
        (table == "" || x.TableName == table)
        && (!keyed || (x.Key1 == key1 && x.Key2 == key2 && x.Key3 == key3))
        && (text == "" || x.LogText.Contains(text))
    )
    .OrderByDescending(x => x.SysRevID)
    .ThenBy(x => x.SysRowID)
    .Skip((iPage - 1) * iMaxRows)
    .Take(iMaxRows + 1)
    .Select(x => new
    {
        x.Company,
        x.TableName,
        x.LogText,
        x.SysRowID,
        x.Key1,
        x.UserID,
        x.ChgLogSeq,
        x.DateStampedOn,
        x.Key2,
        x.Key3,
        x.SysRevID
    })
    .ToList();
oData = ProjectNativeScoped(
    Newtonsoft.Json.Linq.JToken.FromObject(rows.Take(iMaxRows)),
    "ChgLog",
    "ChgLog",
    iMaxRows
);
AddPage(oData, iPage, iMaxRows, rows.Count > iMaxRows, "SysRevID descending; SysRowID tie key; live pages");
AddScope(oData, "change", "Company and exact parent keys; native calendar time.");'''
        )
    if fn in ['QueryActivity', 'GetActivityDetails']:
        pre = (
            PAGES + ' if(!new[]{0,1,2,3,4,6}.Contains(iType)) throw Failure("INVALID_REQUEST","Unsupported activity '
            'type.");\n'
        )
        if fn == 'QueryActivity':
            return (
                pre
                + '''// No length cap: Entity Framework sends the text as a parameter (LIKE @p ESCAPE N'~' on
// EF6). Measured on Kinetic 2024.2 (2026-11-25): 4,100 and 1,048,576 characters, and
// 1,048,576 '~', were accepted in 14-29 ms. 1 MiB is the tested range, not a limit; the
// EF Core lane (2026.100) was not measured. CheckText only refuses null.
CheckText(iText, Int32.MaxValue);
if (!new[] { "recent", "count", "runtime" }.Contains(iOrder))
    throw Failure("INVALID_REQUEST", "Unsupported activity order.");
var query = Db.SysActivity.Where(x =>
    x.Company == Session.CompanyID
    && x.ActivityType == iType
    && (iText == "" || x.ActivityID.Contains(iText) || x.Description.Contains(iText))
);
var sorted =
    iOrder == "count" ? query.OrderByDescending(x => x.ActivityCount)
    : iOrder == "runtime" ? query.OrderByDescending(x => x.MaxRunTime)
    : query.OrderByDescending(x => x.LastUpdated);
var rows = sorted
    .ThenBy(x => x.ActivitySeq)
    .Skip((iPage - 1) * iMaxRows)
    .Take(iMaxRows + 1)
    .Select(x => new
    {
        x.ActivitySeq,
        x.Company,
        x.ActivityType,
        x.ActivityID,
        x.Description,
        x.ActivityCount,
        x.CreatedOn,
        x.LastUpdated,
        x.Key1,
        x.Key2,
        x.Key3,
        x.Key4,
        x.Key5,
        x.Key6,
        x.Key7,
        x.Key8,
        x.Key9,
        x.Key10,
        x.AvgRunTime,
        x.MinRunTime,
        x.MaxRunTime,
        x.AvgRows,
        x.MinRows,
        x.MaxRows
    })
    .ToList();
oData = ProjectNativeScoped(
    Newtonsoft.Json.Linq.JToken.FromObject(rows.Take(iMaxRows)),
    "Activity",
    "Activity",
    iMaxRows
);
AddPage(oData, iPage, iMaxRows, rows.Count > iMaxRows, "ActivitySeq tie key; native live pages");
AddScope(oData, "activity", "Captured usage; runtime units retained as native/unknown.");'''
            )
        rendering = '''// Child metadata has ActivitySeq only. Prove that the sequence resolves to this one
// authorized parent before reading it.
var owners = Db
    .SysActivity.Where(x => x.ActivitySeq == iSequence)
    .Select(x => new
    {
        x.Company,
        x.ActivityType,
        x.ActivityID
    })
    .Take(2)
    .ToList();
if (
    owners.Count != 1
    || owners[0].Company != Session.CompanyID
    || owners[0].ActivityType != iType
    || owners[0].ActivityID != parent.ActivityID
)
    throw Failure("ACCESS_DENIED", "Rendering sequence has an ambiguous parent scope.");
if (iType == 6)
{
    var render = Db
        .SysActivityReportRender.Where(x => x.ActivitySeq == iSequence)
        .Take(2)
        .Select(x => new
        {
            x.ActivitySeq,
            x.AvgRenderingTime,
            x.MinRenderingTime,
            x.MaxRenderingTime,
            x.AvgReportSize,
            x.MinReportSize,
            x.MaxReportSize,
            x.SysRowID
        })
        .ToList();
    var projected = ProjectNativeScoped(
        Newtonsoft.Json.Linq.JToken.FromObject(render),
        "ReportRendering",
        "ReportRendering",
        1
    );
    foreach (DataRow row in projected.Tables["ReportRendering"].Rows)
        oData.Tables["ReportRendering"].ImportRow(row);
    foreach (DataRow row in projected.Tables["Coverage"].Rows)
        oData.Tables["Coverage"].ImportRow(row);
}
'''
        if target.get("reportRendering") is False:
            rendering = '''if (iType == 6)
    oData
        .Tables["Coverage"]
        .Rows.Add(
            "activity:" + iSequence,
            "ReportRendering",
            "Unsupported",
            DBNull.Value,
            0L,
            0,
            0,
            false,
            DBNull.Value,
            "UNSUPPORTED_CAPABILITY",
            "This native lane has no SysActivityReportRender table. Recorded activity details remain available."
        );
'''
        return (
            pre
            + '''Range(iSequence, 1, Int32.MaxValue);
var parent = Db
    .SysActivity.Where(x => x.Company == Session.CompanyID && x.ActivityType == iType && x.ActivitySeq == iSequence)
    .Select(x => new { x.ActivitySeq, x.ActivityID })
    .FirstOrDefault();
if (parent == null)
    throw Failure("ACCESS_DENIED", "Activity parent is unavailable in the current company/type.");
var details = Db
    .SysActivityDetail.Where(x =>
        x.Company == Session.CompanyID
        && x.ActivityType == iType
        && x.ActivitySeq == iSequence
        && x.ActivityID == parent.ActivityID
    )
    .OrderByDescending(x => x.CreatedOn)
    .ThenBy(x => x.SysRowID)
    .Skip((iPage - 1) * iMaxRows)
    .Take(iMaxRows + 1)
    .Select(x => new
    {
        x.ActivitySeq,
        x.CreatedOn,
        x.Company,
        x.ActivityType,
        x.ActivityID,
        x.UserID,
        x.SysRowID
    })
    .ToList();
oData = ProjectNativeScoped(
    Newtonsoft.Json.Linq.JToken.FromObject(details.Take(iMaxRows)),
    "RecordedDetails",
    "RecordedDetails",
    iMaxRows
);
oData.Tables.Add(NewTable("ReportRendering"));
'''
            + rendering
            + '''AddPage(oData, iPage, iMaxRows, details.Count > iMaxRows, "CreatedOn descending; SysRowID tie key");
AddScope(oData, "activity", "Validated company/type/ActivityID parent; rendering is ms and KB when qualified.");'''
        )
    raise ValueError('No implementation for ' + fn)
