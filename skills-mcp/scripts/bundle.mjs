// Bundles the served skills' SKILL.md files into src/skills.generated.json for
// the Worker, which has no file system.
//
// Only SKILL.md files are served. Each relative link in one, such as
// `references/examples.md` or `../merge/SKILL.md`, is rewritten to GitHub's
// main branch. Supporting files can change without rebuilding the Worker.
//
//   SKILLS_DIR       folder of skills, relative to this package (default: ../skills)
//   SKILLS           skill folders to serve (default: draft implement merge)
//   SKILLS_REVISION  label for this build (default: the short commit)

import { execFileSync } from 'node:child_process';
import { readFile, writeFile } from 'node:fs/promises';
import { join, posix, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { rawOrigin, skillsDir as dir } from './source.mjs';

const root = fileURLToPath(new URL('..', import.meta.url));
const name = relative(root, dir);
const served = (process.env.SKILLS ?? 'draft implement merge').split(/[\s,]+/).filter(Boolean);

function fail(message) {
  console.error(`bundle: ${message}`);
  process.exit(1);
}

function gitFrom(cwd, ...args) {
  return execFileSync('git', args, { cwd, encoding: 'utf8' }).trim();
}

const git = (...args) => gitFrom(dir, ...args);
const commit = git('rev-parse', 'HEAD');
const mainRef = 'refs/remotes/origin/main';

if (process.argv.includes('--deploy')) {
  const checkoutGit = (...args) => gitFrom(root, ...args);
  if (checkoutGit('rev-parse', '--show-toplevel') !== git('rev-parse', '--show-toplevel')) {
    fail('deploy must bundle skills from the Worker checkout');
  }
  checkoutGit('fetch', '--no-tags', 'origin', `+refs/heads/main:${mainRef}`);
  if (commit !== checkoutGit('rev-parse', '--verify', `${mainRef}^{commit}`)) {
    fail('deploy requires HEAD to match freshly fetched origin/main');
  }
  if (checkoutGit('status', '--porcelain', '--untracked-files=all')) {
    fail('deploy requires a clean working tree and index');
  }
}

const short = commit.slice(0, 12);
const revision = process.env.SKILLS_REVISION ?? short;
const base = `${rawOrigin()}main/${git('rev-parse', '--show-prefix')}`;
// Validate against the branch the links will actually read, not this checkout.
const filesOnMain = new Set(git('ls-tree', '-rz', '--name-only', mainRef, '--', '.').split('\0'));

const linked = new Set();
// Rewrites a link target in the SKILL.md at `key` (relative to the skills
// folder) to its file on main. Absolute URLs and anchors are kept.
function rewriteLink(key, target) {
  if (/^[a-z][a-z0-9+.-]*:/i.test(target) || target.startsWith('#') || target.startsWith('/')) return target;
  const [path, fragment] = target.split(/#(.*)/s);
  const resolved = posix.normalize(posix.join(posix.dirname(key), path));
  if (resolved.startsWith('../')) fail(`${key}: link ${target} leaves ${name}`);
  if (!filesOnMain.has(resolved)) fail(`${key}: link ${target} names no file on origin/main`);
  linked.add(resolved);
  return base + resolved + (fragment ? `#${fragment}` : '');
}

function rewriteLinks(key, text) {
  return text
    .replace(/(\]\()<?([^\s)>]+)>?/g, (_, open, target) => open + rewriteLink(key, target))
    .replace(/^( {0,3}\[[^\]]+\]:[ \t]*)<?([^\s>]+)>?/gm, (_, open, target) => open + rewriteLink(key, target));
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
  files[key] = rewriteLinks(key, text);
}
const paths = Object.keys(files);
if (!paths.length) fail('SKILLS names no skills');

// The reported commit identifies the bundled skill text, not the linked files.
const changes = git('status', '--porcelain', '--untracked-files=all', '--', ...paths);
if (changes) fail(`these skill files differ from commit ${short}:\n${changes}`);

await writeFile(
  join(root, 'src/skills.generated.json'),
  JSON.stringify({ revision, commit, files }, null, 2) + '\n',
);
console.log(`bundled ${served.join(', ')} from ${name} as ${revision}; ${linked.size} linked files point to main`);
