# Publishing DEVSENSE PHP Tools plugins

This repository holds the plugins for several platforms. Sections A to D below cover **Grok Build**; the Claude Code and OpenAI Codex sections are at the end. Publishing to any marketplace or registry needs explicit approval from Jakub first.

This repository is not itself the xAI marketplace index.

## Local execution model

The plugin launches `devsense-php-mcp` locally over stdio. This is intentional: the PHP language server and workspace access remain on the developer's machine.

Do not turn this plugin into a hosted proxy merely to add account sign-in. If DEVSENSE later introduces account-backed premium MCP features, implement sign-in, token refresh, secure credential storage, and entitlement enforcement in `devsense-php-mcp`. That keeps one identity and licensing implementation shared by Grok, Codex, Claude, Cursor, and other MCP clients.

A future CLI login could use a browser-based OAuth device authorization flow or authorization-code flow with PKCE. Store refresh credentials in the OS credential manager. Never put secrets in `.mcp.json`, repository files, agent prompts, or stdout. The local MCP server should continue to perform PHP analysis locally and contact `devsense.com` only for identity/entitlement operations as needed.

## A. Prepare the plugin repository

1. Create a public GitHub repository, for example `DEVSENSE/devsense-php-mcp-plugins`.
2. Copy the contents of this directory to the repository root.
3. Test the plugin from a clean Grok Build installation and a representative PHP project.
4. Commit and push the tested version.
5. Record the full 40-character commit SHA.

Example:

```bash
git init
git add .
git commit -m "Initial DEVSENSE PHP Tools plugin for Grok"
git branch -M main
git remote add origin git@github.com:DEVSENSE/devsense-php-mcp-plugins.git
git push -u origin main
git rev-parse HEAD
```

Adjust the repository URL to the actual DEVSENSE-owned public repository.

## B. Submit to the official xAI marketplace

The Grok Build marketplace is maintained at:

https://github.com/xai-org/plugin-marketplace

1. Fork the marketplace repository and create a branch.
2. Edit `.grok-plugin/marketplace.json`.
3. Add an entry to its `plugins` array. Use the actual public repository URL and full commit SHA:

```json
{
  "name": "devsense-php",
  "description": "Local PHP workspace intelligence for Grok Build. Search PHP symbols, inspect semantic usages, and work with PHP code using the DEVSENSE PHP Tools language server.",
  "category": "development",
  "source": {
    "source": "url",
    "url": "https://github.com/DEVSENSE/devsense-php-mcp-plugins.git",
    "sha": "REPLACE_WITH_FULL_40_CHARACTER_COMMIT_SHA"
  },
  "homepage": "https://github.com/DEVSENSE/devsense-php-mcp-plugins",
  "keywords": ["php", "php tools", "php intellisense", "php language server", "php mcp", "devsense"],
  "domains": ["devsense.com", "npmjs.com"]
}
```

4. Validate the JSON and follow the marketplace repository's current contribution instructions.
5. Open a pull request describing the plugin, local execution model, test steps, and exact source commit.
6. Respond to review feedback.

Contribution instructions:
https://github.com/xai-org/plugin-marketplace/blob/main/CONTRIBUTING.md

## C. User installation

After marketplace approval, users install the plugin through Grok Build. Verify the exact marketplace alias and CLI syntax against the current Grok Build CLI documentation before publishing user-facing instructions.

## D. Grok.com remote connectors are a separate target

A local stdio process is not itself a public remote MCP endpoint. If Grok.com custom connectors are a target, they need a publicly reachable MCP endpoint with a supported remote transport.

That is a separate deployment option, not a requirement for this Grok Build plugin. Do not expose a developer's local filesystem or language-server process to the public internet. A remote design would need explicit user consent, authentication, workspace isolation, authorization, and a secure local-to-remote routing model.

xAI connector documentation:
https://docs.x.ai/grok/connectors


## Claude Code

The repository root is both the Claude Code plugin and a Claude Code marketplace (`.claude-plugin/marketplace.json`, plugin source `./`). Users can install straight from this repository, with no central registry needed:

```
/plugin marketplace add DEVSENSE/devsense-php-mcp-plugins
/plugin install devsense-php@devsense
```

Before announcing:

1. Run `claude plugin validate .` on the release commit.
1. **Pinned server version.** `.claude-plugin/mcp.json` pins `devsense-php-mcp@<version>`. After every devsense-php-mcp release, set it to the latest npm version (`npm view devsense-php-mcp version`), bump `version` in `.claude-plugin/plugin.json`, and open a PR. The `Claude pin` workflow (`scripts/check-claude-pin.mjs`) fails on PRs, on pushes to master and in a daily scheduled run while the pin is older than npm latest.
2. Test the install in a clean Claude Code profile against a PHP project and check `/mcp`.
3. The icon is a 1024 px square PNG (`assets/phptools-icon.png`), as the validator requires.
4. Submission to Anthropic's official directory, if desired, is a separate step and is draft-only until Jakub approves.

## OpenAI Codex

The repository root is a portable plugin (`plugin.json`, with OpenAI settings under `extensions.com.openai`) and a Codex repo marketplace (`.agents/plugins/marketplace.json`, plugin source `./`). Codex also reads `.claude-plugin/marketplace.json`, so both marketplace files must keep the same plugin name and source. Users install straight from this repository:

```
codex plugin marketplace add DEVSENSE/devsense-php-mcp-plugins
codex plugin add devsense-php@devsense
```

Before announcing:

1. Install from the release commit in a clean `CODEX_HOME` and run `codex mcp list` from a PHP project.
2. Run one real Codex session against a PHP project to confirm the skill is picked up and the tools work (not yet done).
3. The public ChatGPT/Codex directory is a separate step through OpenAI's plugin submission portal. Local stdio plugins are treated as desktop-only submissions, and the portal otherwise expects a remote HTTPS MCP endpoint. Draft-only until Jakub approves.
