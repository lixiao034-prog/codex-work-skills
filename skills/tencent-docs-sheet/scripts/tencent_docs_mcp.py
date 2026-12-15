"""Call Tencent Docs via Codex app-server and its existing OAuth session."""

import json
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading
import time


def request(method, params):
    global next_id
    next_id += 1
    send({'id': next_id, 'method': method, 'params': params})
    deadline = time.monotonic() + 28
    while True:
        reply = messages.get(timeout=max(0, deadline - time.monotonic()))
        if reply.get('id') == next_id:
            if 'error' in reply:
                raise RuntimeError(reply['error'])
            return reply['result']


def send(message):
    process.stdin.write(json.dumps(message, ensure_ascii=False) + '\n')
    process.stdin.flush()


def collect():
    for line in process.stdout:
        try:
            messages.put(json.loads(line))
        except ValueError:
            continue


if len(sys.argv) not in (1, 3):
    raise SystemExit("Usage: python tencent_docs_mcp.py [TOOL JSON_OR_@FILE]")

arguments = None
if len(sys.argv) == 3:
    payload = sys.argv[2]
    try:
        if payload.startswith("@"):
            payload = Path(payload[1:]).read_text(encoding="utf-8-sig")
        arguments = json.loads(payload)
    except (OSError, ValueError):
        raise SystemExit("Could not read arguments as a UTF-8 JSON object.") from None
    if not isinstance(arguments, dict):
        raise SystemExit("Tool arguments must be a JSON object.")

sys.stdout.reconfigure(encoding="utf-8")
codex = shutil.which('codex')
if not codex:
    raise RuntimeError('Codex CLI not found')
process = subprocess.Popen(
    [codex, '-c', 'mcp_servers.tencent-docs.url="https://docs.qq.com/openapi/mcp"',
     '-c', 'mcp_servers.tencent-docs.scopes=["docs:read"]', 'app-server', '--listen', 'stdio://'],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    text=True, encoding='utf-8', errors='replace', creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
)
messages = queue.Queue()
next_id = 0
threading.Thread(target=collect, daemon=True).start()
try:
    request('initialize', {'clientInfo': {'name': 'local_mcp_probe', 'title': 'Local MCP Probe', 'version': '1.0'}})
    send({'method': 'initialized', 'params': {}})
    if len(sys.argv) == 1:
        response = request('mcpServerStatus/list', {'serverName': 'tencent-docs', 'detail': 'toolsAndAuthOnly'})
        for server in response.get('data', []):
            if server['name'] != 'tencent-docs':
                continue
            tools = server.get('tools') or {}
            if isinstance(tools, list):
                tools = {tool['name']: tool for tool in tools}
            print(json.dumps({'name': server['name'], 'authStatus': server.get('authStatus'),
                              'serverCapabilities': server.get('serverCapabilities'),
                              'toolCount': len(tools),
                              'spreadsheetTools': [k for k in tools if k.startswith('sheet.') or k in ('get_content', 'batch_update_sheet_range')]}, ensure_ascii=False))
            for name, tool in tools.items():
                if name in ('sheet.get_cell_data', 'sheet.get_sheet_info', 'sheet.set_cell_value', 'sheet.set_range_value', 'sheet.clear_range_cells', 'manage.search_file', 'search_space_file') or 'search' in name:
                    print(json.dumps({'name': name, 'description': tool.get('description'), 'schema': tool.get('inputSchema')}, ensure_ascii=False))
    else:
        tool_name = sys.argv[1]
        thread = request('thread/start', {'ephemeral': True})['thread']['id']
        result = request('mcpServer/tool/call', {'threadId': thread, 'server': 'tencent-docs',
                                                 'tool': tool_name, 'arguments': arguments})
        content = result.get("structuredContent")
        if result.get("isError") or content is None:
            content = result
        print(json.dumps(content, ensure_ascii=False))
finally:
    process.stdin.close()
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        process.terminate()
        process.wait(timeout=3)
