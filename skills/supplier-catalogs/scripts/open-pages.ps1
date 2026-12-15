[CmdletBinding(SupportsShouldProcess)]
param(
    [Parameter(Mandatory)][string] $Pdf,
    [Parameter(Mandatory)][int[]] $Pages
)

$ErrorActionPreference = 'Stop'
$document = Get-Item -LiteralPath $Pdf
if ($document.PSIsContainer -or $document.Extension -ne '.pdf') { throw '请提供本地 PDF 文件。' }
$edge = @(
    (Join-Path $env:ProgramFiles 'Microsoft\Edge\Application\msedge.exe')
    (Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft\Edge\Application\msedge.exe')
    (Join-Path $env:LOCALAPPDATA 'Microsoft\Edge\Application\msedge.exe')
) | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
if (-not $edge) { throw '未找到 Microsoft Edge。' }

$count = python -X utf8 -c 'import pymupdf,sys; print(len(pymupdf.open(sys.argv[1])))' $document.FullName
if ($LASTEXITCODE -ne 0 -or -not $count) { throw '无法读取 PDF 页数。' }
foreach ($number in $Pages) {
    if ($number -lt 1 -or $number -gt [int]$count) { throw "PDF 共 $count 页，无法跳至第 $number 页。" }
}

Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$pageBox = [System.Windows.Automation.OrCondition]::new(
    [System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::NameProperty, '页码'),
    [System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::NameProperty, 'Page number')
)
$addressBox = [System.Windows.Automation.OrCondition]::new(
    [System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::NameProperty, '地址和搜索栏'),
    [System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::NameProperty, 'Address and search bar')
)
function Read-CatalogPageNumber {
    $scope = [System.Windows.Automation.TreeScope]::Descendants
    $value = [System.Windows.Automation.ValuePattern]::ValueProperty
    $windows = Get-Process -Name msedge -ErrorAction SilentlyContinue | Where-Object {
        $_.MainWindowHandle -ne [IntPtr]::Zero -and $_.MainWindowTitle
    }
    foreach ($process in $windows) {
        try {
            $window = [System.Windows.Automation.AutomationElement]::FromHandle($process.MainWindowHandle)
            $address = $window.FindFirst($scope, $addressBox)
            if ($address) {
                $url = $address.GetCurrentPropertyValue($value)
                $file = [Uri]::UnescapeDataString(($url -replace '^file:///', '' -replace '#page=\d+$','')).Replace('/', '\')
                if ($file -ne $document.FullName) { continue }
            } elseif (-not $process.MainWindowTitle.Contains($document.Name)) { continue }
            $box = $window.FindFirst($scope, $pageBox)
            if ($box) { return $box.GetCurrentPropertyValue($value) }
        } catch [System.Windows.Automation.ElementNotAvailableException] { continue }
    }
}

foreach ($number in $Pages) {
    $uri = [Uri]::new($document.FullName).AbsoluteUri + "#page=$number"
    if (-not $PSCmdlet.ShouldProcess($uri, '在 Edge 定位 PDF')) { continue }
    & $edge $uri
    $deadline = [datetime]::UtcNow.AddSeconds(8)
    do {
        Start-Sleep -Milliseconds 260
        $actual = Read-CatalogPageNumber
    } until ($actual -eq [string]$number -or [datetime]::UtcNow -ge $deadline)
    [pscustomobject]@{
        File = $document.Name
        Requested = $number
        Observed = $actual
        Verified = ($actual -eq [string]$number)
    }
}
