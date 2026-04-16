#!/usr/bin/env python3
"""
Darbot One-Shot Caller for Windows
Accepts method, name, and --args-b64=<base64> via stdin/argv.
Returns JSON-RPC response to stdout.
"""
import sys, json, subprocess, argparse
import base64

DARBOT_BIN = r"C:\Users\Hermes\AppData\Roaming\npm\node_modules\@darbotlabs\darbot-windows-mcp\bin\darbot-windows-mcp.js"

def call_darbot(method, name=None, arguments=None):
    cmd = ["node", DARBOT_BIN, method]
    if name:
        cmd.append(name)
    if arguments:
        cmd.append(json.dumps(arguments))

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
            encoding="utf-8",
            errors="replace"
        )
        return result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired:
        return "", "Timeout after 60s", -1

def main():
    args_b64 = None
    remaining = []
    for arg in sys.argv[1:]:
        if arg.startswith("--args-b64="):
            args_b64 = arg.split("=", 1)[1]
        else:
            remaining.append(arg)

    method = remaining[0] if remaining else "ping"
    name = remaining[1] if len(remaining) > 1 else None

    arguments = None
    if args_b64:
        try:
            arguments = json.loads(base64.b64decode(args_b64).decode("utf-8"))
        except Exception as e:
            print(json.dumps({
                "jsonrpc": "2.0",
                "error": {"code": -32700, "message": f"Invalid base64: {e}"}
            }), flush=True)
            return

    stdout, stderr, code = call_darbot(method, name, arguments)

    for line in stdout.split("\n"):
        line = line.strip()
        if line.startswith("{"):
            try:
                resp = json.loads(line)
                print(json.dumps(resp), flush=True)
                return
            except json.JSONDecodeError:
                pass

    print(json.dumps({
        "jsonrpc": "2.0",
        "error": {"code": -32603, "message": f"No JSON output. stderr={stderr[:200]}"}
    }), flush=True)

if __name__ == "__main__":
    main()
