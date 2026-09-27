# Spark Lab + delta - sobe o JupyterLab (8888) e o delta (8000)
#   delta: plataforma de treino para entrevistas de DE (SQL, Python, Spark, ETL, modelagem, system design...)
#   O app antigo do Spark Lab continua disponivel com: .venv\Scripts\python.exe -m uvicorn webapp.main:app --port 8001
$Root = $PSScriptRoot
. (Join-Path $Root "env.ps1")
$Py = Join-Path $Root ".venv\Scripts\python.exe"

& $Py -c "import duckdb" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host ">> Instalando DuckDB (primeira vez)"
    & $Py -m pip install --quiet duckdb
}

Write-Host ">> JupyterLab em http://localhost:8888"
$jupyter = Start-Process $Py -ArgumentList @(
    "-m", "jupyter", "lab", "--no-browser", "--port=8888",
    "--IdentityProvider.token=''", "--ServerApp.password=''",
    "--notebook-dir=$Root"
) -PassThru -WindowStyle Minimized

Write-Host ""
Write-Host "  delta  -  a diferenca entre hoje e a oferta" -ForegroundColor Cyan
Write-Host ""
Write-Host ">> delta em http://localhost:8000  (Spark local aquece em segundo plano, ~30s)"
Start-Process "http://localhost:8000"
try {
    & $Py -m uvicorn studio.server:app --port 8000 --app-dir $Root
} finally {
    Stop-Process -Id $jupyter.Id -ErrorAction SilentlyContinue
}
