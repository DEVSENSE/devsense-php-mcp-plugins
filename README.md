# DEVSENSE PHP Tools plugins

PHP workspace intelligence for AI coding agents, powered by DEVSENSE PHP Tools through the [`devsense-php-mcp`](https://www.npmjs.com/package/devsense-php-mcp) npm package. One repository, one set of shared files (`.mcp.json`, `skills/`, `assets/`, `LICENSE`), and one small manifest per platform:

| Platform | Manifest | Section |
|---|---|---|
| Grok Build | `plugin.json` | [Grok Build](#grok-build) |
| Claude Code | `.claude-plugin/` | [Claude Code](#claude-code) |
| OpenAI Codex | `plugin.json` + `.agents/plugins/marketplace.json` | [OpenAI Codex](#openai-codex) |

More platforms (Cursor, others) will add their own manifest next to these.

## Grok Build

PHP workspace intelligence for [Grok Build](https://x.ai/build), powered by the [`devsense-php-mcp`](https://www.npmjs.com/package/devsense-php-mcp) npm package.

### Architecture

This is a **local MCP integration**. Grok Build launches `devsense-php-mcp` as a child process over stdio. The MCP server and PHP language server run on the developer's machine and access the local workspace.

The plugin intentionally contains no DEVSENSE credentials, OAuth client secrets, token storage, or separate authentication implementation. If DEVSENSE account sign-in and premium MCP entitlements are introduced, they belong in `devsense-php-mcp` itself so the same login works across Grok, Codex, Claude, Cursor, and other MCP clients.

A future sign-in should authorize the local MCP process with `devsense.com`; it should not move PHP analysis or source code to a DEVSENSE-hosted server.

### Requirements

- Grok Build with plugin and MCP support.
- Node.js and npm available on `PATH`.
- A PHP project opened as the Grok Build working directory.
- Network access on first launch so `npx` can download `devsense-php-mcp` (unless already cached).

### Install

The bundled `.mcp.json` launches:

```bash
npx -y devsense-php-mcp --transport stdio --root .
```

Start Grok Build from the PHP project directory so `--root .` resolves to the intended workspace. For a fixed project-specific setup, use an absolute path instead.

For local development:

```bash
grok --plugin-dir /path/to/devsense-php-mcp-plugins
```

Alternatively, configure the MCP server directly:

```bash
grok mcp add devsense-php -- npx -y devsense-php-mcp --transport stdio --root .
```

Check the connection:

```bash
grok mcp list
grok mcp doctor devsense-php
```

In Grok Build, open `/mcps` and ensure the server is enabled and trusted.

## Claude Code

The repository root is a Claude Code plugin and marketplace (`.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`). It uses the shared `skills/` and its own MCP config `.claude-plugin/mcp.json`, which passes `--root ${CLAUDE_PROJECT_DIR}` (Claude Code substitutes the absolute project root, so it works with every published server version).

Requirements: Claude Code, Node.js and npm on `PATH`, network access on first launch. The root is the project directory Claude Code was started in.

```
/plugin marketplace add DEVSENSE/devsense-php-mcp-plugins
/plugin install devsense-php@devsense
```

Or from a shell: `claude plugin marketplace add DEVSENSE/devsense-php-mcp-plugins` and `claude plugin install devsense-php@devsense`.

MCP server only, without the plugin:

```bash
claude mcp add devsense-php -- npx -y devsense-php-mcp --transport stdio --root .
```

Local development:

```bash
claude --plugin-dir /path/to/devsense-php-mcp-plugins
claude plugin validate .
```

Run `/mcp` to check that the `devsense-php` server is connected, and `/reload-plugins` after edits.

## OpenAI Codex

Codex uses the same repository root. The root `plugin.json` is the portable (Agent Plugins) manifest, and its `extensions.com.openai` block carries the Codex presentation data (name, icon, default prompts). The shared `.mcp.json` and `skills/` are loaded as they are. `.agents/plugins/marketplace.json` is the Codex repo marketplace (plugin source `./`).

Requirements: Codex CLI or the Codex app, Node.js and npm on `PATH`, network access on first launch. The server starts in the directory Codex was started in (verified with Codex CLI 0.172), so `--root .` is the PHP project. Start Codex from the project.

```bash
codex plugin marketplace add DEVSENSE/devsense-php-mcp-plugins
codex plugin add devsense-php@devsense
```

Check with `codex plugin list` and, from the PHP project, `codex mcp list`.

MCP server only, without the plugin, in `~/.codex/config.toml`:

```toml
[mcp_servers.devsense-php]
command = "npx"
args = ["-y", "devsense-php-mcp", "--transport", "stdio", "--root", "."]
```

Notes:

- Do not add a portable `mcp.json` at the root. In the portable format a stdio server starts in the plugin root, so `--root .` would index the plugin cache instead of the project.
- Per-plugin server policy goes in `config.toml`, for example `[plugins."devsense-php".mcp_servers.devsense-php]` with `enabled` and `default_tools_approval_mode`.

## Rakazo

Rakazo plugins can only connect to remote HTTPS MCP servers, so `rakazo/` is a **skills-only plugin**
(Rakazo explicitly supports these: `plugin.json` plus `skills/<name>/SKILL.md`, no `mcp.json`).
The `devsense-php-rakazo` skill teaches a Rakazo bot to run the server on its own computer:

```bash
npx -y devsense-php-mcp --transport stdio --root <repo>
```

through the bundled stdio helper `rakazo/skills/devsense-php-rakazo/references/dphp.py`
(Python standard library only). The bot needs a Rakazo computer with Node.js 18+, Python 3
and the PHP repository cloned.

Install: in Rakazo open **Integrations** -> **+** -> **From GitHub**, paste
`https://github.com/DEVSENSE/devsense-php-mcp-plugins/tree/master/rakazo`, choose **Preview**, then **Add**.
Rakazo does not run skill scripts itself; if the preview skips `dphp.py`, the skill tells the bot to
download it from this repository.

`references/tool-guide.md` is a copy of the shared skill's workflow sections; keep it in sync.

## Workspace root

The server takes `-r, --root <path>` (absolute, or relative to the working directory; default: the working directory). There is no environment variable and no MCP `roots` handling. The plugins pass the root as follows:

| Client | Root passed | Notes |
| --- | --- | --- |
| Claude Code | `--root ${CLAUDE_PROJECT_DIR}` (`.claude-plugin/mcp.json`) | Absolute; works with every server version. |
| Codex, Grok Build | `--root .` (shared `.mcp.json`) | Relative to the directory the client was started in. |

**Known issue:** `devsense-php-mcp` 1.0.19566 and earlier do not resolve a relative `--root`: the index stays empty and tools return nothing or "file not found". The fix is DEVSENSE/devsense-php-mcp#2. Until it is published, use an absolute `--root` with Codex and Grok Build (for example in a project-level MCP config). An empty result for a symbol that clearly exists usually means a wrong root.

## Authentication roadmap (all platforms)

No sign-in is required by this plugin today unless the installed MCP package itself implements it.

If account-backed premium features are added later:

1. The user signs in once through a browser flow initiated by the local CLI (for example, `npx -y devsense-php-mcp login`).
2. `devsense-php-mcp` stores credentials in the operating system's secure credential store, not in the repository, plugin manifest, MCP configuration, or shell history.
3. On subsequent launches, the local process refreshes or validates its authorization with `devsense.com` when needed.
4. The local MCP server enforces feature entitlements. Grok does not receive or manage DEVSENSE access tokens.
5. If the user signs out or revokes access, the local process removes its credentials and premium access is disabled.

The exact login command and UX will be documented here once implemented in the npm package. Do not invent or run a login command that the installed package does not yet support.

## What it provides

Grok discovers the tools exposed by the installed `devsense-php-mcp` version at connection time. The bundled skill guides the agent to use available PHP Tools capabilities for semantic symbol search, occurrence lookup, type-aware analysis, and code changes.

Tool availability can vary by package version; the plugin does not hard-code a duplicate MCP tool schema.

## Privacy and security

- The MCP server runs locally as a child process under the current operating-system user.
- PHP workspace analysis remains local.
- `npx` may download the npm package and its dependencies on first run.
- The plugin does not send PHP source code to a DEVSENSE-hosted service.
- If future sign-in is implemented, account and entitlement requests may contact `devsense.com`; that is separate from source-code analysis.
- Authentication tokens must be managed by the npm CLI, stored securely, and never placed in `.mcp.json`, project files, agent prompts, or logs.
- Review the npm package and its dependencies before trusting or installing it.
