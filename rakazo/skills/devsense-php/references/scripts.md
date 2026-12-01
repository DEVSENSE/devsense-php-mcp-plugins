# Helper scripts for the devsense-php skill

Write each file below **exactly** with the file tool to the path in its heading, then run
them with `bash` / `python3` as shown in SKILL.md. They are plain text here because Rakazo
plugins cannot ship executable scripts. They need only bash, curl, python3 and npx.

State lives in `/home/rakazo/.devsense-php/<port>/`: `log` (server log), `root` (project
root), `stdin` (named pipe), `stop` (created by the stop script).

## /home/rakazo/.devsense-php/bin/dphp-start.sh

```bash
#!/usr/bin/env bash
# Start the DEVSENSE PHP MCP server for one project in the background. It can be stopped without kill.
# Usage: bash dphp-start.sh <project-dir> [port]   (default port 9177)
# Exit codes: 0 ready, 2 bad args, 3 port busy (use another port), 4 server failed or timed out.
set -u
if [ $# -lt 1 ] || [ ! -d "$1" ]; then echo "usage: dphp-start.sh <project-dir> [port]" >&2; exit 2; fi
ROOT=$(cd "$1" && pwd)
PORT=${2:-9177}
MAX_SECONDS=${DPHP_MAX_SECONDS:-28800}   # safety net: the server stops by itself after 8 h
D=$HOME/.devsense-php/$PORT
mkdir -p "$D"

if ! python3 -c "import socket,sys; s=socket.socket(); s.settimeout(1); sys.exit(0 if s.connect_ex(('127.0.0.1',$PORT)) else 1)"; then
  echo "Port $PORT is busy (Address already in use). Pick another port, e.g. $((PORT+1)), or stop the server on it with dphp-stop.sh $PORT." >&2
  exit 3
fi

rm -f "$D/stop" "$D/stdin"
mkfifo "$D/stdin"
echo "$ROOT" > "$D/root"

# Stdin holder: keeps the server's stdin open until $D/stop exists (or MAX_SECONDS pass).
# When it exits, the server reads end-of-input and shuts the language server down cleanly.
nohup bash -c 'end=$((SECONDS+$1)); while [ ! -e "$0/stop" ] && [ $SECONDS -lt $end ]; do sleep 1; done' "$D" "$MAX_SECONDS" > "$D/stdin" 2>/dev/null &

# --transport stdio makes the server exit on stdin EOF; an explicit --mcp-port keeps its
# HTTP endpoint on that port so curl can call it.
nohup npx -y devsense-php-mcp --transport stdio --mcp-port "$PORT" --root "$ROOT" < "$D/stdin" > "$D/stdout" 2> "$D/log" &

# 1) Wait until the HTTP endpoint answers (the first run downloads the native binary, 30-90 s).
up=0
for i in $(seq 1 180); do
  if curl -s -m 5 -X POST "http://127.0.0.1:$PORT/" -H 'Content-Type: application/json' \
       -d '{"jsonrpc":"2.0","id":0,"method":"tools/list"}' 2>/dev/null | grep -q '"tools"'; then up=1; break; fi
  if grep -qiE 'address already in use|EADDRINUSE' "$D/log" 2>/dev/null; then
    touch "$D/stop"; echo "Port $PORT is busy (Address already in use). Retry with another port." >&2; exit 3
  fi
  sleep 1
done
if [ $up = 0 ]; then
  touch "$D/stop"
  echo "Server did not answer within 180 s. Log:" >&2
  tail -20 "$D/log" >&2
  exit 4
fi

# 2) The endpoint answers before analysis finishes. Wait until a class declared in the
#    project is found by php_search_symbol (max 120 s). With no class in the project, wait 15 s.
PROBE=$(python3 "$(dirname "$0")/dphp-probe.py" "$ROOT")
if [ -z "$PROBE" ]; then sleep 15; else
  for j in $(seq 1 120); do
    if curl -s -m 10 -X POST "http://127.0.0.1:$PORT/" -H 'Content-Type: application/json' \
         -d "{\"jsonrpc\":\"2.0\",\"id\":0,\"method\":\"tools/call\",\"params\":{\"name\":\"php_search_symbol\",\"arguments\":{\"q\":\"$PROBE\",\"limit\":1}}}" \
         | grep -q symbolFqn; then break; fi
    sleep 1
  done
fi
echo "devsense-php-mcp ready on port $PORT after ${SECONDS}s (root $ROOT)"
```

## /home/rakazo/.devsense-php/bin/dphp-probe.py

```python
# Prints the name of one class/interface/trait/enum declared in the project (used to detect
# that analysis finished). Prints nothing if none is found. Usage: python3 dphp-probe.py <root>
import os, re, sys

PAT = re.compile(r"^\s*(?:final\s+|abstract\s+|readonly\s+)*(?:class|interface|trait|enum)\s+(\w+)", re.M)
for dp, dn, fn in os.walk(sys.argv[1]):
    dn[:] = [d for d in dn if d not in ("vendor", "node_modules", ".git")]
    for f in fn:
        if f.endswith(".php"):
            try:
                m = PAT.search(open(os.path.join(dp, f), errors="ignore").read())
            except OSError:
                m = None
            if m:
                print(m.group(1))
                sys.exit()
```

## /home/rakazo/.devsense-php/bin/dphp-call.sh

```bash
#!/usr/bin/env bash
# Call one tool. Usage: bash dphp-call.sh <port> <tool-name> '<json-arguments>'
#   bash dphp-call.sh 9177 php_get_file_problems '{"filePath":"src/Foo.php"}'
# Prints structuredContent (the actual result) as JSON. Relative filePath is made absolute
# against the project root, because the server needs absolute paths or file:// URIs.
set -u
PORT=$1; TOOL=$2; ARGS=${3:-'{}'}
D=$HOME/.devsense-php/$PORT
BODY=$(python3 - "$TOOL" "$ARGS" "$D/root" <<'PY'
import json, os, sys
tool, args, rootfile = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3]
root = open(rootfile).read().strip() if os.path.exists(rootfile) else os.getcwd()
fp = args.get("filePath")
if isinstance(fp, str) and not fp.startswith("file://") and not os.path.isabs(fp):
    args["filePath"] = os.path.join(root, fp)
print(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}}))
PY
) || exit 2
curl -s -m 120 -X POST "http://127.0.0.1:$PORT/" -H 'Content-Type: application/json' -d "$BODY" | python3 -c '
import json, sys
raw = sys.stdin.read()
try: r = json.loads(raw)
except Exception: print("non-JSON response: " + raw[:500]); sys.exit(1)
if "error" in r: print(json.dumps(r["error"])); sys.exit(1)
res = r.get("result", {})
if res.get("isError"): print(json.dumps(res)); sys.exit(1)
print(json.dumps(res.get("structuredContent", res), indent=1))'
```

## /home/rakazo/.devsense-php/bin/dphp-stop.sh

```bash
#!/usr/bin/env bash
# Stop the server started by dphp-start.sh. Usage: bash dphp-stop.sh [port]
set -u
PORT=${1:-9177}
D=$HOME/.devsense-php/$PORT
PAT="[m]cp-server-port $PORT\$|[d]evsense-php-mcp --transport stdio --mcp-port $PORT "
touch "$D/stop"
for i in $(seq 1 30); do
  if ! pgrep -f "$PAT" > /dev/null; then echo "stopped (port $PORT) after ${i}s"; exit 0; fi
  sleep 1
done
echo "still running after 30 s:" >&2
pgrep -af "$PAT" >&2
exit 1
```
