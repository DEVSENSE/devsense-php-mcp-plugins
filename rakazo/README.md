# DEVSENSE PHP Tools plugin for Rakazo

A skills-only [Rakazo](https://rakazo.com) plugin that gives Rakazo bots semantic PHP
code intelligence from [DEVSENSE PHP Tools](https://www.devsense.com/).

Rakazo plugins cannot connect local MCP servers, but every Rakazo bot has its own Linux
computer. The `devsense-php` skill teaches the bot to run the
[`devsense-php-mcp`](https://www.npmjs.com/package/devsense-php-mcp) server on that
computer for the project it is working on, call it with `curl`, and stop it cleanly when
done. The bot then:

- checks every PHP file it edits with `php_get_file_problems` and fixes what it finds;
- uses `php_search_symbol`, `php_find_occurences` and `php_analyze_calls` before
  refactoring, instead of text search.

## Contents

```text
rakazo/
├── plugin.json                          Agent Plugins 1.1.0 manifest (no mcp.json)
└── skills/devsense-php/
    ├── SKILL.md                         when/how to use, tools, workflow, license, troubleshooting
    └── references/scripts.md            helper scripts the bot writes to its computer
```

## Install

Integrations → **+** → **From GitHub** →
`https://github.com/DEVSENSE/devsense-php-mcp-plugins/tree/master/rakazo` → **Preview** →
**Add skills**. Then ask a bot to work on a PHP project cloned on its computer.

Requirements on the bot's computer: Node.js 18+ (`npx`), `python3`, `curl`, and access to
`registry.npmjs.org`. Tested on linux-x64; linux-arm64 is untested.

## License

The plugin files are MIT licensed (see `../LICENSE`). The server downloads the DEVSENSE PHP
Language Server, which is free with optional premium features activated by a license key
(`DEVSENSE_PHP_LS_LICENSE`; in Rakazo save it as a command-type credential, never in chat).
See the [devsense-php-ls README](https://www.npmjs.com/package/devsense-php-ls) for its
authors, license terms and activation.

## Privacy

Everything runs on the bot's own computer. npm downloads `devsense-php-mcp` and the
platform-specific language server package from `registry.npmjs.org`; your source code is
not sent to DEVSENSE.
