# Gera o Delta.exe (aplicativo nativo do delta para Windows) na raiz do projeto, com o icone delta.
#   powershell -ExecutionPolicy Bypass -File .\launcher\build.ps1             # gera icone e Delta.exe
#   powershell -ExecutionPolicy Bypass -File .\launcher\build.ps1 -Shortcut   # e cria os atalhos (Area de Trabalho e Menu Iniciar)
# Usa o csc.exe do .NET Framework que ja vem no Windows e o SDK do WebView2 (Microsoft.Web.WebView2, NuGet), cujas
# 3 DLLs ficam em launcher\lib (baixadas aqui se faltarem).
param([switch]$Shortcut)
$WebView2Version = "1.0.4258.31"
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = Split-Path $Here -Parent
Add-Type -AssemblyName System.Drawing

# ------------------------------------------------------------------ icone: o mesmo delta do favicon do app
function New-DeltaPng([int]$Size) {
    $bmp = New-Object System.Drawing.Bitmap $Size, $Size
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.Clear([System.Drawing.Color]::Transparent)
    $s = $Size / 48.0
    # fundo: quadrado arredondado (rx 11 no viewBox 48x48), cor --bg do tema
    $r = 11 * $s
    $bg = New-Object System.Drawing.Drawing2D.GraphicsPath
    $bg.AddArc(0, 0, 2 * $r, 2 * $r, 180, 90)
    $bg.AddArc($Size - 2 * $r, 0, 2 * $r, 2 * $r, 270, 90)
    $bg.AddArc($Size - 2 * $r, $Size - 2 * $r, 2 * $r, 2 * $r, 0, 90)
    $bg.AddArc(0, $Size - 2 * $r, 2 * $r, 2 * $r, 90, 90)
    $bg.CloseFigure()
    $g.FillPath((New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml("#0F1012"))), $bg)
    # traco do delta (path do favicon: M31.5 9.5 C27.5 6 17 7 18 12.5 c.8 4.4 14 7.4 14 16.5 a8 8 0 1 1 -16 0 c0 -6 5 -9 9.5 -10.5)
    $p = New-Object System.Drawing.Drawing2D.GraphicsPath
    function P([double]$x, [double]$y) { New-Object System.Drawing.PointF ([single]($x * $s)), ([single]($y * $s)) }
    $p.AddBezier((P 31.5 9.5), (P 27.5 6), (P 17 7), (P 18 12.5))
    $p.AddBezier((P 18 12.5), (P 18.8 16.9), (P 32 19.9), (P 32 29))
    $p.AddArc([single](16 * $s), [single](21 * $s), [single](16 * $s), [single](16 * $s), 0, 180)
    $p.AddBezier((P 16 29), (P 16 23), (P 21 20), (P 25.5 18.5))
    $pen = New-Object System.Drawing.Pen ([System.Drawing.ColorTranslator]::FromHtml("#8EA2FF")), ([single](4.6 * $s))
    $pen.StartCap = [System.Drawing.Drawing2D.LineCap]::Round
    $pen.EndCap = [System.Drawing.Drawing2D.LineCap]::Round
    $pen.LineJoin = [System.Drawing.Drawing2D.LineJoin]::Round
    $g.DrawPath($pen, $p)
    $ms = New-Object System.IO.MemoryStream
    $bmp.Save($ms, [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bmp.Dispose()
    return , $ms.ToArray()
}

$sizes = 16, 24, 32, 48, 64, 128, 256
$pngs = @($sizes | ForEach-Object { , (New-DeltaPng $_) })
$ico = Join-Path $Here "delta.ico"
$fs = [System.IO.File]::Create($ico)
$w = New-Object System.IO.BinaryWriter $fs
$w.Write([UInt16]0); $w.Write([UInt16]1); $w.Write([UInt16]$sizes.Count)     # ICONDIR
$offset = 6 + 16 * $sizes.Count
for ($i = 0; $i -lt $sizes.Count; $i++) {                                        # ICONDIRENTRY (imagens PNG)
    $dim = if ($sizes[$i] -ge 256) { 0 } else { $sizes[$i] }
    $w.Write([byte]$dim); $w.Write([byte]$dim); $w.Write([byte]0); $w.Write([byte]0)
    $w.Write([UInt16]1); $w.Write([UInt16]32)
    $w.Write([UInt32]$pngs[$i].Length); $w.Write([UInt32]$offset)
    $offset += $pngs[$i].Length
}
foreach ($png in $pngs) { $w.Write($png) }
$w.Close()
Write-Host ">> icone: $ico"

# ------------------------------------------------------------------ SDK do WebView2 (3 DLLs em launcher\lib)
$Lib = Join-Path $Here "lib"
$need = @("lib/net462/Microsoft.Web.WebView2.Core.dll", "lib/net462/Microsoft.Web.WebView2.WinForms.dll",
          "runtimes/win-x64/native/WebView2Loader.dll")
if (@($need | Where-Object { -not (Test-Path (Join-Path $Lib (Split-Path $_ -Leaf))) }).Count) {
    Write-Host ">> baixando o SDK do WebView2 $WebView2Version (nuget.org)..."
    New-Item -ItemType Directory -Force $Lib | Out-Null
    $pkg = Join-Path $env:TEMP "microsoft.web.webview2.$WebView2Version.zip"
    Invoke-WebRequest "https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/$WebView2Version/microsoft.web.webview2.$WebView2Version.nupkg" -OutFile $pkg -UseBasicParsing
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead($pkg)
    try {
        foreach ($entry in $zip.Entries | Where-Object { $need -contains $_.FullName }) {
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, (Join-Path $Lib $entry.Name), $true)
        }
    } finally { $zip.Dispose(); Remove-Item $pkg -ErrorAction SilentlyContinue }
}

# ------------------------------------------------------------------ compila o Delta.exe (app de janela, 64 bits)
$csc = Join-Path $env:WINDIR "Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if (-not (Test-Path $csc)) { throw "csc.exe do .NET Framework 4 (64 bits) nao encontrado." }
$exe = Join-Path $Root "Delta.exe"
& $csc /nologo /optimize+ /codepage:65001 /target:winexe /platform:x64 "/win32icon:$ico" "/out:$exe" `
    /r:System.Windows.Forms.dll /r:System.Drawing.dll `
    "/r:$(Join-Path $Lib 'Microsoft.Web.WebView2.Core.dll')" "/r:$(Join-Path $Lib 'Microsoft.Web.WebView2.WinForms.dll')" `
    (Join-Path $Here "Delta.cs")
if ($LASTEXITCODE -ne 0) { throw "a compilacao falhou" }
Write-Host ">> aplicativo: $exe"

# ------------------------------------------------------------------ atalhos (opcional): Area de Trabalho e Menu Iniciar
if ($Shortcut) {
    $shell = New-Object -ComObject WScript.Shell
    $places = @([Environment]::GetFolderPath("Desktop"), [Environment]::GetFolderPath("Programs"))
    foreach ($dir in $places) {
        $lnk = $shell.CreateShortcut((Join-Path $dir "delta.lnk"))
        $lnk.TargetPath = $exe
        $lnk.WorkingDirectory = $Root
        $lnk.IconLocation = "$exe,0"
        $lnk.Description = "delta - preparacao para entrevistas de Data Engineering"
        $lnk.Save()
        Write-Host ">> atalho: $(Join-Path $dir 'delta.lnk')"
    }
}
