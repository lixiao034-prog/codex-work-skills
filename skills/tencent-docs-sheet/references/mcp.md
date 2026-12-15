# MCP 工具与参数

以当前 MCP 返回的工具结构为准。普通在线表格使用 `sheet.*`，智能表格另有 `smartsheet.*`。

| 操作 | 工具 | 常用参数 |
| --- | --- | --- |
| 按标题找表 | `manage.search_file` | `search_key`，`file_types: ["sheet"]`。只做标题匹配时可传 `search_type: "title"`、`disable_ai_search: true`。如有更多结果，用响应的 `next` 继续查。 |
| 获取工作表列表 | `sheet.get_sheet_info` | `file_id`。用返回的各子表名称、ID 和已用区域核对目标。 |
| 读指定区域 | `sheet.get_cell_data` | `file_id`、`sheet_id`、`start_row`、`end_row`、`start_col`、`end_col`。结构化读取用 `return_csv: false`，核对公式另传 `include_formula: true`。 |
| 写单格 | `sheet.set_cell_value` | `file_id`、`sheet_id`、`row`、`col`、`value_type` 及对应值字段。 |
| 精确批量写 | `sheet.set_range_value` | `file_id`、`sheet_id`、`values`。每项包含 `row`、`col`、`value_type` 和对应值字段。可只传改动的格。 |
| 清空内容 | `sheet.clear_range_cells` | 用户要求清空时传确切的范围，保留样式。 |

行列以零起算，A1 为 `row: 0, col: 0`，B3 为 `row: 2, col: 1`。单格读取时，起止行设为同一行，起止列设为同一列。范围大时按需要分段读取。

| `value_type` | 对应字段 |
| --- | --- |
| `STRING` | `string_value` |
| `NUMBER` | `number_value` |
| `BOOL` | `bool_value` |
| `FORMULA` | `formula` |
| `RICH_STRING` | `rich_string` |

以字符串保存需要保留前导零的值。只有用户意图明确且列结构适用时才传公式。

## 当前会话没有直接的 MCP 工具时

备用脚本使用本机已有的腾讯文档 OAuth 授权，通过标准输入输出与 Codex app-server 交互。它为这个子进程指定腾讯文档 MCP 地址和 `docs:read` 范围，凭据由 Codex 管理。仅配置了令牌认证、服务权限不足或所用 CLI 版本不兼容时，优先通过已连接的工具调用。脚本不能授予写权限。

脚本是本 Skill 目录下的 [scripts/tencent_docs_mcp.py](../scripts/tencent_docs_mcp.py)。从工作区调用时，用其实际绝对路径。无参数调用可查看授权状态和工具参数。单次用法为 `python SCRIPT TOOL '@REQUEST.json'`，也支持把 JSON 对象作为第二个位置参数。Windows 下优先使用 JSON 文件，避免 PowerShell 改写引号或中文。

```powershell
$sheetMcpScript = Join-Path $tencentDocsSkillDir 'scripts/tencent_docs_mcp.py'
python $sheetMcpScript
python $sheetMcpScript 'sheet.get_sheet_info' "@$tencentRequestJsonPath"
```

将实际 Skill 目录和 UTF-8 请求文件路径分别放入示例的两个变量。读取工作表列表的请求文件只含 `file_id`。处理响应时检查 MCP 错误状态、返回的业务错误和实际返回的数据。

出现未登录或无权限时，根据失败位置检查目标账号、文档访问权或编辑权。需要重新授权时使用腾讯文档的正常授权流程。若同时连接了个人版和企业版，按用户的目标选择连接。

资料见 [腾讯文档 MCP 使用指南](https://developer.cloud.tencent.com/mcp/server/11803) 和 [Codex app-server 协议](https://github.com/openai/codex/blob/main/codex-rs/app-server/README.md)。
