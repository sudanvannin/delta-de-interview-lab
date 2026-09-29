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
# ------------------------------------------------------------------ icones: o mesmo delta do favicon do app
. (Join-Path $Here "icons.ps1")
$ico = Join-Path $Here "delta.ico"
Write-DeltaIco $ico
Write-MobileIcons (Join-Path $Root "studio\static\mobile")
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
