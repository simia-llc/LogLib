"""Maintained API and table definition. Build outputs are generated from this file only.

Reading order: type codes, Functions and their inputs, contract tables, limits, native
source filters and search fields, the assembled contract, then the native query output
tables. Dictionary order is contract order: it decides the order of contract.json,
GetContract and the generated reference.

Specs are space-separated "Name:Code" pairs. A trailing "?" marks a nullable column.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Type codes used in every spec below.
types = dict(
    S='System.String',
    I='System.Int32',
    L='System.Int64',
    B='System.Boolean',
    D='System.Data.DataSet',
    G='System.Guid',
    M='System.Decimal',
    T='System.DateTime',
    O='System.Object',
)

# Public Functions and their inputs. Outputs are the same for every Function except
# GetParser (see contract below).
functions = {
    'GetContract': '',
    'CheckSourceAccess': 'iSource:S iLocation:D',
    'ListLogFiles': 'iLocation:D iPageSize:I iCursor:S',
    'InvestigateServerLogs': 'iSelection:D iQuery:D iRefresh:B',
    'GetServerLogRecord': 'iSelection:D iOrdinal:I iRecordHash:S',
    'GetSurroundingRecords': 'iSelection:D iOrdinal:I iRadius:I',
    'CheckServerLog': 'iSelection:D iBaseline:D',
    'ResolveLogDownload': 'iSelection:D',
    'ManageLogCache': 'iSelection:D iDelete:B',
    'DownloadOpenedLog': 'iSelection:D iOffset:L iLength:I',
    'PurgeLogCache': 'iDelete:B',
    'CompareRecords': 'iAXml:S iBXml:S iIgnoreVolatile:B',
    'QueryRecords': 'iSource:S iQuery:D iPage:I iMaxRows:I',
    'GetRecordDetails': 'iSource:S iKeys:D',
    'GetTaskParameters': 'iTaskNum:I',
    'ListPostingLogs': 'iPage:I',
    'GetPostingNode': 'iPosting:G iNodeId:S',
    'SearchPostingLog': 'iPosting:G iNodeId:S iText:S',
    'ListChangeLogTables': '',
    'QueryChangeHistory': 'iQuery:D iPage:I iMaxRows:I',
    'GetRecordHistory': 'iSystem:S iTable:S iRecord:G',
    'QueryActivity': 'iType:I iText:S iOrder:S iPage:I iMaxRows:I',
    'GetActivityDetails': 'iType:I iSequence:I iPage:I iMaxRows:I',
    'ListEventChannels': '',
    'QueryWindowsEvents': 'iQuery:D',
    'GetParser': '',
}

# Contract tables: request tables, result tables and GetContract's own tables.
tables = {
    'RecordIdentity': 'Generation:S RecordHash:S',
    'RequestStats': 'StorageCalls:I Worker:S WorkingSetBytes:L',
    'SnapshotDiagnostics': 'SourceId:S Reuse:S SourceCalls:I CacheReads:I CacheWrites:I CacheReadBytes:L '
    'CacheWriteBytes:L FullFileParses:I DetailParses:I DetailCacheHits:I SourceBytes:L '
    'RetainedBytes:L AcquisitionMs:M ParseAndPackMs:M PackingMs:M DiskReadMs:M DiskWriteMs:M '
    'QueryMs:M Retention:S',
    'CacheManagement': 'SourceId:S ContentSha256:S ArtifactCount:I ByteLength:L LastUseUtc:T? Expired:B Deleted:B '
    'Status:S',
    'SnapshotChunk': 'SourceId:S ContentSha256:S FileName:S Offset:L ByteLength:L Base64:S Complete:B',
    'TaskKeys': 'TaskNum:I',
    'CallKeys': 'RelatedToFile:S Key1:S Key2:S Key3:S',
    'ChangeKeys': 'Key1:S Key2:S Key3:S',
    'EmailKeys': 'LogNum:I',
    'AuditKeys': 'Sequence:I',
    'TaskDetailKeys': 'TaskNum:I',
    'AlertKeys': 'AlertNum:I',
    'CallDetailKeys': 'RelatedTo:S Key1:S Key2:S Key3:S CallNum:I',
    'Location': 'Plugin:S Folder:S Path:S',
    'Sources': 'SourceId:S Plugin:S Folder:S Path:S ExpectedContentSha256:S',
    'ServerQuery': 'Text:S User:S Action:S Correlation:S FromUtc:S ToUtc:S MinDurationMs:M? ExceptionsOnly:B '
    'HidePolling:B Category:S ExceptionType:S Skip:I MaxRows:I ReferenceField:S ReferenceValue:S',
    'Baseline': 'Bytes:L Records:I ContentSha256:S ModifiedText:S',
    'ParseOptions': 'SourceId:S FileName:S SourceContentSha256:S?',
    'ParseLimits': 'MaxDepth:I MaxRecords:I MaxNodes:I MaxAttributes:I MaxRecordChars:I MaxDocumentChars:L',
    'NativeQuery': 'Text:S',
    'Filters': 'Field:S Operator:S ValueType:S ValueText:S',
    'ChangeQuery': 'Text:S Table:S',
    'WindowsQuery': 'Channel:S Provider:S Text:S Level:I? EventId:I? FromUtc:S ToUtc:S MaxRows:I',
    'Schema': 'FileVersion:I RecordHashScheme:S Complete:B',
    'File': 'SourceId:S FileName:S ContentSha256:S? AccountedBytes:L',
    'Records': 'SourceId:S FileName:S ContentSha256:S? RecordHash:S Kind:S TimeText:S TimeStatus:S Ordinal:I '
    'TimeUtc:T? User:S? Action:S? Correlation:S? ExceptionType:S? Message:S? DurationMs:M? '
    'MessageTruncated:B',
    'Nodes': 'Ordinal:I NodeId:I ParentNodeId:I? Order:I Kind:S Name:S LocalName:S Namespace:S Prefix:S Text:S '
    'IsEmpty:B',
    'Attributes': 'Ordinal:I NodeId:I Order:I Name:S LocalName:S Namespace:S Prefix:S Value:S',
    'Exceptions': 'Ordinal:I ExceptionId:I ParentExceptionId:I? NodeId:I Type:S? Message:S?',
    'ExceptionFrames': 'Ordinal:I ExceptionId:I Order:I Text:S Method:S? File:S? Line:I?',
    'Metrics': 'Ordinal:I NodeId:I Name:S ValueText:S NormalizedValue:M? Unit:S?',
    'ReferenceValues': 'Ordinal:I NodeId:I Field:S Value:S',
    'ParseCoverage': 'Complete:B Records:I Nodes:I Status:S Reason:S',
    'Coverage': 'SourceId:S Stage:S Status:S ContentSha256:S? Bytes:L RecordsScanned:I Matches:I Complete:B '
    'LimitReason:S? FailureCode:S? Message:S',
    'Cache': 'SourceId:S Hit:B Admitted:B AcquiredUtc:T LastAccessUtc:T? ExpiresUtc:T? Freshness:S AccountedBytes:L '
    'Reason:S',
    'Page': 'PageNumber:I? PageSize:I HasMore:B Cursor:S? Ordering:S SnapshotConsistent:B ScanComplete:B',
    'Scope': 'SourceKind:S Company:S UserScope:S Freshness:S ContentIdentityScheme:S Notes:S AcquiredUtc:T?',
    'Files': 'SourceId:S Plugin:S Folder:S Path:S FileName:S ByteLength:L? ModifiedAt:T? ModifiedText:S Revision:S? '
    'MetadataAuthority:S',
    'Detail': 'SourceId:S ContentSha256:S RecordHash:S Ordinal:I Xml:S XmlRepresentation:S Truncated:B Description:S',
    'DiagnosticNodes': 'SourceId:S Ordinal:I NodeId:I ParentNodeId:I? Order:I Kind:S Name:S LocalName:S Namespace:S '
    'Prefix:S Text:S IsEmpty:B',
    'NodeAttributes': 'SourceId:S Ordinal:I NodeId:I Order:I Name:S LocalName:S Namespace:S Prefix:S Value:S',
    'Summary': 'Matched:I Timed:I TotalMs:M? MaxMs:M? Scope:S',
    'Groups': 'Dimension:S Value:S Count:I Timed:I TotalMs:M? MaxMs:M?',
    'ErrorTypes': 'Type:S Message:S Occurrences:I Files:I FirstUtc:T? LastUtc:T?',
    'Hotspots': 'Action:S Occurrences:I Timed:I TotalMs:M? MaxMs:M?',
    'FileFacts': 'SourceId:S Scanned:I Exceptions:I Timed:I FirstUtc:T? LastUtc:T?',
    'RecordFacts': 'SourceId:S Ordinal:I BAQCount:I BPMCount:I ExceptionCount:I',
    'FileCoverageFacts': 'SourceId:S Records:I Timed:I Untimed:I WithDuration:I WithBAQ:I WithBPM:I WithException:I',
    'ExceptionTexts': 'Ordinal:I ExceptionId:I Xml:S',
    'ActivityStats': 'Action:S Count:I Timed:I TotalMs:M? MaxMs:M?',
    'LogComparison': 'SourceId:S Matched:I Timed:I TotalMs:M? MaxMs:M? Scope:S',
    'Differences': 'Path:S A:S? B:S? Change:S',
    'Comparison': 'Complete:B Truncated:B Differences:I Policy:S IgnoredAttributes:S',
    'Watch': 'SourceId:S Change:S Verification:S OldHash:S NewHash:S? Bytes:L? Records:I? AddedRecords:I? '
    'BaselineAvailable:B ModifiedText:S',
    'DownloadSource': 'SourceId:S Plugin:S Folder:S Path:S ContentSha256:S ByteLength:L FileName:S',
    'AccessChecks': 'Source:S Stage:S Status:S AccessCheckKind:S CheckedUtc:T Message:S',
    'ErrorData': 'SourceId:S? Stage:S Code:S ProviderCode:S? Message:S Retryable:B Uncertain:B CleanupCode:S? '
    'SnapshotId:S?',
    'TaskParameters': 'Parameter:S Label:S DeclaredType:S Resolution:S StorageSlot:S? ValueText:S? IsNull:B '
    'BooleanValue:B? DecimalValue:M? DateValue:T? Int64Text:S?',
    'ParameterSlots': 'Parameter:S Slot:S NativeType:S ValueText:S? IsNull:B',
    'PostingNodes': 'NodeId:S ParentNodeId:S? HasChildren:B? NodeStatus:S? Data:S? Order:I',
    'PostingLogs': 'GPostingUID:G PostDate:T? PostMode:S? Description:S?',
    'Continuation': 'FoundNodeId:S NextNodeId:S',
    'ChangeTables': 'TableName:S',
    # Native query outputs: their columns come from native_columns at the end of this file.
    # The empty entries only fix where these tables appear in contract order.
    'ChgLog': '',
    'Activity': '',
    'RecordedDetails': '',
    'ReportRendering': '',
    'Events': 'Channel:S EventRecordId:L? EventRecordIdText:S? TimeText:S? TimeUtc:T? Provider:S? EventId:I? Xml:S '
    'Message:S? MessageStatus:S',
    'Channels': 'Name:S',
    'Platform': 'Supported:B Platform:S',
    # GetContract's own tables.
    'Contract': 'ApiVersion:I ParserContract:I RecordIdentityScheme:S Library:S BuildId:S RecordModelGeneration:S',
    'Context': 'EnvironmentId:S Company:S UserId:S Library:S BuildId:S',
    'Functions': 'FunctionId:S Notes:S InProcessOnly:B',
    'Parameters': 'FunctionId:S Name:S Direction:S Order:I Type:S',
    'Tables': 'Table:S SchemaId:S FunctionId:S',
    'Columns': 'Table:S Column:S Type:S Nullable:B Order:I SchemaId:S FunctionId:S WireEncoding:S',
    'SourceCatalog': 'Source:S DetailSource:S Unit:S DateSemantics:S',
    'SourceFilters': 'Source:S Field:S Type:S Operators:S DateSemantics:S',
    'Limits': 'Name:S Value:L Unit:S',
    # More native query outputs (columns from native_columns below).
    'Audit': '',
    'Tasks': '',
    'TaskMessages': '',
    'Email': '',
    'Calls': '',
    'Tracking': '',
    'Alerts': '',
    'AlertErrors': '',
}

# Every limit is listed with what it bounds in docs/LOGLIB-LIMITS.md.
limits = dict(
    # 256 MiB is an admission policy above the tested range, not a failure point.
    # 248 MiB local and 160 MiB server tests passed; no failure point found.
    # Estimate for application server peak memory: about 2.4 times file size (local growth
    # measurement; native FileTransfer peak not measured). Reuse misses above about 78 MiB.
    # Above the cap: LIMIT_REACHED, "Metadata size exceeds acquisition budget before snapshot allocation."
    # If metadata lacks length: "File exceeds acquisition byte budget." See docs/LOGLIB-LIMITS.md.
    MaxFileBytes=268435456,  # 256 MiB original-source admission
    MaxQueryBytes=100663296,  # tunable operating default: summed acquired bytes
    WorkMilliseconds=20000,  # tunable operating default: Ferry acquisition and full-model parse budget
    MaxRows=500,  # tunable operating default: server-log result page
    MaxSkip=2147483647,  # hard: Int32 Skip in API 1
    # Tunable operating default: one Function's serialized response, error rows included. The
    # 4 MiB DownloadOpenedLog chunk (about 5.4 MiB as base64) is sized to fit under it.
    MaxResponseBytes=8388608,
    NativeRows=100,  # tunable operating default: native BO/table page rows
    # Native filter rows have no cap of their own: MaxRequestBytes bounds the request.
    # Clients treat a limit the contract omits as unbounded.
    MaxRadius=50,  # tunable operating default: nearby-record radius
    # Public full-model parser (GetParser.ParseFile). Server scans are batched and bound only by the
    # per-record limits: depth, attributes and MaxRecordChars (a larger record is skipped).
    MaxDepth=128,  # element nesting depth within a record
    MaxRecords=100000,  # full model only
    MaxNodes=1000000,  # full model only
    MaxAttributes=256,  # per element
    # Per record; server scans skip a larger record. Also the CompareRecords input bound.
    MaxRecordChars=1048576,
    MaxDocumentChars=33554432,  # full model only
    MaxParsedBytes=134217728,  # public full-model ParseFile only; server scans are batched
    # CompareRecords accepts inputs up to MaxRecordChars, the largest record LogLib opens;
    # CompareElements is the real cost bound. Measured on Kinetic 2024.2 (.NET 8, 2026-11-25):
    # 5,000 elements with 2,499 differences took 311 ms and allocated 508 MB at 1 MiB
    # (165 ms and 459 MB at 200,000 characters); one 1 MiB element took 32 ms.
    CompareElements=5000,  # tunable operating default: CompareRecords elements
    CompareDifferences=2000,  # tunable operating default: CompareRecords differences reported
    CacheEntryBytes=67108864,  # tunable operating default: memory cache, per expansion
    CachePrincipalBytes=134217728,  # tunable operating default: memory cache, per user
    CacheWorkerBytes=536870912,  # tunable operating default: memory cache, per worker
    CachePrincipalEntries=16,  # tunable operating default: memory cache entries per user
    CacheWorkerEntries=128,  # tunable operating default: memory cache entries per worker
    CleanupCandidates=32,  # tunable operating default: snapshots deleted per lazy sweep
    CacheSeconds=600,  # ten-minute sliding lifetime; messages in src/ that say "ten minutes" follow it
    # Tunable operating default: request transport budget. The single bound on request size:
    # Validate has no per-field cap, and native filter rows, values and search text have no
    # cap of their own. Named inputs keep only shape checks (allowlists, identifier rules).
    MaxRequestBytes=262144,
    # Relative paths have no cap of their own: Ferry checks path shape and the file system limits
    # root + path, which LogLib cannot see. Clients treat a limit the contract omits as unbounded.
    # Hard external constraint: QueryRecords' native text search becomes `Field LIKE '%<text>%'`
    # in GetList's literal where text, and SQL Server accepts a LIKE pattern of at most 8,000
    # bytes (4,000 Unicode characters). Measured on Kinetic 2024.2 (2026-11-25): a 3,900-character
    # search was accepted and 4,100 failed in GetList. The pattern counts the two % wildcards, and
    # each escaped [ % _ as three characters. QueryActivity and QueryChangeHistory search through
    # Entity Framework parameters instead and do not use it (1 MiB accepted on the same version).
    MaxSearchPatternChars=4000,
    # Tunable operating default: the longest wait for another request's lock or shared fill,
    # then BUSY. A stalled database must not hold a request indefinitely.
    WaitMilliseconds=60000,
    # Tunable operating default: no further file is started after 5 minutes; later files are reported
    # unsearched. Bounded at five minutes: measured stalls of 539 s and 1,192 s; the longest
    # legitimate search was 3 min 26 s.
    InvestigationMilliseconds=300000,
)

libraryVersion = '1.0.0'

# Native sources: the fields each accepts as a filter (Filters table), its text-search
# fields, and the polling actions server-log searches can hide (HidePolling).
filters = {
    'audit': 'UserID:S ActivityType:S TableName:S Key1:S LastActivityOn:T',
    'tasks': 'SysTaskNum:I TaskStatus:S SubmitUser:S StartedOn:T EdgeCorrelationID:S',
    'task-messages': 'IsError:B MsgType:S EnteredOn:T',
    'email': 'Success:B Origin:S CorrelationInfo:S UserID:S SentOn:T',
    'calls': 'OrigDcdUserID:S RelatedToFile:S Key1:S OrigDate:T',
    'tracking': 'ActivityType:I Enabled:B LogDetail:B',
    'alerts': 'Alertnum:I Active:B',
    'alert-errors': 'Alertnum:I ErrLogNum:I',
    'change': 'UserID:S DateStampedOn:T',
}
searches = {
    'audit': ['ActivityComment', 'UserID', 'Key1'],
    'tasks': ['TaskDescription', 'TaskStatus', 'SubmitUser', 'EdgeCorrelationID'],
    'email': ['Subject', 'ErrorMessage', 'CorrelationInfo', 'Origin'],
    'calls': ['CallDesc', 'OrigDcdUserID', 'Key1'],
    'tracking': ['ActivityID', 'ActivityDesc'],
    'alerts': ['Description', 'AlertText'],
    'task-messages': ['MsgText', 'MsgType'],
    'alert-errors': ['ErrorText', 'Description', 'AlertText'],
}
polling = [
    'SysMonitorSvcContract/CheckForTaskUpdatesKeepIdleTime',
    'SynergySvcContract/GetActivityFeed',
    'SysAgentSvcContract/GetByIdForTaskAgent',
]


def fields(spec):
    """Column list for a spec: name, .NET type and nullability."""
    return [
        dict(name=n, type=types[t.rstrip('?')], nullable=t.endswith('?'))
        for n, t in (v.split(':') for v in spec.split())
    ]


contract = dict(
    libraryVersion=libraryVersion,
    apiVersion=1,
    parserVersion=1,
    recordModelGeneration='server-records-v2',
    recordScheme='loglib.record.v1',
    functions=[
        dict(
            id=n,
            notes='loglib.' + n.lower() + '.v1',
            inputs=fields(s),
            outputs=fields(
                'oParser:D oContractVersion:I'
                if n == 'GetParser'
                else 'oData:D oSuccess:B oPartial:B oMessage:S oErrorCode:S oErrorData:D'
            ),
        )
        for n, s in functions.items()
    ],
    tables={n: fields(s) for n, s in tables.items()},
    limits=limits,
    filters={n: fields(s) for n, s in filters.items()},
    searches=searches,
    polling=polling,
)
# Tables that reuse another table's schema under the name one Function uses.
contract['tableAliases'] = [
    dict(function='GetContract', table='Sources', schema='SourceCatalog'),
    dict(function='InvestigateServerLogs', table='Query', schema='ServerQuery'),
    dict(function='QueryRecords', table='Query', schema='NativeQuery'),
    dict(function='QueryChangeHistory', table='Query', schema='ChangeQuery'),
    dict(function='QueryWindowsEvents', table='Query', schema='WindowsQuery'),
    dict(function='GetParser.ParseFile', table='Limits', schema='ParseLimits'),
]

# Output columns of the native Query tables: LogLib's own contract, field and .NET type in
# order. Every column is nullable; Int64 columns also get a Text twin.
native_columns = dict(
    Audit='ActivitySeq:I Company:S TableName:S Key1:S Key2:S Key3:S Key4:S Key5:S Key6:S Key7:S Key8:S Key9:S Key10:S '
    'LastActivityOn:T UserID:S ActivityType:S ActivityProject:S ActivityComment:S OrigCompany:S SysRowID:G',
    Tasks='SysTaskNum:L TaskDescription:S TaskType:S StartedOn:T EndedOn:T SubmitUser:S TaskStatus:S Company:S '
    'AgentID:S AgentSchedNum:L AgentTaskNum:I RunProcedure:S InitiatorSource:S ActivityMsg:S History:B '
    'TaskNote:S LastActivityOn:T UserPIDInfo:S ProcessID:S IsSystemTask:B SysRowID:G ProgressPercent:I '
    'EdgeCorrelationID:S HostServerID:S',
    TaskMessages='SysTaskNum:L EntryNum:I EnteredOn:T IsError:B MsgText:S SysRowID:G MsgType:S',
    Email='LogNum:L Company:S UserID:S SentOn:T MessageID:G MailerType:S Origin:S CorrelationInfo:S Success:B '
    'ErrorMessage:S Subject:S From:S To:S ToCount:I Cc:S CcCount:I Bcc:S BccCount:I ReplyTo:S ReplyToCount:I '
    'SysRowID:G',
    Calls='Company:S RelatedToFile:S Key1:S Key2:S Key3:S CallSeqNum:I CallDesc:S CallText:S SalesRepCode:S '
    'CallTypeCode:S CallContactType:S CallCustNum:I CallShipToNum:S CallConNum:I CallVendorNum:I CallPurPoint:S '
    'CallVConNum:I OrigDcdUserID:S LastDcdUserID:S OrigDate:T OrigTime:I LastDate:T LastTime:I CallQuoteNum:I '
    'CallQuoteLine:I ChangedBy:S ChangeDate:T ChangeTime:I CallEmpID:S CallBuyerID:S CallOrderNum:I '
    'CallInvoiceNum:I CallRMANum:I CallFSCallNum:I PerConID:I CallHDCaseNum:I CallTaskID:S SysRowID:G '
    'CallPerConID:I RelatedToSysRowID:G CallProjectID:S',
    Tracking='Company:S ActivityType:I ActivityID:S ActivityDesc:S Frequency:I CompanyVisibility:I '
    'RetentionDurationDays:I Enabled:B LogDetail:B ActivityRetentionDays:I SystemFlag:B SysRowID:G',
    Alerts='Company:S Alertnum:I Description:S Active:B Memo:B AlertFlag:B AlertText:S EMailAddr:S EMailCC:S '
    'EmailFromAddr:S EmailFromLabel:S SysRowID:G',
    AlertErrors='Company:S Alertnum:I ErrLogNum:I ErrorType:S Description:S EMailAddr:S EMailCC:S Sender:S SentDate:T '
    'SentTime:I AlertText:S EmailFromAddr:S EmailFromLabel:S MimeHeader:S ErrorText:S AlertDate:T '
    'AlertTime:I Plant:S SysRowID:G',
    ChgLog='Company:S Identifier:S SchemaName:S TableName:S Key1:S Key2:S Key3:S DateStampedOn:T LogText:S LogNum:I '
    'UserID:S ChgLogMethod:S ChgLogSeq:I SysRowID:G',
    Activity='ActivitySeq:L Company:S ActivityType:I ActivityID:S Key1:S Key2:S Key3:S Key4:S Key5:S Key6:S Key7:S '
    'Key8:S Key9:S Key10:S ActivityCount:L CreatedOn:T LastUpdated:T Description:S SysRowID:G AvgRunTime:I '
    'MinRunTime:I MaxRunTime:I AvgRows:I MinRows:I MaxRows:I',
    RecordedDetails='ActivitySeq:L CreatedOn:T Company:S ActivityType:I ActivityID:S UserID:S SysRowID:G',
    ReportRendering='ActivitySeq:L AvgRenderingTime:I MinRenderingTime:I MaxRenderingTime:I AvgReportSize:I '
    'MinReportSize:I MaxReportSize:I SysRowID:G',
)
for output, spec in native_columns.items():
    columns = []
    for name, code in (v.split(':') for v in spec.split()):
        columns.append(dict(name=name, type=types[code], nullable=True))
        if types[code] == 'System.Int64':
            columns.append(dict(name=name + 'Text', type='System.String', nullable=True))
    if output == 'ChgLog':
        columns += fields('SysRevID:L? SysRevIDText:S?')
    contract['tables'][output] = columns


if __name__ == '__main__':
    (ROOT / 'contracts/contract.json').write_text(json.dumps(contract, indent=2) + '\n', encoding='utf-8', newline='\n')
