# Native Windows PowerShell WinRT OCR. One base64 JPEG per line, no image files.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime]
$null = [Windows.Media.Ocr.OcrResult, Windows.Foundation, ContentType=WindowsRuntime]
$method = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -like 'IAsyncOperation?1'
} | Select-Object -First 1

function Resolve-CatalogOperation($Operation, $ResultType) {
    $task = $method.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    $task.GetAwaiter().GetResult()
}

$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $engine) { throw 'Windows OCR language pack unavailable' }
while ($null -ne ($line = [Console]::ReadLine())) {
    $stream = $randomAccess = $bitmap = $null
    try {
        $stream = [IO.MemoryStream]::new([Convert]::FromBase64String($line))
        $randomAccess = [System.IO.WindowsRuntimeStreamExtensions]::AsRandomAccessStream($stream)
        $decoder = Resolve-CatalogOperation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($randomAccess)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Resolve-CatalogOperation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        $result = Resolve-CatalogOperation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
        [Console]::WriteLine('OK ' + [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($result.Text)))
    } catch {
        [Console]::WriteLine('ERR')
        [Console]::Error.WriteLine($_.Exception.Message)
    } finally {
        if ($bitmap) { $bitmap.Dispose() }
        if ($randomAccess) { $randomAccess.Dispose() }
        if ($stream) { $stream.Dispose() }
    }
}
