#!/usr/bin/env node
// Fails when the devsense-php-mcp version pinned in .claude-plugin/mcp.json
// is older than the latest version published on npm.
// Usage: node scripts/check-claude-pin.mjs
import { readFileSync } from 'node:fs';

const PKG = 'devsense-php-mcp';
const cfg = JSON.parse(readFileSync(new URL('../.claude-plugin/mcp.json', import.meta.url), 'utf8'));
const args = Object.values(cfg.mcpServers).flatMap((s) => s.args ?? []);
const spec = args.find((a) => a.startsWith(PKG + '@'));
if (!spec) {
  console.error(`error: .claude-plugin/mcp.json must run ${PKG}@<exact version>; found: ${JSON.stringify(args)}`);
  process.exit(1);
}
const pinned = spec.slice(PKG.length + 1);
if (!/^\d+\.\d+\.\d+$/.test(pinned)) {
  console.error(`error: pin "${pinned}" is not an exact x.y.z version`);
  process.exit(1);
}
const res = await fetch(`https://registry.npmjs.org/${PKG}/latest`);
if (!res.ok) {
  console.error(`error: npm registry returned ${res.status}`);
  process.exit(2);
}
const latest = (await res.json()).version;
const cmp = (a, b) => {
  const x = a.split('.').map(Number), y = b.split('.').map(Number);
  for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return x[i] - y[i];
  return 0;
};
if (cmp(pinned, latest) < 0) {
  console.error(`error: pinned ${PKG}@${pinned} is older than npm latest ${latest}.`);
  console.error(`fix: set ${PKG}@${latest} in .claude-plugin/mcp.json and bump "version" in .claude-plugin/plugin.json`);
  process.exit(1);
}
console.log(`ok: pinned ${PKG}@${pinned}, npm latest ${latest}`);
