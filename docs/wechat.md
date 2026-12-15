# 接入微信只读服务

`wechat-reader` 复用现有的微信 MCP。在你拥有读取权限的账户和电脑上使用。本仓库不分发微信程序、聊天索引、读取服务或账户数据。

## 已有服务

如果 Codex 已能查微信，不要重复注册。先用 `codex mcp list` 核对服务名，再在 Codex 里用 `/mcp` 检查实际开放的工具。下面的服务名用 `wechat-mcp`，接入其他兼容服务时以实际工具名和参数为准。

## 新接入

参考独立项目 [im-mcp](https://github.com/stkoecn/im-mcp) 的说明检查支持的平台、数据来源、权限和版本。由账户本人完成服务部署与授权。先确认只读数据源可用，并确认命令 `wechat-mcp` 位于运行 Codex 的环境中。仅安装本技能无法建立聊天索引。

把需要的配置合并到本机 `~/.codex/config.toml`，已有同名段落只改相应字段。若程序不在 PATH 中，`command` 可使用本机可执行文件的绝对路径。不要将实际配置和本地数据提交到 Git。

```toml
[mcp_servers.wechat-mcp]
command = "wechat-mcp"
enabled_tools = [
  "get_sync_status", "list_wechat_sessions", "search_contacts",
  "list_chatroom_members", "search_wechat_messages",
  "get_messages_by_range", "get_unread_sessions",
  "get_chat_record", "get_message_image", "search_shared_files",
  "search_media_files"
]
```

这 11 个工具覆盖技能用到的查询。工具名白名单需要与所装服务版本匹配。评估第三方服务本身的行为及数据去向，技能约定不能替代底层权限控制。读取消息后，相关文字和图片可能进入模型上下文。

## 验收

1. 新会话里先说「只查微信索引的同步状态，不要列聊天内容」。核对截止时间，索引不一定实时。
2. 用自备的测试会话和虚构内容对照。先发一条测试规格，再改一次，询问最后确认的是哪个规格。应能给出更正和出处。
3. 只说「帮我润色这句微信文案」时不应读取记录。遇到同名联系人先消歧。只看到缩略图时不能猜规格。
4. 原图可用性取决于服务版本、消息类型和本地缓存。此包未包含额外的原图解码补丁。服务没有返回图片质量标记时，不能据此声称拿到原图。

查阅 [Codex MCP 配置说明](https://developers.openai.com/codex/mcp/) 了解服务注册和工具范围。
