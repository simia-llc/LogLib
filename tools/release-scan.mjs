// Inspect release bytes, including archive entries and encoded native bodies.
// Rule values are reversed so the checker does not match itself.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {gunzipSync, inflateSync} from 'node:zlib';
import {readZip} from './zip.mjs';
import {unescapeText} from './machine-path-guard.mjs';
import {findLocal, localFolders, readList} from './local-list.mjs';

// Owner names and account handles are private, so they are not stored here: each line of
// .local/release-terms.txt is a plain term, matched case-insensitively (LOG_RELEASE_TERMS names
// another file). A checkout with a .local folder must have the list; a copy of the source
// without one (an exported tree) scans without owner terms.
const termsFile = findLocal('release-terms.txt', process.env.LOG_RELEASE_TERMS);
if (!termsFile && localFolders().length) throw Error('release-scan: .local/release-terms.txt is missing; the owner-name rule cannot run.');
const terms = termsFile ? readList(termsFile).map(term => term.toLowerCase()) : [];
const markNames = ['roc ipe'.replaceAll(' ', ''), 'citenik'].map(s => [...s].reverse().join('')).join('|');
const markWord = new RegExp('\\b(?:' + markNames + ')\\b', 'i');
// No trademark symbols (2026-11-24): the names are written plain, first mention "Epicor Kinetic".
// Refuses a registered or trademark sign next to either name, including entity and escape forms.
const markedName = new RegExp('\\b(?:' + markNames + ')\\s*(?:[®™]|\\\\+u00ae|\\\\+u2122)', 'i');
// Any number of backslashes: a JavaScript \' becomes \\' when that source is itself held in a JSON string.
const possessiveMark =new RegExp('\\b(?:' + markNames + ')(?:[®™])?(?:\\\\*[\u0027\u2019]s|s(?:\\\\*[\u0027\u2019])?\\b)', 'i');

// The trademark attribution line changed twice on 2026-11-24. Neither earlier sentence may ship anywhere,
// including Inlay's notices bundled into the package (Inlay d1cc1a6 carries the current line). The
// current line keeps "registered in the United States and other countries", so the first sentence is
// refused by its opening and the interim one by the clause naming the brand (both written out, reversed,
// below). Stored reversed so this file does not match itself.
const oldAttribution = new RegExp(['skramedart era citeniK dna rocipE', 'dnarb a citeniK dna'].map(s => [...s].reverse().join('')).join('|'), 'i');
function trademarkText(text) {
  return text.replace(/&(?:reg|trade|apos|rsquo|nbsp);|&#(?:x[0-9a-f]+|\d+);/gi, token => {
    const named = {reg:'®',trade:'™',apos:"'",rsquo:'’',nbsp:' '};
    if (token[1] !== '#') return named[token.slice(1,-1).toLowerCase()];
    const value = token[2].toLowerCase() === 'x' ? parseInt(token.slice(3,-1),16) : Number(token.slice(2,-1));
    return value <= 0x10ffff ? String.fromCodePoint(value) : token;
  });
}
function markInHeading(text) {
  const headings = [...text.matchAll(/<(h[1-6]|title)\b[^>]*>([\s\S]*?)<\/\1\s*>/gi)].map(m => m[2].replace(/<[^>]*>/g,''));
  headings.push(...[...text.matchAll(/^ {0,3}#{1,6}[ \t]+(.+)$/gm)].map(m=>m[1]));
  headings.push(...[...text.matchAll(/^([^\n]+)\r?\n {0,3}(?:=+|-+)[ \t]*$/gm)].map(m=>m[1]));
  return headings.some(heading=>markWord.test(heading));
}
const tone = /\b(?:owner[- ](?:accepted|decision)|maintainer\s+decision|review[- ]round|round\s+\d+|R\d+\s+(?:review|fix|finding))\b|\((?:decision|agreed),?\s*20\d\d|\bagreed on 20\d\d/i;

export function scanBytes(name, input, {comments = true} = {}) {
  const findings = [], pending = [[name, Buffer.from(input)]], seen = new Set();
  const add = (file, rule) => {if (!findings.some(f => f.file === file && f.rule === rule)) findings.push({file, rule});};
  while (pending.length) {
    const [file, bytes] = pending.pop();
    // Copy the shifted view: UTF-16 decoding requires aligned storage on some runtimes.
    const texts = [file, bytes.toString('utf8'), bytes.toString('latin1'), bytes.toString('utf16le'), Buffer.from(bytes.subarray(1)).toString('utf16le')];
    for (const text of texts) if (terms.some(term => text.toLowerCase().includes(term))) add(file, 'owner-name-or-handle');
    for (const raw of texts.slice(1)) {
      const text = trademarkText(raw);
      if (markedName.test(text)) add(file, 'trademark-symbol');
      if (possessiveMark.test(text)) add(file, 'trademark-possessive-or-plural');
      if (markInHeading(text)) add(file, 'trademark-in-heading');
      if (oldAttribution.test(text.replace(/\s+/g, ' '))) add(file, 'old-trademark-attribution');
    }
    if (comments && tone.test(bytes.toString('utf8'))) add(file, 'decision-or-review-history');
    // Inspect repeated payloads once. Names are checked before deduplication.
    const key = bytes.toString('base64');if (seen.has(key)) continue;seen.add(key);
    if (/\.zip$/i.test(file) || bytes.subarray(0, 4).equals(Buffer.from([80,75,3,4]))) {
      try {for (const [entry, data] of readZip(bytes)) pending.push([file + '!' + entry, Buffer.from(data)]);}
      catch {add(file, 'archive-unreadable');}
      continue;
    }
    if (bytes[0] === 31 && bytes[1] === 139 || bytes[0] === 120 && [1,94,156,218].includes(bytes[1])) {
      try {pending.push([file + '#compressed', bytes[0] === 31 ? gunzipSync(bytes) : inflateSync(bytes)]);}
      catch {add(file, 'compressed-payload-unreadable');}
      continue;
    }
    const text = bytes.toString('utf8').replace(/^\uFEFF/, '');
    const unescaped = unescapeText(text);
    if (unescaped !== text) pending.push([file + '#escaped', Buffer.from(unescaped)]);
    // Decode JSON strings, including the JSON document held in an EFXJ Body.
    if (/^[\s]*[\[{]/.test(text)) {
      try {
        const values = [JSON.parse(text)];
        while (values.length) {
          const value = values.pop();
          if (typeof value === 'string') pending.push([file + '#json', Buffer.from(value)]);
          else if (value && typeof value === 'object') for (const [k,v] of Object.entries(value)) {pending.push([file + '#key', Buffer.from(k)]);values.push(v);}
        }
      } catch {if (/\.(json|efxj)$/i.test(file)) add(file, 'json-unreadable');}
    }
    // Base64 tokens shrink on decoding. Scan nested encodings without a depth cap.
    for (const match of text.matchAll(/[A-Za-z0-9+/]{4,}={0,2}/g)) {
      const token = match[0];if (token.length % 4) continue;
      const decoded = Buffer.from(token, 'base64');
      if (decoded.toString('base64') !== token) continue;
      if (decoded.subarray(0,4).equals(Buffer.from([80,75,3,4])) || decoded[0] === 31 && decoded[1] === 139 || !/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffd]/.test(decoded.toString('utf8'))) pending.push([file + '#base64', decoded]);
    }
  }
  return findings;
}

export function assertReleaseFiles(files, options) {
  const findings = Object.entries(files).flatMap(([name, bytes]) => scanBytes(name, bytes, options));
  if (findings.length) throw Error('Release scan refused output: ' + findings.map(f => f.file + ' (' + f.rule + ')').join(', '));
}

export function scanPaths(paths) {
  const findings = [];
  function visit(file, label) {
    const stat = fs.lstatSync(file);
    if (stat.isSymbolicLink()) throw Error('Release scan refuses linked input: ' + label);
    if (stat.isDirectory()) for (const name of fs.readdirSync(file).sort()) visit(path.join(file,name), label + '/' + name);
    else findings.push(...scanBytes(label, fs.readFileSync(file)));
  }
  for (const file of paths) visit(file, path.basename(file));
  return findings;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);if (args[0] === 'scan') args.shift();
  if (!args.length) throw Error('Supply release files or directories to scan.');
  const findings = scanPaths(args);console.log(JSON.stringify({findings}));process.exitCode = findings.length ? 3 : 0;
}
