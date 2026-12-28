using System.Data;
using System.Text.Json;
using LogLib;

// Runnable LOCAL harness example. No native server access or network call.
// In a native consumer, obtain the two outputs from this.EfxLib.LogLib.GetParser()
// and pass them to the same maintained ParserAcquisition.Acquire helper instead.
var parser = ParserAcquisition.Acquire(Core.GetParser(), 1);
using var schema = JsonDocument.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "contract.json")));

DataSet NewRequest(string schemaName, string tableName)
{
    var result = new DataSet();
    var table = result.Tables.Add(tableName);
    foreach (var field in schema.RootElement.GetProperty("tables").GetProperty(schemaName).EnumerateArray())
    {
        var column = table.Columns.Add(field.GetProperty("name").GetString(),
            Type.GetType(field.GetProperty("type").GetString(), throwOnError: true));
        column.AllowDBNull = field.GetProperty("nullable").GetBoolean();
    }
    return result;
}

using var options = NewRequest("ParseOptions", "ParseOptions");
options.Tables[0].Rows.Add("example", "ServerLog-example.txt", DBNull.Value);
using var query = NewRequest("ServerQuery", "Query");
var row = query.Tables[0].NewRow();
foreach (DataColumn column in query.Tables[0].Columns)
{
    if (column.DataType == typeof(string)) row[column] = "";
    else if (column.DataType == typeof(bool)) row[column] = false;
}
row["MinDurationMs"] = DBNull.Value;
row["Category"] = "all";
row["Skip"] = 0;
row["MaxRows"] = 20;
query.Tables[0].Rows.Add(row);

// The reader belongs to this consumer and is disposed here, not by ParseFile.
using var reader = new StringReader("<Trace Utc=\"2026-09-28T00:00:00Z\" usr=\"synthetic\" act=\"Example\" dur=\"0\" />");
using var parsed = parser.ParseFile(reader, options);
using var result = parser.QueryParsed(parsed, query);
if (result.Tables["Records"].Rows.Count != 1 ||
    Convert.ToDecimal(result.Tables["Records"].Rows[0]["DurationMs"]) != 0m)
    throw new InvalidOperationException("The example did not preserve its synthetic record and zero duration.");
Console.WriteLine("PASS: local parser example returned one synthetic record with zero duration.");
Console.WriteLine("Production consumers must retain ParseCoverage and result completeness alongside the records.");
