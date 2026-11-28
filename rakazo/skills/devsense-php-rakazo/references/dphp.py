#!/usr/bin/env python3
"""dphp.py - call DEVSENSE PHP MCP tools over stdio from a shell.

Starts `npx -y devsense-php-mcp --transport stdio --root <ROOT>`, waits for
indexing, runs the requested calls in ONE server session, prints one JSON
object per call, then stops the server.

Usage:
  python3 dphp.py --root ~/src/myapp tools
  python3 dphp.py --root ~/src/myapp php_search_symbol '{"q":"UserService"}'
  python3 dphp.py --root ~/src/myapp --wait 20 \
      php_search_symbol '{"q":"Router"}' \
      php_find_occurences '{"symbolFqn":"App\\Router","kind":"class"}'

Options:
  --root DIR       PHP workspace root (required; made absolute here).
  --wait SECONDS   Max seconds to wait for indexing (default 60).
  --node-dir DIR   Directory containing node/npx if they are not on PATH.
  --package SPEC   npm package spec (default devsense-php-mcp).
Exit codes: 0 ok, 1 server failed to start, 2 bad usage.
Only the Python standard library is used.
"""
import argparse, json, os, shutil, subprocess, sys, threading, time

def die(msg, code):
    print(json.dumps({"error": msg}), flush=True)
    sys.exit(code)

def main():
    ap = argparse.ArgumentParser(add_help=True, description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True)
    ap.add_argument("--wait", type=float, default=60)
    ap.add_argument("--node-dir")
    ap.add_argument("--package", default="devsense-php-mcp")
    ap.add_argument("calls", nargs="+", help="'tools' or TOOL_NAME 'JSON_ARGS' pairs")
    a = ap.parse_args()

    root = os.path.abspath(os.path.expanduser(a.root))
    if not os.path.isdir(root):
        die("root is not a directory: " + root, 2)

    calls, i = [], 0
    while i < len(a.calls):
        name = a.calls[i]
        if name == "tools":
            calls.append(("tools", None)); i += 1; continue
        if i + 1 >= len(a.calls):
            die("missing JSON arguments for tool " + name + " (use '{}' for none)", 2)
        try:
            args = json.loads(a.calls[i + 1])
        except ValueError as e:
            die("invalid JSON for " + name + ": " + str(e), 2)
        calls.append((name, args)); i += 2

    env = dict(os.environ)
    if a.node_dir:
        env["PATH"] = os.path.expanduser(a.node_dir) + os.pathsep + env.get("PATH", "")
    npx = shutil.which("npx", path=env["PATH"])
    if not npx:
        die("npx not found; install Node.js 18+ or pass --node-dir", 1)

    p = subprocess.Popen([npx, "-y", a.package, "--transport", "stdio", "--root", root],
                         cwd=root, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, text=True, bufsize=1)
    err = []
    threading.Thread(target=lambda: [err.append(l.rstrip()) for l in p.stderr], daemon=True).start()
    seq = [0]

    def req(method, params, timeout=180):
        seq[0] += 1; rid = seq[0]
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}) + "\n")
        p.stdin.flush()
        t = time.time()
        while time.time() - t < timeout:
            line = p.stdout.readline()
            if not line:
                return {"error": {"message": "server exited", "stderr": err[-15:]}}
            try:
                m = json.loads(line)
            except ValueError:
                continue
            if m.get("id") == rid:
                return m
        return {"error": {"message": "timeout after %ss" % timeout}}

    try:
        r = req("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "dphp", "version": "1"}}, timeout=300)
        if "error" in r:
            die({"stage": "initialize", "detail": r["error"], "stderr": err[-15:]}, 1)
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        p.stdin.flush()

        # Wait for indexing: poll php_version until it answers, then until the
        # symbol index stops growing (php_search_symbol on a short query).
        t0, last, stable = time.time(), None, 0
        while time.time() - t0 < a.wait:
            r = req("tools/call", {"name": "php_search_symbol", "arguments": {"q": "a", "limit": 200}}, 30)
            n = len(json.dumps(r.get("result", {}).get("structuredContent", "")))
            stable = stable + 1 if (n == last and "result" in r) else 0
            last = n
            if stable >= 2:
                break
            time.sleep(1.5)

        for name, args in calls:
            if name == "tools":
                r = req("tools/list", {})
                tools = [{"name": t["name"],
                          "required": t.get("inputSchema", {}).get("required", []),
                          "properties": list(t.get("inputSchema", {}).get("properties", {}))}
                         for t in r.get("result", {}).get("tools", [])]
                print(json.dumps({"call": "tools", "tools": tools} if tools else {"call": "tools", "raw": r}), flush=True)
                continue
            if isinstance(args, dict) and isinstance(args.get("filePath"), str) and not os.path.isabs(args["filePath"]):
                args["filePath"] = os.path.join(root, args["filePath"])  # server needs absolute paths
            r = req("tools/call", {"name": name, "arguments": args})
            out = {"call": name, "args": args}
            if "result" in r and "structuredContent" in r["result"]:
                out["result"] = r["result"]["structuredContent"]
                if r["result"].get("isError"): out["isError"] = True
            elif "result" in r:
                texts = [c.get("text") for c in r["result"].get("content", []) if c.get("type") == "text"]
                parsed = []
                for tx in texts:
                    try: parsed.append(json.loads(tx))
                    except (TypeError, ValueError): parsed.append(tx)
                out["result"] = parsed[0] if len(parsed) == 1 else parsed
                if r["result"].get("isError"): out["isError"] = True
            else:
                out["error"] = r.get("error")
            print(json.dumps(out, ensure_ascii=False), flush=True)
    finally:
        p.terminate()
        try: p.wait(5)
        except subprocess.TimeoutExpired: p.kill()

if __name__ == "__main__":
    main()
