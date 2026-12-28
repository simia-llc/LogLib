"""Build-path guard for LogLib lane packages.

A lane package (.efxj) is JSON holding the Functions' C# code. If a build path reached it (a
fragment read through a link outside the repository, a generated comment, a target value), the
receiving server and everyone who exports the library would see the builder's drive layout,
account name and private folder names.

Two layers, as in tools/machine-path-guard.mjs:
1. Prevention at the source: every file the package is built from must resolve inside LogLib/
   (assert_inside), so a fragment cannot be read through a link from elsewhere.
2. A search of the staged output for this machine's actual strings. The search itself is the
   shared guard, run through its command line: one set of matching rules (folders and their 8.3
   short forms, the account name, every escape and base64 form) for every build in this
   repository, so they cannot drift. Node already runs the release scan. A port to Python
   would duplicate the rules and their tests. The strings are read from the environment at
   build time by that guard and never stored. The release scan (tools/release-scan.mjs) then
   checks the same files for owner names and trademark wording.

Before searching, the package is decoded (decoded_view): every JSON string value, JSON held
inside a string (each Function Body is a JSON document holding Code and Usings), base64 values
and gzip, zlib or ZIP data inside them are unpacked into a text view that is searched beside
the raw bytes. Outputs are written to a temporary folder next to the destination and moved into
place only when the search finds nothing; a refused build removes the temporary folder and
leaves existing packages byte-identical.
"""
import base64, binascii, gzip, io, json, os, shutil, subprocess, tempfile, zipfile, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = Path(os.environ.get('LOG_MACHINE_PATH_GUARD') or ROOT.parent / 'tools' / 'machine-path-guard.mjs')


class MachinePathError(Exception):
    """The staged output carries a build-machine string; nothing was moved into place."""


def assert_inside(paths, root=ROOT):
    """Prevention: every input resolves inside root (no link to a folder elsewhere)."""
    base = Path(root).resolve()
    outside = []
    for path in paths:
        try:
            Path(path).resolve().relative_to(base)
        except ValueError:
            outside.append(Path(path).name)
    if outside:
        raise MachinePathError('Build inputs resolve outside LogLib/: ' + ', '.join(outside))


def _unpack(data):
    """Texts inside bytes that are compressed or archived; [] when they are neither."""
    out = []
    try:
        if data[:2] == b'\x1f\x8b':
            out.append(gzip.decompress(data))
        elif data[:2] in (b'\x78\x01', b'\x78\x5e', b'\x78\x9c', b'\x78\xda'):
            out.append(zlib.decompress(data))
        elif data[:4] == b'PK\x03\x04':
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                out.extend(archive.read(name) for name in archive.namelist())
    except (OSError, EOFError, zlib.error, zipfile.BadZipFile):
        return []
    return out


def _texts(value):
    """Every text a JSON value holds, with nested JSON, base64 and compression unpacked. Each
    base64 step yields shorter data and each JSON step a smaller value; decompression can grow
    the data but strips one layer of a finite input, so the recursion ends without a depth cap
    (Python's recursion limit stops a pathological input with an error, which fails the build)."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield str(key)
            yield from _texts(item)
    elif isinstance(value, list):
        for item in value:
            yield from _texts(item)
    elif isinstance(value, str):
        yield value
        stripped = value.strip()
        if stripped[:1] in ('{', '['):
            try:
                yield from _texts(json.loads(stripped))
            except ValueError:
                pass
        compact = ''.join(stripped.split())
        if len(compact) >= 16 and len(compact) % 4 == 0:
            try:
                raw = base64.b64decode(compact, validate=True)
            except (binascii.Error, ValueError):
                raw = None
            if raw is not None:
                for data in [raw, *_unpack(raw)]:
                    text = data.decode('utf-8', 'replace')
                    yield from _texts(text)


def decoded_view(payload):
    """A searchable text view of a package: every string inside it, decoded."""
    try:
        document = json.loads(payload.decode('utf-8-sig'))
    except ValueError:
        return payload.decode('utf-8', 'replace')
    return '\n'.join(_texts(document))


def _answer(result):
    """The guard's findings from its exit code and output. Only a valid answer passes: exit 0
    with a JSON object whose findings array is empty, or exit 3 with a non-empty array of
    {file, rule}. Anything else (no output, invalid JSON, a missing array, an exit code and
    array that disagree, another exit code) stops the build."""
    if result.returncode not in (0, 3):
        raise MachinePathError('The build-path guard did not run (exit ' + str(result.returncode) + ').')
    lines = [line for line in (result.stdout or '').splitlines() if line.strip()]
    if not lines:
        raise MachinePathError('The build-path guard gave no answer (exit ' + str(result.returncode) + ', no output).')
    try:
        answer = json.loads(lines[-1])
    except ValueError:
        raise MachinePathError('The build-path guard gave an answer that is not JSON.') from None
    findings = answer.get('findings') if isinstance(answer, dict) else None
    if not isinstance(findings, list) or not all(isinstance(f, dict) and isinstance(f.get('file'), str) and isinstance(f.get('rule'), str) for f in findings):
        raise MachinePathError('The build-path guard gave an answer without a valid findings array.')
    if (result.returncode == 3) != bool(findings):
        raise MachinePathError('The build-path guard exit code and its findings disagree.')
    return [(Path(f['file']).name, f['rule']) for f in findings]


def scan(paths, node=None, guard=None):
    """Runs a scanner (by default the build-path guard) over the files; returns
    [(file name, rule)]. Fails closed. The scanner
    script and every scanned file are resolved to their real paths first, so a folder link or
    junction on the way cannot change what runs or what is read."""
    node = node or os.environ.get('LOG_NODE') or shutil.which('node')
    if not node:
        raise MachinePathError('The build-path guard needs Node (set LOG_NODE or put node on PATH).')
    guard = Path(guard or GUARD)
    if not guard.exists():
        raise MachinePathError('The scan script is missing: tools/' + guard.name)
    real = [str(Path(p).resolve(strict=True)) for p in paths]
    result = subprocess.run([node, str(guard.resolve(strict=True)), 'scan', *real], capture_output=True, text=True)
    return _answer(result)


def publish_staged(destination, outputs, package_name):
    """Writes outputs ({file name: bytes}) to a temporary folder beside destination, searches the
    written files and a decoded view of the package with the build-path guard and the release scan
    (tools/release-scan.mjs), then moves each into place. On a finding or any failure before the
    move, the temporary folder is removed and nothing in destination changes."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix='.staging-' + destination.name + '-', dir=destination.parent))
    try:
        written = []
        for name, data in outputs.items():
            (stage / name).write_bytes(data)
            written.append(stage / name)
        view = stage / (package_name + '.decoded.txt')
        view.write_text(decoded_view((stage / package_name).read_bytes()), encoding='utf-8', newline='\n')
        findings = scan([*written, view])
        findings += scan([*written, view], guard=ROOT.parent / 'tools/release-scan.mjs')
        if findings:
            raise MachinePathError('Built output carries build-machine paths or names: ' + ', '.join(sorted({f'{name} ({rule})' for name, rule in findings})) + '. Nothing was moved into place.')
        destination.mkdir(parents=True, exist_ok=True)
        for name in outputs:
            os.replace(stage / name, destination / name)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
