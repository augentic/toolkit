import { execFileSync } from 'node:child_process';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

export const skillsDir = join(fileURLToPath(new URL('..', import.meta.url)), process.env.SKILLS_DIR ?? '../skills');

export function rawOrigin() {
  const origin = execFileSync('git', ['remote', 'get-url', 'origin'], { cwd: skillsDir, encoding: 'utf8' }).trim();
  const repo = /github\.com[:/]([^/]+)\/([^/]+?)(?:\.git)?\/?$/.exec(origin);
  if (!repo) throw new Error('origin is not a GitHub repository');
  return `https://raw.githubusercontent.com/${repo[1]}/${repo[2]}/`;
}
