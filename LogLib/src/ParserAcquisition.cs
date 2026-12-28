using System;
using System.Data;
using System.IO;

namespace LogLib
{
    // Consumer-facing contract only. This helper has no source-read capability.
    // Define CONSUMER when compiling this file into a consumer's own assembly: the helper is
    // then internal, so it does not become part of that assembly's public API.
#if CONSUMER
    internal static class ParserAcquisition
#else
    public static class ParserAcquisition
#endif
    {
        public static (
            Func<TextReader, DataSet, DataSet> ParseFile,
            Func<DataSet, DataSet, DataSet> QueryParsed,
            Func<string, string, bool, DataSet> CompareXml
        ) Acquire(DataSet carrier, int version)
        {
            if (version != 1 || carrier == null || carrier.Tables.Count != 1)
                throw new InvalidOperationException("Unsupported LogLib parser contract.");
            var table = carrier.Tables["Parser"];
            if (
                table == null
                || table.Columns.Count != 1
                || table.Columns[0].ColumnName != "Capabilities"
                || table.Columns[0].DataType != typeof(object)
                || table.Rows.Count != 1
                || table.Rows[0].RowState == DataRowState.Deleted
            )
                throw new InvalidOperationException("Invalid LogLib parser carrier.");
            var value = table.Rows[0][0];
            if (
                value == null
                || value.GetType()
                    != typeof(ValueTuple<
                        Func<TextReader, DataSet, DataSet>,
                        Func<DataSet, DataSet, DataSet>,
                        Func<string, string, bool, DataSet>
                    >)
            )
                throw new InvalidOperationException("Invalid LogLib parser capability type.");
            var capabilities = ((
                Func<TextReader, DataSet, DataSet>,
                Func<DataSet, DataSet, DataSet>,
                Func<string, string, bool, DataSet>
            ))value;
            if (capabilities.Item1 == null || capabilities.Item2 == null || capabilities.Item3 == null)
                throw new InvalidOperationException("Missing LogLib parser capability.");
            return capabilities;
        }
    }
}
