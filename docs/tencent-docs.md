# 接入腾讯文档普通在线表格

使用 [腾讯文档 MCP](https://developer.cloud.tencent.com/mcp/server/11803) 和自己有权访问的普通在线表格。智能表格有另外一组工具，不能照搬普通表格的行列操作。

## 连接

在 Codex 里通过 `/mcp` 查看现有连接。若已经能使用 `sheet.get_sheet_info` 和 `sheet.get_cell_data`，直接沿用。优先使用当前会话已连接的工具，不必重复注册。

新设备可参考[官方指南](https://developer.cloud.tencent.com/mcp/server/11803)完成授权。使用个人令牌的 Codex CLI 示例见下方。提前用自己认可的方式在本机运行环境提供 `TENCENT_DOCS_TOKEN`，这里只使用环境变量名。配置中不要包含令牌明文。

```powershell
codex mcp add tencent-docs --url https://docs.qq.com/openapi/mcp --bearer-token-env-var TENCENT_DOCS_TOKEN
codex mcp list
```

确认所用 Codex 进程能读到这一环境变量，且服务端接受该认证方式。管理连接时参考 [Codex MCP 文档](https://developers.openai.com/codex/mcp/)。已经在使用受支持的 OAuth 连接时，无须再配个人令牌。

## 分两步验证

1. 在自己的测试表里准备一个名为「样例」的工作表。请 Codex「只读测试表『样例』的 A1 到 C2，告诉我表头」。核对账号、文件、子表和返回值。不要将真实共享链接、文件 ID 或截图提交到 Git。
2. 确认有编辑权限后，才在专门的空白测试格试写。例如「确认『样例』B3 为空后，把文本 0012 写进去，只改这一格，读回核对」。若单元格已有内容或公式则停止。确认没有丢掉前导零，也没有改动其他位置。列出写工具只能证明接口可见。

## 备用调用方式

[工具参数](../skills/tencent-docs-sheet/references/mcp.md)和 [Python 辅助程序](../skills/tencent-docs-sheet/scripts/tencent_docs_mcp.py) 随技能提供。辅助程序通过本机 `codex app-server` 调用，依赖 Python、PATH 中的 Codex CLI 和已有的兼容 OAuth 会话。它在子进程中指定腾讯文档服务和 `docs:read` 范围，不负责获取令牌、申请写权限或自动登录。仅配置了上面的令牌连接时优先直接使用 MCP，不能假定备用程序可用。

写入要检查授权、响应的业务错误并回读。超时先核对原格，已写入的不要重复提交。需要授权、账号不符或权限不足时停止，不能通过备用程序绕过限制。
