# Hermes + Darbot-Windows-MCP Bridge

通过 SSH one-shot 方式桥接 WSL2 的 Hermes Agent 与 Windows Darbot，实现 MCP 协议下的跨系统工具调用。

## 架构

```
┌─────────────────────────────────────────────────────────────┐
│                        WSL2 (Hermes)                        │
│  ┌──────────────┐    ┌─────────────────────────────────┐  │
│  │ hermes-gateway │───│ darbot_mcp_server.py (MCP/stdio)│  │
│  └──────────────┘    └──────────────┬──────────────────┘  │
│                                      │ paramiko SSH       │
└──────────────────────────────────────┼────────────────────┘
                                       │ 172.25.80.1:2222
                               Hyper-V Virtual Switch
                                       │
┌──────────────────────────────────────┼────────────────────┐
│                        Windows Host  │                    │
│  ┌───────────────────────────────────▼──────────────────┐ │
│  │ darbot_one_shot.py (SSH target)  ──SSH──>  node darbot │
│  └───────────────────────────────────────────────────────┘ │
│                        darbot-windows-mcp v3.2.4           │
└─────────────────────────────────────────────────────────────┘
```

## 核心设计决策

- **不走守护进程**: Windows 端无持久进程，每次 SSH 调用独立 subprocess
- **base64 参数编码**: 避免 JSON 作为 shell 参数的转义地狱
- **stdio JSON-RPC**: 兼容 Hermes 原生 MCP 客户端，无额外适配层
- **WSL 共享目录挂载**: `/mnt/c/Users/Hermes/` 用于文件交换

## 目录结构

```
C:\Users\Hermes\
├── darbot_one_shot.py        # Windows 端 one-shot 桥接器
│
~/.hermes/
├── config.yaml               # MCP server 配置
│
~/.hermes/skills/
├── darbot-mcp/
│   ├── SKILL.md              # 本文档
│   └── darbot_mcp_server.py  # WSL 端 MCP 服务器
```

## 安装步骤

### 1. Windows 端: 安装 darbot-one-shot

将 `darbot_one_shot.py` 放到 `C:\Users\Hermes\darbot_one_shot.py`。

```powershell
# 验证安装
python C:\Users\Hermes\darbot_one_shot.py tools/list
# 期望: 返回包含 15 个工具的 JSON
```

### 2. WSL 端: 复制 MCP 服务器

```bash
mkdir -p ~/.hermes/skills/darbot-mcp
cp /tmp/darbot_mcp_server.py ~/.hermes/skills/darbot-mcp/darbot_mcp_server.py
```

### 3. WSL 端: 安装依赖

```bash
pip install paramiko
```

### 4. 配置 Hermes

在 `~/.hermes/config.yaml` 添加:

```yaml
mcp_servers:
  darbot:
    command: "python"
    args: ["~/.hermes/skills/darbot-mcp/darbot_mcp_server.py"]
```

### 5. 重启 hermes-gateway

```bash
# 先检查状态
hermes health
# 再重启
hermes restart
```

## 已知工具 (15个)

| 工具 | 功能 |
|------|------|
| `Launch-Tool` | 启动应用程序/URL |
| `Powershell-Tool` | 执行 PowerShell 命令 |
| `State-Tool` | 获取/设置剪贴板状态 |
| `Clipboard-Tool` | 读写剪贴板 |
| `Click-Tool` | 鼠标点击 |
| `Type-Tool` | 键盘输入 |
| `Switch-Tool` | 窗口切换 |
| `Scroll-Tool` | 页面滚动 |
| `Drag-Tool` | 拖拽操作 |
| `Move-Tool` | 鼠标移动 |
| `Shortcut-Tool` | 快捷键 |
| `Key-Tool` | 按键操作 |
| `Wait-Tool` | 等待/延迟 |
| `Scrape-Tool` | 页面内容抓取 |
| `Browser-Tool` | 浏览器控制 |

## 网络限制说明

Hyper-V 虚拟交换机组网时存在以下限制：

| 方向 | 协议 | 状态 |
|------|------|------|
| WSL → Windows | SMB(445) | ✅ |
| WSL → Windows | SSH(2222) | ✅ |
| WSL → Windows | HTTP/TCP | ❌ |
| Windows → WSL | 任意 TCP | ❌ |

因此 Hermes(WSL) 无法直接 HTTP 调用 Windows 上的服务，必须走 SSH 绕路。

## 参数传递

采用 base64 编码避免 shell 转义:

```
Hermes (MCP client)
  → darbot_mcp_server.py (WSL): params.arguments → base64
    → ssh user@host python darbot_one_shot.py tools/call --args-b64=<base64>
      → darbot_one_shot.py (Windows): base64 decode → JSON → darbot
```

## 调试

```bash
# 手动测试 SSH one-shot
ssh Hermes@172.25.80.1 -p 2222 "python C:\\Users\\Hermes\\darbot_one_shot.py tools/list"

# 手动测试 MCP 服务器
cd ~/.hermes/skills/darbot-mcp
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | python darbot_mcp_server.py

# 查看 hermes 日志
tail -f ~/.hermes/logs/hermes-*.log
```

## 踩坑记录

1. **PowerShell BackgroundJob 无法长期运行**: SSH 断开即崩溃，改用 subprocess.run one-shot
2. **PowerShell stdin/stdout 重定向与 node 不兼容**: node 进程的管道行为与 Unix 不同
3. **JSON 作为 shell 参数转义**: `\"` 在 SSH 双层转义下完全乱码，用 base64 绕过
4. **Hyper-V 隔离**: WSL 无法 TCP 连 Windows HTTP 服务，只能走 SSH
5. **darbot 的 JSON-RPC 非标准格式**: 输出多行日志，需逐行解析找 JSON

## License

MIT
