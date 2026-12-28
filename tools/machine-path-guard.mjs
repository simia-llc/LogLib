// Build guard: the built output must not carry paths or names from the machine that built it.
//
// A bundler can name a module by its absolute path (for example through a node_modules link
// that points outside the project), and a receipt or message can quote a folder. Either would
// publish the builder's drive layout, account name and private folder names.
//
// Two layers, following Inlay's scripts/machine-path-guard.mjs:
// 1. Prevention at the source: a bundling build runs with a fixed working folder and keeps
//    symlinked paths, writes no source maps, and checks that every bundled input is a relative
//    path inside its own folder (assertRelativeInputs). LogLib's lane build
//    (LogLib/scripts/build.py, through build_guard.py) calls this file's command line on its
//    staged, decoded packages.
// 2. A search of the built output for this machine's actual strings: the repository and worktree
//    folders, the home folder, the temporary folder, the running Node's folder and the
//    folder it shares with the checkout (see sharedRoot), the OneDrive roots, the Windows 8.3 short form of each, and the
//    account name. They are read from the environment at build time and are never stored in
//    the repository.
//
// What the search reads, for each file: the bytes as Latin-1 and as UTF-8; a copy with escapes
// decoded (%XX twice, so %255C too; \uXXXX, \u{X}, \xXX and \NNN, with any number of leading
// backslashes; &#N; and &#xN; entities; a no-break space or "\ " as a space); a copy with
// adjacent string literals joined ("C:" + "/Tools" -> "C:/Tools"); and every base64 run decoded
// at each of the four alignments. Separators may be /, \, any run of them, %5C, %2F, \u005C or
// \u002F.
//
// What it cannot catch (documented, not hidden):
// - a path assembled at run time from pieces that are not adjacent literals: array joins,
//   template literals with ${} parts, variables, string concatenation across lines with
//   comments in between, or a path.join call;
// - base64 split by line breaks or escapes, base64 of UTF-16 text, nested base64, hex dumps,
//   raw UTF-16 bytes, compressed data (callers decompress first; LogLib's build_guard.py does);
// - HTML named entities other than &nbsp; (for example &bsol;);
// - only the tail of a folder (the last few folder names without the ones above them): it can
//   name private folders but not this machine's layout;
// - account names shorter than 5 characters, and an account name anywhere except directly
//   under a profile folder (Users, home, Documents and Settings) - see machineNeedles;
// - a folder whose name contains % or " has no 8.3 lookup (cmd.exe would read them).
// There are no generic path-shape rules here: they miss encoded paths and refuse legitimate
// regexes, routes and URLs. Findings name the file and the rule only, never the matched text.
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const escape = text => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const SEP = String.raw`(?:[\\/]|%5[Cc]|%2[Ff]|\\u005[Cc]|\\u002[Ff])+`;
const SPACE = String.raw`(?: |%20|\+)`;
const segments = folder => folder.split(/[\\/]+/).filter(Boolean);
const NOT_WORD = String.raw`(?![A-Za-z0-9_])`;

// One path segment, with its 8.3 short names as alternatives.
function segmentPattern(part, aliases) {
  const forms = [part, ...(aliases.get(part.toLowerCase()) ?? [])];
  const body = forms.map(form => escape(form).replace(/ /g, SPACE));
  return body.length > 1 ? `(?:${body.join('|')})` : body[0];
}

// One folder as a pattern. A folder with three or more parts after its drive is found with or
// without the drive (so the MSYS form /q/Kit/Bench/... and a path quoted without its drive are found
// too). A folder with fewer parts (Q:\Kit\Bench, Q:\Profiles\pat) is matched with its drive
// only: two common words alone, such as Kit/Bench in an unrelated URL, are no evidence of this
// machine. A folder without a drive needs two or more parts for the same reason (/root, /app and
// /src are never searched alone). A leading boundary stops ToolKit/Bench matching Kit/Bench.
function folderPattern(folder, aliases = new Map()) {
  const parts = segments(folder);
  if (!parts.length) return null;
  let tail = parts;
  let lead = '(?<![A-Za-z0-9_])';
  if (/^[A-Za-z]:$/.test(parts[0])) {
    tail = parts.slice(1);
    const drive = escape(parts[0][0]);
    lead = tail.length >= 3
      ? `(?:(?<![A-Za-z0-9_])(?:${drive}:|/${drive})${SEP}|(?<=[\\\\/'"\`\\s]|^|%5[Cc]|%2[Ff]))`
      : `(?<![A-Za-z0-9_])(?:${drive}:|/${drive})${SEP}`;
  } else if (tail.length < 2) return null;
  if (!tail.length) return null;
  const body = tail.map(part => segmentPattern(part, aliases)).join(SEP);
  return new RegExp(lead + body + NOT_WORD, 'i');
}

function realpath(folder) {
  try {return fs.realpathSync.native(folder);} catch {return null;}
}

function mainCheckout(repo) {
  try {
    const text = fs.readFileSync(path.join(repo, '.git'), 'utf8');
    if (!text.startsWith('gitdir:')) return null;
    return path.resolve(repo, text.slice('gitdir:'.length).trim(), '..', '..', '..');
  } catch {return null;}
}

// The deepest folder that holds both the running Node and the checkout, when it has at least two
// folder names below the drive or root (so never C:\ or /home alone). A build whose runtimes and
// checkout share one tool folder names that folder's layout; it is found from the two paths
// alone, with no knowledge of any particular tool layout. A checkout elsewhere shares no such
// folder, and only the Node folder itself is searched.
export function sharedRoot(a, b) {
  if (!a || !b) return null;
  const x = segments(path.resolve(a)), y = segments(path.resolve(b));
  const same = (p, q) => process.platform === 'win32' ? p.toLowerCase() === q.toLowerCase() : p === q;
  let n = 0;
  while (n < x.length && n < y.length && same(x[n], y[n])) n++;
  const shared = x.slice(0, n);
  const below = /^[A-Za-z]:$/.test(shared[0] ?? '') ? shared.length - 1 : shared.length;
  if (below < 2) return null;
  const joined = shared.join(path.sep);
  return /^[A-Za-z]:$/.test(shared[0]) ? joined : path.sep + joined;
}

// Windows 8.3 short forms, from cmd.exe's %~sI (GetShortPathName) in one call. cmd.exe, not
// PowerShell. Only existing folders whose names cmd.exe reads literally are asked for. cmd.exe
// is taken from ComSpec, else from the Windows folder, never by a bare name (which would look in
// the current folder first). The 30-second timeout is an operating default against a hung shell.
function cmdShortPaths(folders, env = process.env) {
  const windows = env.SystemRoot || env.windir;
  const shell = env.ComSpec || (windows && path.join(windows, 'System32', 'cmd.exe'));
  if (!shell) throw Error('no cmd.exe: neither ComSpec nor SystemRoot is set');
  const list = folders.map(folder => `"${folder}"`).join(' ');
  const out = execFileSync(shell, ['/d', '/s', '/c', `"for %I in (${list}) do @echo %~sI"`], {encoding: 'utf8', windowsVerbatimArguments: true, windowsHide: true, timeout: 30000});
  return out.split(/\r?\n/).map(line => line.trim()).filter(Boolean);
}

// [long, short] pairs for the folders that have a different short form; [] when the lookup
// succeeded and no folder has one, and on other systems (no short names). On Windows a lookup
// that cannot complete (cmd.exe missing or failing, a timeout, an answer count that differs, an
// empty answer) throws SHORT_NAMES_UNAVAILABLE: the build stops rather than search without
// short names. run() is replaceable for tests.
export function shortForms(folders, {platform = process.platform, run = cmdShortPaths} = {}) {
  if (platform !== 'win32') return [];
  const asked = [...new Set(folders)].filter(folder => folder && !/[%"]/.test(folder) && fs.existsSync(folder));
  if (!asked.length) return [];
  const unavailable = why => Object.assign(Error('The 8.3 short-name lookup could not complete (' + why + '); the build stops rather than search without short names.'), {code: 'SHORT_NAMES_UNAVAILABLE'});
  let answers;
  try {answers = run(asked);} catch (error) {throw unavailable(error.code || 'cmd.exe failed');}
  if (!Array.isArray(answers) || answers.length !== asked.length) throw unavailable('expected ' + asked.length + ' answers, got ' + (Array.isArray(answers) ? answers.length : 'none'));
  if (answers.some(short => !short)) throw unavailable('an empty answer');
  return asked.map((folder, i) => [folder, answers[i]]).filter(([long, short]) => short.toLowerCase() !== long.toLowerCase());
}

// Segment aliases from [long, short] pairs: each long segment name maps to its short names.
function aliasMap(pairs = []) {
  const map = new Map();
  for (const [long, short] of pairs) {
    const a = segments(long), b = segments(short);
    if (a.length !== b.length) continue;
    a.forEach((part, i) => {
      if (part.toLowerCase() === b[i].toLowerCase()) return;
      const key = part.toLowerCase();
      if (!map.has(key)) map.set(key, new Set());
      map.get(key).add(b[i]);
    });
  }
  return map;
}

// The checkout that holds folder: the nearest folder upward with a .git entry, else folder itself.
function checkoutRoot(folder) {
  for (let dir = path.resolve(folder); path.dirname(dir) !== dir; dir = path.dirname(dir))
    if (fs.existsSync(path.join(dir, '.git'))) return dir;
  return path.resolve(folder);
}

// This machine's folders, their short forms and the account name, from the environment.
// root is the folder being built (the repository root or a project folder inside it).
export function machineStrings(root, env = process.env) {
  const repo = checkoutRoot(root);
  const folders = [root, repo, mainCheckout(repo), os.homedir(), os.tmpdir(), env.USERPROFILE, env.HOME,
    path.dirname(process.execPath), sharedRoot(path.dirname(process.execPath), repo),
    env.OneDrive, env.OneDriveCommercial, env.OneDriveConsumer];
  const all = new Set();
  for (const folder of folders) if (folder) for (const form of [folder, realpath(folder)]) if (form) all.add(form);
  let user = '';
  try {user = os.userInfo().username ?? '';} catch {}
  const users = new Set([user, env.USERNAME, env.USER].filter(Boolean));
  return {folders: [...all], users: [...users], aliases: shortForms([...all])};
}

// Account names are searched only directly under a profile folder (Users\<name>,
// /home/<name>, Documents and Settings\<name>), on any drive or none: that is where an account
// name identifies this machine. Outside a profile path, an account label such as admin or build
// can be ordinary text ("Ask your administrator", a credit line). Names shorter
// than 5 characters are not searched: in that position they still match common folders (/home/node,
// /home/user, Users\test); the folders searched above contain them anyway. The short (8.3)
// form of a long account folder is searched the same way.
const PROFILE_PARENT = String.raw`(?<![A-Za-z0-9_])(?:Users|home|Documents${SPACE}and${SPACE}Settings)${SEP}`;
export const MIN_ACCOUNT_LENGTH = 5;
export function machineNeedles({folders = [], users = [], aliases = []} = {}) {
  const map = aliasMap(aliases);
  const needles = [];
  for (const folder of folders) {
    const regex = folderPattern(folder, map);
    if (regex) needles.push({rule: 'build-machine-folder', regex});
  }
  for (const user of users) if (user.length >= MIN_ACCOUNT_LENGTH)
    needles.push({rule: 'build-machine-user', regex: new RegExp(PROFILE_PARENT + segmentPattern(user, map) + NOT_WORD, 'i')});
  return needles;
}

// Escapes decoded, so an encoded letter or separator inside a folder name is read as itself.
function code(n) {
  try {return n > 0 && n <= 0x10ffff ? String.fromCodePoint(n) : '';} catch {return '';}
}
export function unescapeText(text) {
  let out = text;
  for (let pass = 0; pass < 2; pass++) out = out.replace(/%([0-9A-Fa-f]{2})/g, (m, h) => String.fromCharCode(parseInt(h, 16)));
  return out
    .replace(/\\+u\{([0-9A-Fa-f]{1,6})\}/g, (m, h) => code(parseInt(h, 16)))
    .replace(/\\+u([0-9A-Fa-f]{4})/g, (m, h) => code(parseInt(h, 16)))
    .replace(/\\+x([0-9A-Fa-f]{2})/g, (m, h) => code(parseInt(h, 16)))
    .replace(/\\+([0-3][0-7]{2})/g, (m, o) => code(parseInt(o, 8)))
    .replace(/&#x([0-9A-Fa-f]{1,6});?/g, (m, h) => code(parseInt(h, 16)))
    .replace(/&#([0-9]{1,7});?/g, (m, d) => code(parseInt(d, 10)))
    .replace(/&nbsp;|\u00a0|\\ /gi, ' ');
}

// Adjacent string literals joined: "C:" + "/Tools" and 'a' +\n 'b' become one string.
export function joinLiterals(text) {
  return text.replace(/(["'`])\s*\+\s*(["'`])/g, '');
}

// Base64 runs are decoded at each of the four alignments, so an encoded path is found even when
// the run starts mid-word. 16 characters is the shortest run that can hold a two-part folder.
const BASE64_RUN = /[A-Za-z0-9+/_-]{16,}={0,2}/g;
function texts(bytes) {
  const latin = typeof bytes === 'string' ? bytes : Buffer.from(bytes).toString('latin1');
  const base = [latin];
  try {base.push(typeof bytes === 'string' ? bytes : Buffer.from(bytes).toString('utf8'));} catch {}
  const out = [];
  for (const text of base) {
    const joined = joinLiterals(text);
    out.push(text, unescapeText(text), joined, unescapeText(joined));
  }
  for (const [run] of latin.matchAll(BASE64_RUN))
    for (let offset = 0; offset < 4; offset++) {
      const decoded = Buffer.from(run.slice(offset).replace(/-/g, '+').replace(/_/g, '/'), 'base64').toString('latin1');
      out.push(decoded, unescapeText(decoded));
    }
  return out;
}

export function machinePathFindings(name, bytes, needles) {
  const all = [name, ...texts(bytes)];
  return needles.filter(({regex}) => all.some(text => regex.test(text))).map(({rule}) => ({file: name, rule}));
}

// files: {name: bytes|string}. Throws when any file carries a machine string.
export function assertNoMachinePaths(files, needles) {
  const findings = Object.entries(files).flatMap(([name, bytes]) => machinePathFindings(name, bytes, needles));
  if (findings.length) throw Object.assign(Error('Built output carries build-machine paths or names: ' + [...new Set(findings.map(f => `${f.file} (${f.rule})`))].join(', ')), {code: 'MACHINE_PATH', findings});
}

// Prevention check: every esbuild input is a relative path inside the app folder. A name that
// merely starts with two dots (..cache/a.js) is inside; only a .. segment leaves the folder.
export function assertRelativeInputs(metafiles, appRoot) {
  const outside = [];
  for (const metafile of metafiles) {
    const inputs = new Set(Object.keys(metafile.inputs));
    for (const output of Object.values(metafile.outputs)) for (const name of Object.keys(output.inputs)) inputs.add(name);
    for (const name of inputs) {
      const relative = path.relative(appRoot, path.resolve(appRoot, name));
      const leaves = relative === '..' || relative.startsWith('..' + path.sep) || path.isAbsolute(relative);
      if (path.isAbsolute(name) || /^[A-Za-z]:/.test(name) || leaves) outside.push(name.replace(/^.*[\\/]/, '…/'));
    }
  }
  if (outside.length) throw Object.assign(Error('The bundles read files outside the app folder or by absolute path: ' + outside.join(', ')), {code: 'MACHINE_PATH'});
}

// Writes outputs ({relative path: bytes}) into a temporary folder under release/, lets scan()
// check the written files, then moves each into place. When the scan or a write fails the
// temporary folder is removed and no existing deliverable is touched.
export async function publishStaged(appRoot, outputs, scan) {
  const releaseDir = path.join(appRoot, 'release');
  await fsp.mkdir(releaseDir, {recursive: true});
  const stage = await fsp.mkdtemp(path.join(releaseDir, '.staging-'));
  try {
    for (const [name, bytes] of Object.entries(outputs)) {
      await fsp.mkdir(path.dirname(path.join(stage, name)), {recursive: true});
      await fsp.writeFile(path.join(stage, name), bytes);
    }
    const written = {};
    for (const name of Object.keys(outputs)) written[name] = await fsp.readFile(path.join(stage, name));
    await scan(written);
    for (const name of Object.keys(outputs)) {
      await fsp.mkdir(path.dirname(path.join(appRoot, name)), {recursive: true});
      await fsp.rename(path.join(stage, name), path.join(appRoot, name));
    }
  } finally {
    await fsp.rm(stage, {recursive: true, force: true});
  }
}

// Command line, for builds in other languages:
//   node tools/machine-path-guard.mjs scan <file>...
// Reads this machine's strings from the environment, scans each file, and prints
// {"findings":[{"file","rule"}]} with exit code 0 when clean and 3 when anything is found.
// Extra needles for tests come from LOG_GUARD_EXTRA_FOLDERS and LOG_GUARD_EXTRA_USERS
// (path-separated lists); they add to this machine's strings and never replace them.
// Any other failure (a short-name lookup that cannot complete, an unreadable file) exits 1 with
// a message and no findings line; callers must treat anything but a valid line as a refusal.
//
// The script is recognized as the program by its real path: Node resolves links for
// import.meta.url but keeps process.argv[1] as typed, so a start through a junction or link
// would otherwise skip this block and exit 0 with no output.
const realOf = file => {try {return fs.realpathSync.native(path.resolve(file));} catch {return path.resolve(file);}};
const samePath = (a, b) => process.platform === 'win32' ? a.toLowerCase() === b.toLowerCase() : a === b;
if (process.argv[1] && samePath(realOf(process.argv[1]), realOf(fileURLToPath(import.meta.url)))) {
  try {
    const [command, ...files] = process.argv.slice(2);
    if (command !== 'scan' || !files.length) {console.error('usage: machine-path-guard.mjs scan <file>...');process.exit(2);}
    const repo = path.resolve(path.dirname(realOf(fileURLToPath(import.meta.url))), '..');
    const strings = machineStrings(repo);
    const extra = name => (process.env[name] || '').split(path.delimiter).filter(Boolean);
    strings.folders.push(...extra('LOG_GUARD_EXTRA_FOLDERS'));strings.users.push(...extra('LOG_GUARD_EXTRA_USERS'));
    const needles = machineNeedles(strings);
    const findings = [];
    // Each file is read at its real path; the finding names the file as it was given.
    for (const file of files) findings.push(...machinePathFindings(path.basename(file), fs.readFileSync(realOf(file)), needles).map(f => ({...f, file})));
    console.log(JSON.stringify({findings}));
    process.exit(findings.length ? 3 : 0);
  } catch (error) {
    console.error('machine-path-guard: ' + (error.code === 'SHORT_NAMES_UNAVAILABLE' ? error.message : 'the scan failed (' + (error.code || 'error') + ')'));
    process.exit(1);
  }
}
