// Private lists (identifiers, owner names) live in .local/, which Git ignores. A worktree has no
// .local of its own, so the main checkout's copy is used. A copy of the source without .local
// anywhere (an exported tree) has no private lists.
import {existsSync, readFileSync, statSync} from 'node:fs';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

export const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..');

// The main checkout's folder. In an ordinary clone .git is a folder and the checkout is its own
// main checkout. In a worktree, .git is a file pointing at <main>/.git/worktrees/<name>; read it
// instead of spawning git.
export function mainCheckout(root = repoRoot) {
  const dotGit = join(root, '.git');
  if (!existsSync(dotGit)) return null;
  if (!statSync(dotGit).isFile()) return root;
  const text = readFileSync(dotGit, 'utf8');
  if (!text.startsWith('gitdir:')) return root;
  const gitdir = resolve(root, text.slice('gitdir:'.length).trim());
  return resolve(gitdir, '..', '..', '..');
}

// The .local folders to look in: this checkout's, then the main checkout's.
export function localFolders(root = repoRoot) {
  return [...new Set([root, mainCheckout(root)].filter(Boolean).map(folder => join(folder, '.local')))].filter(existsSync);
}

// Path of a private list: the override when given, else the first .local folder holding it.
export function findLocal(name, override, root = repoRoot) {
  if (override) return override;
  return localFolders(root).map(folder => join(folder, name)).find(existsSync) ?? null;
}

// Non-empty lines that do not start with #.
export const readList = file => readFileSync(file, 'utf8').split(/\r?\n/).map(line => line.trim()).filter(line => line && !line.startsWith('#'));
