---
name: devsense-php
description: Semantic PHP code intelligence from DEVSENSE PHP Tools, run on the bot's own computer. Use for any PHP coding work in a project on this computer - after every PHP edit to check the changed files for errors, and before renaming, refactoring or changing a class, method or function to find its definition, usages and callers instead of text grep.
---

# DEVSENSE PHP Tools on your Rakazo computer

The DEVSENSE PHP MCP server (`devsense-php-mcp` on npm) indexes a PHP project with the
DEVSENSE PHP Language Server and answers semantic questions over HTTP JSON-RPC on
`127.0.0.1`. Rakazo plugins cannot connect a local MCP server as tools, so you run it
yourself in the background and call it with `curl` through small helper scripts.

Language server: [devsense-php-ls README](https://www.npmjs.com/package/devsense-php-ls)
(authors, license terms, premium activation).

## When to use

Any PHP coding work in a project cloned on this computer:

- **After every PHP edit:** run `php_get_file_problems` on each changed file and fix the
  reported problems before you report the work as done.
- **Before refactoring** (rename, change a signature, move or delete a symbol): use
  `php_search_symbol`, `php_find_occurences` and `php_analyze_calls` instead of `grep`.
  They understand namespaces, inheritance and inferred types.

## Requirements

- A Rakazo computer with the project cloned, for example `/home/rakazo/myproject`.
- Node.js 18+ with `npx` (Rakazo computers have Node 22), `python3`, `curl`.
- Internet access to `registry.npmjs.org` on first start (npm downloads the server and the
  native language server binary for the platform). Tested on linux-x64; linux-arm64 is untested.

## Rakazo shell rules

Commands you type into the shell cannot use `$VAR`, `$(...)`, backticks, subshells, loops
or heredocs, and `kill`/`pkill` are blocked. So:

1. Write the helper scripts from [references/scripts.md](references/scripts.md) **once**
   with the file tool to `/home/rakazo/.devsense-php/bin/` (`dphp-start.sh`, `dphp-probe.py`,
   `dphp-call.sh`, `dphp-stop.sh`). Copy them exactly.
2. Run them with plain commands such as `bash /home/rakazo/.devsense-php/bin/dphp-start.sh /home/rakazo/myproject 9177`.

Never start the server with `< /dev/null` or plain `nohup npx ... &`: without `kill` you
cannot stop such a process again, and it stays running.

## Workflow

**1. Start** (one server per project; default port 9177):

```
bash /home/rakazo/.devsense-php/bin/dphp-start.sh /home/rakazo/myproject 9177
```

It returns when the project is indexed: `devsense-php-mcp ready on port 9177 after 18s`.
The first start downloads the binary and can take 30-90 s; later starts take ~10-20 s.
Exit code 3 means the port is busy ("Address already in use"): run it again with another
port, e.g. 9178, and use that port in every later call. If a server you started earlier
for the same project is already on the port, just use it.

**2. Call tools:**

```
bash /home/rakazo/.devsense-php/bin/dphp-call.sh 9177 php_get_file_problems '{"filePath":"src/Controller/UserController.php"}'
bash /home/rakazo/.devsense-php/bin/dphp-call.sh 9177 php_search_symbol '{"q":"UserController"}'
bash /home/rakazo/.devsense-php/bin/dphp-call.sh 9177 php_find_occurences '{"symbolFqn":"App\\Controller\\UserController","kind":"class"}'
```

It prints the result (`structuredContent`) as JSON. A relative `filePath` is resolved
against the project root. In JSON, a namespace backslash is written `\\`.

**3. Stop** when the PHP work is finished, before you report done:

```
bash /home/rakazo/.devsense-php/bin/dphp-stop.sh 9177
```

It prints `stopped (port 9177) after Ns`. How it works: the server runs with
`--transport stdio`, so it exits when its standard input ends. Its stdin is a named pipe
held open by a tiny holder loop; `dphp-stop.sh` creates a `stop` file, the holder exits,
the pipe closes and the server shuts the language server down. As a safety net the holder
also ends after 8 hours (`DPHP_MAX_SECONDS`), so a forgotten server does not run forever.

If results look stale after big changes (branch switch, many new files), stop and start
the server again.

## Tools

Schemas are as reported by `tools/list` (devsense-php-mcp 1.0.19595).

| Tool | Arguments | Use it to |
|---|---|---|
| `php_get_file_problems` | `filePath` (required): path or `file://` URI | List errors and warnings in one file (unknown classes, methods, functions, wrong argument types...). Run after every edit. |
| `php_search_symbol` | `q` (required): short name, FQN or fragment; `Class::member`; `$` prefix for variables/properties. `limit` (default 100) | Find where a class, function, method, constant or property is declared. |
| `php_find_occurences` | `symbolFqn` (required): fully qualified name; `kind` (required): `class`, `function`, `variable` or `constant` | Find every usage of a symbol before renaming or changing it. Use `Class::method` with kind `function` for methods. |
| `php_analyze_calls` | `symbolFqn` (required): plain FQN of a function or `Class::method`; `direction` (required): `incoming` or `outgoing`; `depth`; `uri` (hint for ambiguity) | See who calls a function/method (incoming) or what it calls (outgoing) to judge the impact of a change. |
| `get_composer_dependencies` | `nameFilter` (optional, wildcards like `symfony/*`) | List installed Composer packages and versions (needs `vendor/`, i.e. `composer install`). |
| `php_version` | none | The PHP language level used for analysis. |
| `php_search_symbol_at` | `textDocument` `{ "uri": ... }`, `position` `{ "line", "character" }` (0-based) | Resolve the symbol at a position. Currently returns empty results (known issue); prefer `php_search_symbol`. |

Results use 0-based `line`/`character`. Diagnostic `severity`: 1 error, 2 warning,
3 information, 4 hint. Treat errors and warnings in files you changed as work to fix.
If you get only a generic error, check argument names against the table (for example
`q`, not `query`).

### Raw JSON-RPC with curl

The helper is a thin wrapper; the plain requests are:

```
curl -s -X POST http://127.0.0.1:9177/ -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
curl -s -X POST http://127.0.0.1:9177/ -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"php_get_file_problems","arguments":{"filePath":"/home/rakazo/myproject/src/Foo.php"}}}'
```

The answer is in `result.structuredContent`; `result.content` only holds a short summary.
Raw calls need absolute paths or `file://` URIs.

## License (optional)

Without a license the server runs in the free tier. In our tests all 7 tools above worked
without a license, including diagnostics that found unknown methods and functions. The
package documentation says the language server has free and premium features, but it does
not list which MCP results change with a license, and we have not verified licensed
behavior. Do not claim a feature needs or does not need a license.

To use a license: the user buys one at https://www.devsense.com/purchase and saves the key
in Rakazo as a **command-type credential named `devsense-php-ls-license`** (it is then
exported to your shell scripts as `DEVSENSE_PHP_LS_LICENSE`, which the language server
reads on start and activates online). Ask the user to save it through the secure
credential card; never ask for the key in chat and never print it. Restart the server
after the credential is saved.

## Troubleshooting

- **Exit code 3 / "Address already in use":** another process uses the port. Start on
  another port (9178, 9179, ...).
- **Exit code 4 / not ready within 180 s:** read `/home/rakazo/.devsense-php/<port>/log`.
  Common causes: no network to `registry.npmjs.org`, Node missing (`node --version`), or an
  unsupported platform (no `devsense-php-ls-<os>-<arch>` package).
- **`File ... couldn't be found in the workspace`:** the file is outside the `--root`
  project, or indexing was still running. Check the path; `dphp-start.sh` waits for
  indexing, so retry once after a few seconds.
- **Empty results right after start:** analysis not finished; wait a few seconds.
- **`dphp-stop.sh` says still running:** run it again; if it persists, report the PIDs it
  prints to the user. Do not try to work around the blocked `kill`.
- **Stale results:** stop and start the server again.
- **Big repositories:** the first index can take minutes; exclude folders with
  `--exclude` by editing the `npx` line in `dphp-start.sh` (e.g. `--exclude vendor/bin`).

## Attribution

Powered by the DEVSENSE PHP Language Server —
[devsense-php-ls README](https://www.npmjs.com/package/devsense-php-ls).
