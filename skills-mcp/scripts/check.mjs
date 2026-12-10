// Checks a running skills server the way an MCP host would: lists the skills,
// then reads and verifies each file against its published digest. Connects
// twice, once per protocol era, because hosts differ in which one they speak.
// Every link in a SKILL.md must be absolute or an anchor. Raw GitHub links to
// files in origin's repository must use main and resolve.
//
//   node scripts/check.mjs https://skills.augentic.workers.dev/mcp [revision]
//
// With a revision, the server must report that it serves that revision.

import { Client, StreamableHTTPClientTransport } from '@modelcontextprotocol/client';
import { SkillsClient } from '@modelcontextprotocol/client/ext/skills';
import { rawOrigin } from './source.mjs';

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

const base = rawOrigin();
const fetched = new Map();

async function checkLinks(uri, text) {
  const targets = [
    ...[...text.matchAll(/\]\(<?([^\s)>]+)>?/g)].map((m) => m[1]),
    ...[...text.matchAll(/^ {0,3}\[[^\]]+\]:[ \t]*<?([^\s>]+)>?/gm)].map((m) => m[1]),
  ];
  for (const target of targets) {
    if (target.startsWith('#')) continue;
    if (!/^[a-z][a-z0-9+.-]*:/i.test(target)) {
      check(false, `${uri} has a relative link to ${target}`);
      continue;
    }
    if (!target.startsWith(base)) continue;
    const url = target.split('#')[0];
    if (!url.startsWith(`${base}main/`)) {
      check(false, `${uri} links outside main: ${url}`);
      continue;
    }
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

process.exit(failed ? 1 : 0);
