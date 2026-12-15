# Codex 工作技能集

三个可以独立安装的中文技能。用一句话从聊天里查出处、给腾讯文档填表，或在本地目录里找产品。主要面向 Windows 上的 Codex 用户。

| 技能 | 可以这样问 | 使用条件 |
| --- | --- | --- |
| [微信查证与跟进](skills/wechat-reader/SKILL.md) | 帮我看看今天微信里哪些事等我处理，哪些事在等对方。 | [已授权的只读微信 MCP](docs/wechat.md) |
| [腾讯文档填表](skills/tencent-docs-sheet/SKILL.md) | 在测试表里查重，确认没有这条记录后再追加，读回给我看。 | [腾讯文档 MCP 和相应的表格权限](docs/tencent-docs.md) |
| [供应商图册检索](skills/supplier-catalogs/SKILL.md) | 找有透明样品瓶和配套瓶盖的厂家，给我货号和 PDF 页码。 | 本地 PDF、Python 和 PyMuPDF。扫描件识别需要 Windows OCR |

## 快速安装

在可信的本地目录克隆仓库。以下 PowerShell 命令按 [Codex 技能目录说明](https://developers.openai.com/codex/skills/) 将技能放入用户目录。只想装一个时，保留 `$names` 中对应的名字即可。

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
