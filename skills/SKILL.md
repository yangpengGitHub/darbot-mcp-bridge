# DARBOT-MCP Skill

## Trigger
"darbot", "windows ui", "windows automation", "browser control"

## What it does
Bridges Hermes (WSL2) to Darbot-Windows-MCP via SSH one-shot. Provides 15 Windows UI automation tools.

## Setup

### Windows side
Copy `darbot-one-shot/darbot_one_shot.py` to `C:\Users\Hermes\darbot_one_shot.py`

Verify:
```powershell
python C:\Users\Hermes\darbot_one_shot.py tools/list
```

### WSL side
```bash
pip install paramiko
mkdir -p ~/.hermes/skills/darbot-mcp
cp darbot_mcp_server.py ~/.hermes/skills/darbot-mcp/
```

### Hermes config
Add to `~/.hermes/config.yaml`:
```yaml
mcp_servers:
  darbot:
    command: "python"
    args: ["~/.hermes/skills/darbot-mcp/darbot_mcp_server.py"]
```

Then restart hermes-gateway.

## Tools available
Launch-Tool, Powershell-Tool, State-Tool, Clipboard-Tool, Click-Tool, Type-Tool, Switch-Tool, Scroll-Tool, Drag-Tool, Move-Tool, Shortcut-Tool, Key-Tool, Wait-Tool, Scrape-Tool, Browser-Tool

## Network constraint
WSL cannot TCP connect to Windows HTTP services due to Hyper-V isolation. Must use SSH (port 2222) to bridge.
