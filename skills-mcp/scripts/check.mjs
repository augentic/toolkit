// Checks a running skills server the way an MCP host would: lists the skills,
// then reads and verifies each file against its published digest. Connects
// twice, once per protocol era, because hosts differ in which one they speak.
// Every link in a SKILL.md must be absolute, and each pinned GitHub link must
// resolve, all at the commit the server reports.
//
//   node scripts/check.mjs https://skills.augentic.workers.dev/mcp [revision]
//
// With a revision, the server must report that it serves that revision.

import { Client, StreamableHTTPClientTransport } from '@modelcontextprotocol/client';
import { SkillsClient } from '@modelcontextprotocol/client/ext/skills';

const [url, revision] = process.argv.slice(2);
if (!url) {
  console.error('usage: node scripts/check.mjs <mcp-url> [revision]');
  process.exit(2);
}

let failed = false;
function check(ok, message) {
  console.log(`${ok ? 'ok  ' : 'FAIL'} ${message}`);
  if (!ok) failed = true;
}

const pinned = /^https:\/\/raw\.githubusercontent\.com\/[^/]+\/[^/]+\/([0-9a-f]{40})\//;
const commits = new Set();
const fetched = new Map();

async function checkLinks(uri, text) {
  const targets = [
    ...[...text.matchAll(/\]\(<?([^\s)>]+)>?/g)].map((m) => m[1]),
    ...[...text.matchAll(/^ {0,3}\[[^\]]+\]:[ \t]*<?([^\s>]+)>?/gm)].map((m) => m[1]),
  ];
  for (const target of targets) {
    if (target.startsWith('#')) continue;
    if (!/^[a-z][a-z0-9+.-]*:/i.test(target)) {
      check(false, `${uri} links to ${target}, which is not pinned`);
      continue;
    }
    const commit = pinned.exec(target)?.[1];
    if (!commit) continue;
    commits.add(commit);
    const url = target.split('#')[0];
    if (!fetched.has(url)) fetched.set(url, fetch(url).then((r) => r.ok, () => false));
    check(await fetched.get(url), `${uri} links to ${url}`);
  }
}

const info = await (await fetch(new URL('/', url))).json();
console.log(`server ${info.server} serves revision ${info.revision} at commit ${info.commit}`);
if (revision) check(info.revision === revision, `server revision is ${revision}`);

for (const mode of ['auto', 'legacy']) {
  console.log(`\n${mode} negotiation`);
  const client = new Client({ name: 'skills-check', version: '1.0.0' }, { versionNegotiation: { mode } });
  await client.connect(new StreamableHTTPClientTransport(new URL(url)));
  try {
    const skills = new SkillsClient(client);
    check(skills.supported, 'server declares the skills extension');
    const { skills: entries } = await skills.list();
    check(entries.length > 0, `lists ${entries.length} skills: ${entries.map((s) => s.uri).join(', ')}`);
    for (const entry of entries) {
      for (const file of entry.resources ?? [{ uri: entry.uri }]) {
        const read = await skills.read(entry, file.uri);
        const text = read.text ?? new TextDecoder().decode(read.bytes);
        check(read.verified, `reads and verifies ${read.uri}`);
        if (read.frontmatter) console.log(`     frontmatter ${JSON.stringify(read.frontmatter)}`);
        if (read.uri.endsWith('/SKILL.md')) await checkLinks(read.uri, text);
      }
    }
  } finally {
    await client.close();
  }
}

check(
  [...commits].every((c) => c === info.commit),
  `pinned links use the served commit: ${[...commits].map((c) => c.slice(0, 12)).join(', ') || 'none'}`,
);

process.exit(failed ? 1 : 0);
