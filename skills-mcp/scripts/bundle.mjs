// Bundles the served skills' SKILL.md files into src/skills.generated.json for
// the Worker, which has no file system.
//
// Only SKILL.md files are served. Each relative link in one, such as
// `references/examples.md` or `../merge/SKILL.md`, is rewritten to that file on
// GitHub at the commit being bundled. A thread keeps the SKILL.md it first
// loaded, so files read from the live server could come from a later deploy;
// a file at a commit can't change. The served skills and the files they link
// to must therefore be committed, and the commit pushed to `origin`.
//
//   SKILLS_DIR       folder of skills, relative to this package (default: ../skills)
//   SKILLS           skill folders to serve (default: draft implement merge)
//   SKILLS_REVISION  label for this build (default: the short commit)

import { execFileSync } from 'node:child_process';
import { statSync } from 'node:fs';
import { readFile, writeFile } from 'node:fs/promises';
import { join, posix, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('..', import.meta.url));
const dir = join(root, process.env.SKILLS_DIR ?? '../skills');
const name = relative(root, dir);
const served = (process.env.SKILLS ?? 'draft implement merge').split(/[\s,]+/).filter(Boolean);

function fail(message) {
  console.error(`bundle: ${message}`);
  process.exit(1);
}

function git(...args) {
  return execFileSync('git', args, { cwd: dir, encoding: 'utf8' }).trim();
}

const commit = git('rev-parse', 'HEAD');
const short = commit.slice(0, 12);
const revision = process.env.SKILLS_REVISION ?? short;

const pushed = git('branch', '--remotes', '--contains', commit, '--format=%(refname:short)')
  .split('\n')
  .some((ref) => ref === 'origin' || ref.startsWith('origin/'));
if (!pushed) fail(`commit ${short} is not on origin; push it first so the pinned links resolve`);

const repo = /github\.com[:/]([^/]+)\/([^/]+?)(?:\.git)?\/?$/.exec(git('remote', 'get-url', 'origin'));
if (!repo) fail('origin is not a GitHub repository');
const base = `https://raw.githubusercontent.com/${repo[1]}/${repo[2]}/${commit}/${git('rev-parse', '--show-prefix')}`;

// Rewrites a link target in the SKILL.md at `key` (relative to the skills
// folder) to its file at the commit. Absolute URLs and anchors are kept.
function pin(key, target) {
  if (/^[a-z][a-z0-9+.-]*:/i.test(target) || target.startsWith('#') || target.startsWith('/')) return target;
  const [path, fragment] = target.split(/#(.*)/s);
  const resolved = posix.normalize(posix.join(posix.dirname(key), path));
  if (resolved.startsWith('../')) fail(`${key}: link ${target} leaves ${name}`);
  try {
    if (!statSync(join(dir, ...resolved.split('/'))).isFile()) throw new Error();
  } catch {
    fail(`${key}: link ${target} names no file`);
  }
  linked.add(resolved);
  return base + resolved + (fragment ? `#${fragment}` : '');
}

const linked = new Set();
function pinLinks(key, text) {
  return text
    .replace(/(\]\()<?([^\s)>]+)>?/g, (_, open, target) => open + pin(key, target))
    .replace(/^( {0,3}\[[^\]]+\]:[ \t]*)<?([^\s>]+)>?/gm, (_, open, target) => open + pin(key, target));
}

const files = {};
for (const skill of served) {
  if (!/^[a-z0-9][a-z0-9-]*$/.test(skill)) fail(`not a skill folder name: ${skill}`);
  const key = `${skill}/SKILL.md`;
  let text;
  try {
    text = await readFile(join(dir, skill, 'SKILL.md'), 'utf8');
  } catch {
    fail(`no ${key} in ${name}`);
  }
  files[key] = pinLinks(key, text);
}
const skills = Object.keys(files).length;
if (!skills) fail('SKILLS names no skills');

// What is served, and what it links to, must be exactly what the commit holds.
const paths = [...served, ...linked];
const changes = git('status', '--porcelain', '--untracked-files=all', '--', ...paths);
if (changes) fail(`these differ from commit ${short}; commit and push them first:\n${changes}`);

await writeFile(
  join(root, 'src/skills.generated.json'),
  JSON.stringify({ revision, commit, files }, null, 2) + '\n',
);
console.log(`bundled ${served.join(', ')} from ${name} as ${revision}; ${linked.size} linked files pinned to ${short}`);
