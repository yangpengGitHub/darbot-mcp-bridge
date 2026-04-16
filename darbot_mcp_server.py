#!/usr/bin/env python3
"""
Darbot MCP Server for Hermes
Wraps darbot (Windows) as a local MCP server for Hermes.
Uses paramiko SSH to call darbot one-shot on Windows.
MCP protocol over stdio - compatible with Hermes native MCP client.
"""
import sys, json, os, threading, queue

# Check for required dependencies
try:
    import paramiko
except ImportError:
    print("ERROR: paramiko not installed. Run: pip install paramiko", file=sys.stderr)
    sys.exit(1)

# ---- MCP Server Boilerplate ----
# Implements MCP 2024-11-05 spec with stdio transport

SSH_HOST = "172.25.80.1"
SSH_PORT = 2222
SSH_USER = "Hermes"
SSH_PASS = "Hermes@123"
DARBOT_SCRIPT = r"C:\Users\Hermes\darbot_one_shot.py"

def ssh_darbot(method, params, timeout=90):
    """Call darbot via SSH one-shot, return parsed JSON-RPC response."""
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(SSH_HOST, port=SSH_PORT, username=SSH_USER, password=SSH_PASS,
                   timeout=30, allow_agent=False, look_for_keys=False)

    cmd_parts = ["python", DARBOT_SCRIPT, method]
    if params.get("name"):
        cmd_parts.append(params["name"])
    if params.get("arguments"):
        import base64
        args_b64 = base64.b64encode(json.dumps(params["arguments"]).encode()).decode()
        cmd_parts.append(f"--args-b64={args_b64}")

    cmd = " ".join(cmd_parts)
    stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
    exit_code = stdout.channel.recv_exit_status()
    output = stdout.read().decode("utf-8", errors="replace")
    client.close()

    for line in output.split("\n"):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                pass

    raise RuntimeError(f"No valid JSON: {output[:200]}")

def handle_message(msg):
    """Handle incoming JSON-RPC message, return response dict or None for notifications."""
    method = msg.get("method", "")
    msg_id = msg.get("id")
    params = msg.get("params", {})

    if method == "initialize":
        return {
            "jsonrpc": "2.0", "id": msg_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "darbot-windows-mcp", "version": "1.0"}
            }
        }

    elif method == "tools/list":
        resp = ssh_darbot("tools/list", {})
        return {"jsonrpc": "2.0", "id": msg_id, "result": resp.get("result", {})}

    elif method == "tools/call":
        tool_name = params.get("name", "")
        arguments = params.get("arguments", {})
        resp = ssh_darbot("tools/call", {"name": tool_name, "arguments": arguments})
        return {"jsonrpc": "2.0", "id": msg_id, "result": resp.get("result", {})}

    elif method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

    else:
        if msg_id is not None:
            return {"jsonrpc": "2.0", "id": msg_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"}}
        return None

def main():
    """Read JSON-RPC messages from stdin, write responses to stdout."""
    pending_notifications = []
    request_id = None

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue

        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            if line.startswith("{"):
                continue
            continue

        is_notification = msg.get("id") is None
        resp = handle_message(msg)

        if resp is not None:
            print(json.dumps(resp), flush=True)

if __name__ == "__main__":
    main()
