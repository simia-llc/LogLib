// A deterministic ZIP writer and a strict ZIP reader, shared by the app build and the release scan.
//
// ZIP shape: classic ZIP (no ZIP64), entries sorted by code unit, UTF-8 names
// (flag 0x0800), no extra fields, no comments, a fixed 1980-01-01 timestamp and
// DEFLATE level 6 (Node's zlib). This is the shape Inlay's package reader
// accepts: it refuses other flags, extra fields and ZIP64.
import {deflateRawSync, inflateRawSync} from 'node:zlib';

const CRC_TABLE = (() => {
  const table = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    table[n] = c >>> 0;
  }
  return table;
})();
export function crc32(bytes) {
  let c = 0xffffffff;
  for (let i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
const byCodeUnit = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
// Same rule as the package format: relative, forward slashes, no empty, dot or
// dot-dot segments, no drive letters or backslashes.
export const safePath = name => typeof name === 'string' && name.length > 0 && !name.startsWith('/') && !/[\\:\0]/.test(name) && name.split('/').every(part => part && part !== '.' && part !== '..');

// Classic ZIP limits: 32-bit sizes and offsets, 16-bit entry count.
const MAX32 = 0xffffffff, MAX16 = 0xffff;
const DOS_TIME = 0, DOS_DATE = (0 << 9) | (1 << 5) | 1; // 1980-01-01 00:00:00

export function buildZip(files, method = 8) {
  if (![0, 8].includes(method)) throw Error('Unsupported ZIP method: ' + method);
  const names = Object.keys(files).sort(byCodeUnit);
  if (names.length > MAX16) throw Error('Too many entries for a classic ZIP.');
  const locals = [], central = [];let offset = 0;
  for (const name of names) {
    if (!safePath(name)) throw Error('Unsafe ZIP entry name: ' + name);
    const data = Buffer.from(files[name]), nameBytes = Buffer.from(name, 'utf8');
    const stored = method === 8 ? deflateRawSync(data, {level: 6}) : data;
    if (data.length > MAX32 || stored.length > MAX32 || offset > MAX32) throw Error('Entry too large for a classic ZIP: ' + name);
    const crc = crc32(data);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0);local.writeUInt16LE(20, 4);local.writeUInt16LE(0x0800, 6);local.writeUInt16LE(method, 8);
    local.writeUInt16LE(DOS_TIME, 10);local.writeUInt16LE(DOS_DATE, 12);local.writeUInt32LE(crc, 14);
    local.writeUInt32LE(stored.length, 18);local.writeUInt32LE(data.length, 22);local.writeUInt16LE(nameBytes.length, 26);local.writeUInt16LE(0, 28);
    const entry = Buffer.alloc(46);
    entry.writeUInt32LE(0x02014b50, 0);entry.writeUInt16LE(20, 4);entry.writeUInt16LE(20, 6);entry.writeUInt16LE(0x0800, 8);entry.writeUInt16LE(method, 10);
    entry.writeUInt16LE(DOS_TIME, 12);entry.writeUInt16LE(DOS_DATE, 14);entry.writeUInt32LE(crc, 16);entry.writeUInt32LE(stored.length, 20);entry.writeUInt32LE(data.length, 24);
    entry.writeUInt16LE(nameBytes.length, 28);entry.writeUInt16LE(0, 30);entry.writeUInt16LE(0, 32);entry.writeUInt16LE(0, 34);entry.writeUInt16LE(0, 36);entry.writeUInt32LE(0, 38);entry.writeUInt32LE(offset, 42);
    locals.push(local, nameBytes, stored);central.push(entry, nameBytes);
    offset += local.length + nameBytes.length + stored.length;
  }
  const directory = Buffer.concat(central);
  if (offset > MAX32 || directory.length > MAX32) throw Error('Archive too large for a classic ZIP.');
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);end.writeUInt16LE(names.length, 8);end.writeUInt16LE(names.length, 10);end.writeUInt32LE(directory.length, 12);end.writeUInt32LE(offset, 16);
  return Buffer.concat([...locals, directory, end]);
}

export function readZip(input) {
  const bytes = Buffer.from(input), fail = message => {throw Error('Invalid ZIP: ' + message);};
  if (bytes.length < 22) fail('too short');
  let eocd = -1;
  for (let i = bytes.length - 22; i >= Math.max(0, bytes.length - 22 - MAX16); i--) if (bytes.readUInt32LE(i) === 0x06054b50) {eocd = i;break;}
  if (eocd < 0) fail('no end of central directory');
  const count = bytes.readUInt16LE(eocd + 10), size = bytes.readUInt32LE(eocd + 12), start = bytes.readUInt32LE(eocd + 16);
  if (count === MAX16 || size === MAX32 || start === MAX32) fail('ZIP64 is not supported');
  if (start + size > eocd) fail('central directory outside the archive');
  const files = new Map();let p = start;
  for (let i = 0; i < count; i++) {
    if (p + 46 > eocd || bytes.readUInt32LE(p) !== 0x02014b50) fail('bad central entry');
    const flags = bytes.readUInt16LE(p + 8), method = bytes.readUInt16LE(p + 10), crc = bytes.readUInt32LE(p + 16), compressed = bytes.readUInt32LE(p + 20), expanded = bytes.readUInt32LE(p + 24);
    const nl = bytes.readUInt16LE(p + 28), el = bytes.readUInt16LE(p + 30), cl = bytes.readUInt16LE(p + 32), local = bytes.readUInt32LE(p + 42);
    if (flags & 0x0001) fail('encrypted entry');
    if (![0, 8].includes(method)) fail('unsupported method ' + method);
    const name = bytes.subarray(p + 46, p + 46 + nl).toString('utf8');
    if (!safePath(name.replace(/\/$/, '')) || files.has(name)) fail('unsafe or duplicate name ' + name);
    if (bytes.readUInt32LE(local) !== 0x04034b50) fail('bad local header ' + name);
    const dataStart = local + 30 + bytes.readUInt16LE(local + 26) + bytes.readUInt16LE(local + 28);
    if (dataStart + compressed > start) fail('entry data outside the archive ' + name);
    const raw = bytes.subarray(dataStart, dataStart + compressed);
    const data = method === 8 ? inflateRawSync(raw) : Buffer.from(raw);
    if (data.length !== expanded || crc32(data) !== crc) fail('size or CRC mismatch ' + name);
    if (!name.endsWith('/')) files.set(name, new Uint8Array(data));
    p += 46 + nl + el + cl;
  }
  return files;
}
