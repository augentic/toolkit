// Serves augentic's skills over MCP (SEP-2640) from a Cloudflare Worker.
// The skills are bundled at build time by scripts/bundle.mjs, so each deploy
// serves exactly one revision. Only SKILL.md files are served; their links point
// to supporting files on GitHub at the bundled commit. The server is read-only
// and needs no auth.

import { McpServer, createMcpHandler } from '@modelcontextprotocol/server';
import { SkillsExtension, memorySkillFiles } from '@modelcontextprotocol/server/ext/skills';
import bundle from './skills.generated.json';

const catalog = SkillsExtension.load(memorySkillFiles(bundle.files), {
  prefix: 'augentic',
  strict: true,
});

const handler = createMcpHandler(async () => {
  const server = new McpServer({ name: 'skills', version: bundle.revision });
  (await catalog).attach(server);
  return server;
});

export default {
  async fetch(request: Request): Promise<Response> {
    const { pathname } = new URL(request.url);
    if (pathname === '/mcp') return handler.fetch(request);
    if (pathname === '/' && request.method === 'GET') {
      return Response.json({ server: 'skills', revision: bundle.revision, commit: bundle.commit, endpoint: '/mcp' });
    }
    return new Response('Not found', { status: 404 });
  },
};
