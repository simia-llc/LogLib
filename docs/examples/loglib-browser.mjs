// Import this into an Inlay app; it does not run or read a source automatically.
// Declare these four Function dependencies in the app manifest before use.
import {contract, validateRows} from '../../LogLib/contracts/client-validation.mjs';

const functions = ['GetContract', 'ListLogFiles', 'InvestigateServerLogs', 'GetServerLogRecord'];
export const dependencies = functions.map(id => {
  const definition = contract.functions.find(f => f.id === id);
  return {kind: 'function', library: 'LogLib', function: id, contract: definition.notes};
});

export const defaultQuery = () => ({
  Text: '', User: '', Action: '', Correlation: '', FromUtc: '', ToUtc: '',
  MinDurationMs: null, ExceptionsOnly: false, HidePolling: true,
  Category: 'errors', ExceptionType: '', Skip: 0, MaxRows: 100,
  ReferenceField: '', ReferenceValue: ''
});

// The consumer decides when to connect, list, search, refresh, and disconnect.
export async function connectLogLib(inlay) {
  const epicor = await inlay.ready();
  const installed = await inlay.application.bindings();
  const bindings = new Map(dependencies.map(d => {
    const b = installed.find(x => x.function === d.function && x.contract === d.contract);
    if (!b?.installedLibrary) throw Error(`Missing declared LogLib binding: ${d.function}`);
    return [d.function, b];
  }));
  let connected = true;
  let context;

  async function call(id, inputs) {
    if (!connected) throw Error('This reader has been disconnected.');
    const definition = contract.functions.find(f => f.id === id);
    const b = bindings.get(id);
    if (!b || Object.keys(inputs).length !== definition.inputs.length ||
        definition.inputs.some(p => !Object.hasOwn(inputs, p.name))) {
      throw Error(`Unexpected named inputs for ${id}.`);
    }
    const output = await epicor.functions.call(b.installedLibrary, b.function, inputs, {timeoutMs: 120000});
    if (!connected) throw Error('Connection changed; result discarded.');
    if (output?.oSuccess !== true) {
      throw Object.assign(Error(output?.oMessage || 'LogLib call failed.'), {
        code: output?.oErrorCode, errorData: output?.oErrorData
      });
    }
    if (context && (output.oData?.Scope ?? []).some(s =>
      s.Company !== context.Company || s.UserScope !== context.UserId)) {
      throw Error('Result scope differs from the connected context.');
    }
    // Keep the whole envelope, including partial success and per-source errors.
    return output;
  }

  const hello = await call('GetContract', {});
  const meta = hello.oData?.Contract?.[0];
  context = hello.oData?.Context?.[0];
  if (meta?.ApiVersion !== 1 || meta.ParserContract !== 1 ||
      meta.RecordIdentityScheme !== 'loglib.record.v1' ||
      !context?.EnvironmentId || !context.Company || !context.UserId) {
    throw Error('Unsupported LogLib contract or missing authenticated context.');
  }
  for (const d of dependencies) {
    const definition = contract.functions.find(f => f.id === d.function);
    const inputs = (hello.oData.Parameters ?? [])
      .filter(p => p.FunctionId === d.function && p.Direction === 'inputs')
      .sort((a, b) => a.Order - b.Order);
    if (!(hello.oData.Functions ?? []).some(f => f.FunctionId === d.function && f.Notes === d.contract) ||
        JSON.stringify(inputs.map(p => [p.Name, p.Type])) !==
        JSON.stringify(definition.inputs.map(p => [p.name, p.type]))) {
      throw Error(`Incompatible LogLib Function contract: ${d.function}`);
    }
  }

  function select(file, expectedHash) {
    const row = {SourceId: file.SourceId, Plugin: file.Plugin,
      Folder: file.Folder, Path: file.Path, ExpectedContentSha256: expectedHash};
    validateRows('Sources', [row]);
    return {Sources: [row]};
  }

  return {
    context: {...context},
    disconnect() { connected = false; },
    listPage(location, cursor = '') {
      validateRows('Location', [location]);
      return call('ListLogFiles', {iLocation: {Location: [location]}, iPageSize: 100, iCursor: cursor});
    },
    search(file, query = defaultQuery(), {expectedHash = '', refresh = false} = {}) {
      validateRows('ServerQuery', [query]);
      return call('InvestigateServerLogs', {
        iSelection: select(file, refresh ? '' : expectedHash),
        iQuery: {Query: [query]}, iRefresh: refresh
      });
    },
    detail(file, selectedRecord) {
      return call('GetServerLogRecord', {
        iSelection: select(file, selectedRecord.ContentSha256),
        iOrdinal: selectedRecord.Ordinal, iRecordHash: selectedRecord.RecordHash
      });
    }
  };
}

// Example use inside the app (not executed by this module):
// const reader = await connectLogLib(inlay);
// const page = await reader.listPage({Plugin: 'FerryFileTransfer/FerryPlugin_FileTransfer',
//   Folder: 'ServerLogs', Path: ''});
// Display page.oData.Files for the user to select. Follow Page.Cursor if needed;
// an empty filtered page can still have a continuation. Do not guess SourceId.
// const result = await reader.search(selectedFile);
// Display result.oPartial, result.oData.Coverage, result.oData.Page, and
// result.oErrorData beside result.oData.Records. Save accepted file hashes for
// pinned paging; keep them unchanged when detail returns current-file coverage.
// Wire reader.disconnect() to the host's context/disconnect lifecycle.
