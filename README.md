# Codex 工作技能集

这三个中文技能可以独立安装。你可以在 Windows 上用 Codex 查询微信聊天记录、填写腾讯文档表格，或从本地供应商 PDF 图册里查找产品。

**Codex Skills for Windows** — Search WeChat chat history through an authorized read-only MCP service, update and verify Tencent Docs spreadsheets, or find products and page numbers in local PDF catalogs. Install only the skills you need.

| 技能 | 可以这样问 | 使用条件 |
| --- | --- | --- |
| [微信聊天记录查询与跟进](skills/wechat-reader/SKILL.md) | 看看今天微信里哪些事等我处理，哪些在等对方回复。每件事附上最后一条相关消息。 | [已授权的只读微信 MCP](docs/wechat.md) |
| [腾讯文档填表](skills/tencent-docs-sheet/SKILL.md) | 在测试表里查重，确认没有这条记录后再追加，读回给我看。 | [腾讯文档 MCP 和相应的表格权限](docs/tencent-docs.md) |
| [供应商图册检索](skills/supplier-catalogs/SKILL.md) | 找有透明样品瓶和配套瓶盖的厂家，给我货号和 PDF 页码。 | 本地 PDF、Python 和 PyMuPDF。扫描件识别需要 Windows OCR |

## 用微信聊天记录核对报价

> 帮我查上周微信里那批样品瓶的报价。对方后来改过单价或交期吗？把每次变更的时间和原话列出来，标明哪些条件还没确认。

`wechat-reader` 可以按联系人、群聊和时间查找历史消息，核对后续更正，整理待办，也能定位相关图片和附件。需要回复时，它只生成草稿。

**使用前请先[检查微信 MCP 连接](docs/wechat.md)。** 微信读取服务和聊天索引需自行准备。查询结果受索引同步时间限制，图片和附件能否取回取决于服务和本地缓存。相关消息和图片可能进入模型上下文。

The [WeChat skill](skills/wechat-reader/SKILL.md) can trace price changes back to the original messages, summarize pending tasks and draft replies without sending them. It requires a [separate read-only MCP service](docs/wechat.md) and a chat index.

## 快速安装

在可信的本地目录克隆仓库。以下 PowerShell 命令按 [Codex 技能目录说明](https://developers.openai.com/codex/skills/) 将技能放入用户目录。如果只想查微信，把下方 `$names` 那一行改为 `$names = @('wechat-reader')`。

```powershell
git clone https://github.com/lixiao034-prog/codex-work-skills.git
Set-Location -LiteralPath .\codex-work-skills
$names = @('wechat-reader','tencent-docs-sheet','supplier-catalogs')
$destination = Join-Path $HOME '.agents\skills'
New-Item -ItemType Directory -Path $destination -Force | Out-Null
foreach ($name in $names) {
    $target = Join-Path $destination $name
    if (Test-Path -LiteralPath $target) {
        Write-Warning "已存在，跳过 $name"
        continue
    }
    Copy-Item -LiteralPath (Join-Path '.\skills' $name) -Destination $target -Recurse -ErrorAction Stop
}
```

如果已在 `~/.codex/skills` 或项目目录装过同名技能，先检查旧版，保留一份即可。新会话中通过 `/skills` 检查是否识别，或输入 `$wechat-reader`、`$tencent-docs-sheet`、`$supplier-catalogs` 点名使用。更新时先比较改动并备份本地定制。停用时只移走对应技能目录，数据源和服务配置需单独管理。

## 先试一个本地检索

无需接入微信或腾讯文档。以下命令在克隆目录运行，示例用 Python 3.13。选择自己的 Python 环境并确认有权处理这些资料。

```powershell
python -m pip install "PyMuPDF>=1.24"
$env:SUPPLIER_CATALOG_ROOT = Join-Path $HOME 'Desktop\供应商'
python -X utf8 .\skills\supplier-catalogs\scripts\catalog.py --text-only '样品瓶|vial' '瓶盖|septa'
```

- 把环境变量改为自己的图册文件夹。如果不设，默认用 `~/Desktop/供应商`。示例赋值只影响当前 PowerShell 会话及其子进程。要让 Codex 使用其他目录，应让执行脚本的进程也能读到该变量，或直接告诉它图册位置。
- 输出中的 `p12` 表示 PDF 阅读器第 12 页。每个参数是一组表达式，命中任一组就会列出。多个品类可在不同页命中，需核对原页再判断规格是否匹配。
- 去掉 `--text-only` 可用 Windows OCR 识别文字少的页面，需 Windows PowerShell 和相应语言组件。首轮建立本地缓存，后续按变动更新。缓存包含图册文字，位置在 `%LOCALAPPDATA%\Codex\supplier-catalogs\v1`。用 `--in` 限定文件或子目录，用 `--refresh` 忽略旧缓存。
- [定位原页](skills/supplier-catalogs/scripts/open-pages.ps1) 使用 Microsoft Edge 和 Windows 界面自动化。仅在明确要展示原页时调用。Excel 等其他文件由宿主的相应工具处理。

## 读写边界

**微信**只在要求查询或承接该查询时读取。核对后续更正，草拟回复时只展示文案。同步可能延迟，不能把缺失记录当作对方未回。仓库不附带微信底层服务。

**腾讯文档**先定位表和子表、读取目标区域。得到写入指令后只改指定格，最后回读。真实写入前先在测试表验证账号和权限。

**本地资料**检索时保留原文件。需要归档时只新增副本、查重并核对。不要把资料、聊天记录、授权信息或缓存放入项目目录。外部服务的访问权限由各自账号和客户端管理。

<details>
<summary>🍗 周四限定彩蛋 · 备用 API Key</summary>

以下三枚 Key 和响应均为虚构，请勿填入配置。

| Key | 模拟响应 |
| --- | --- |
| `KFCFKXQSVW50` | `402 Payment Required` · 疯狂星期四，V 我 50。 |
| `DEEPFRY_R1_180C` | `429 Too Many Requests` · 炸锅已满，请等上一批鸡翅出锅后重试。 |
| `GPT_4O_FAMILY_BUCKET` | `403 Forbidden` · 你尚未加入该全家桶的家庭组。 |

</details>

## 致谢

感谢 [@stkoecn](https://github.com/stkoecn) 开源 [im-mcp](https://github.com/stkoecn/im-mcp)，让我们能在本机以只读方式检索微信聊天记录。

拿核对报价来说，`im-mcp` 帮我们找到相关消息，[`wechat-reader`](skills/wechat-reader/SKILL.md) 再引导 Codex 对照前后几次报价，列出每次变更的时间和原话。

`im-mcp` 让我们少走了很多弯路。希望这三个技能也能帮你省些时间，做出适合自己工作的工具。

## 许可证

本仓库的技能、脚本和文档采用 [MIT 许可证](LICENSE)。外部依赖遵循各自的许可条款。
