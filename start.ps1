# delta - sobe o app (http://localhost:8000) e o JupyterLab do Spark Lab (http://localhost:8888).
# O jeito mais facil de usar e o Delta.exe (dois cliques), que chama este script e desliga tudo ao fechar.
#   -NoBrowser  nao abre o navegador (o Delta.exe abre quando o servidor estiver pronto)
param([switch]$NoBrowser)
$Root = $PSScriptRoot
$Py = Join-Path $Root ".venv\Scripts\python.exe"
$Url = "http://localhost:8000"

function Test-Port([int]$Port) {
    try { $c = New-Object Net.Sockets.TcpClient; $c.Connect("127.0.0.1", $Port); $c.Close(); return $true }
    catch { return $false }
}

if (Test-Port 8000) {
    Write-Host ">> O delta ja esta rodando em $Url"
    if (-not $NoBrowser) { Start-Process $Url }
    return
}

# primeira vez: instala tudo (JDK portatil, venv, PySpark, Delta, DuckDB, dados)
if (-not (Test-Path $Py)) {
    Write-Host ">> Primeira vez: instalando (JDK portatil, Python, Spark, DuckDB). Leva alguns minutos."
    & (Join-Path $Root "setup.ps1")
    if (-not (Test-Path $Py)) { Write-Host "A instalacao falhou; veja as mensagens acima."; exit 1 }
}
. (Join-Path $Root "env.ps1")

& $Py -c "import duckdb" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host ">> Instalando DuckDB"
    & $Py -m pip install --quiet duckdb
}

$jupyter = $null
if (-not (Test-Port 8888)) {
    Write-Host ">> JupyterLab (Spark Lab) em http://localhost:8888"
    $jupyter = Start-Process $Py -ArgumentList @(
        "-m", "jupyter", "lab", "--no-browser", "--port=8888",
        "--IdentityProvider.token=''", "--ServerApp.password=''",
        "--notebook-dir=$Root"
    ) -PassThru -WindowStyle Hidden
}

Write-Host ">> delta em $Url  (o Spark local aquece em segundo plano, ~30 s)"
if (-not $NoBrowser) {
    # abre o navegador so quando o servidor responder
    Start-Job -ArgumentList $Url -ScriptBlock {
        param($u)
        for ($i = 0; $i -lt 240; $i++) {
            try { Invoke-WebRequest "http://127.0.0.1:8000/api/status" -UseBasicParsing -TimeoutSec 5 | Out-Null; Start-Process $u; break }
            catch { Start-Sleep -Milliseconds 500 }
        }
    } | Out-Null
}
try {
    & $Py -m uvicorn studio.server:app --port 8000 --app-dir $Root
} finally {
    if ($jupyter) { Stop-Process -Id $jupyter.Id -ErrorAction SilentlyContinue }
}
