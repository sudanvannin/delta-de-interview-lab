# Spark Lab - setup (Windows, instalacao nativa)
# Cria o venv, instala dependencias, baixa JDK 21 portatil + winutils e gera os datasets.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"  # a barra de progresso deixa o Invoke-WebRequest muito lento
$Root = $PSScriptRoot
$Tools = Join-Path $Root "tools"
New-Item -ItemType Directory -Force $Tools | Out-Null
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# 1. JDK 21 (Temurin) portatil - nao mexe no Java do sistema
$JdkDir = Join-Path $Tools "jdk-21"
if (-not (Test-Path (Join-Path $JdkDir "bin\java.exe"))) {
    Write-Host ">> Baixando JDK 21 (Temurin)..."
    $zip = Join-Path $Tools "jdk21.zip"
    Invoke-WebRequest "https://api.adoptium.net/v3/binary/latest/21/ga/windows/x64/jdk/hotspot/normal/eclipse" -OutFile $zip
    $tmp = Join-Path $Tools "jdk-tmp"
    Expand-Archive $zip -DestinationPath $tmp -Force
    Move-Item (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName $JdkDir
    Remove-Item $tmp, $zip -Recurse -Force
}

# 2. winutils.exe + hadoop.dll (necessarios para o Spark escrever arquivos no Windows)
$HadoopBin = Join-Path $Tools "hadoop\bin"
New-Item -ItemType Directory -Force $HadoopBin | Out-Null
foreach ($f in @("winutils.exe", "hadoop.dll")) {
    $dest = Join-Path $HadoopBin $f
    if (-not (Test-Path $dest)) {
        Write-Host ">> Baixando $f..."
        Invoke-WebRequest "https://github.com/cdarlint/winutils/raw/master/hadoop-3.3.6/bin/$f" -OutFile $dest
    }
}

# 3. venv + dependencias
$Venv = Join-Path $Root ".venv"
if (-not (Test-Path (Join-Path $Venv "Scripts\python.exe"))) {
    Write-Host ">> Criando venv..."
    python -m venv $Venv
}
$Py = Join-Path $Venv "Scripts\python.exe"
& $Py -m pip install --upgrade pip | Out-Null
& $Py -m pip install --timeout 60 --retries 5 --progress-bar off -r (Join-Path $Root "requirements.txt")
& $Py -m pip install -e $Root | Out-Null

# 4. Ambiente + datasets + smoke test
. (Join-Path $Root "env.ps1")
Write-Host ">> Gerando datasets..."
& $Py -m sparklab.datagen
Write-Host ">> Smoke test (Spark + Delta)..."
& $Py -m sparklab.session

Write-Host ""
Write-Host "Pronto! Rode .\start.ps1 para abrir a plataforma."
