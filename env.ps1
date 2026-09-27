# Variaveis de ambiente do Spark Lab (use: . .\env.ps1)
$Root = $PSScriptRoot
$env:JAVA_HOME = Join-Path $Root "tools\jdk-21"
$env:HADOOP_HOME = Join-Path $Root "tools\hadoop"
$env:PYSPARK_PYTHON = Join-Path $Root ".venv\Scripts\python.exe"
$env:PYSPARK_DRIVER_PYTHON = $env:PYSPARK_PYTHON
$env:SPARKLAB_HOME = $Root
$env:PATH = "$($env:JAVA_HOME)\bin;$($env:HADOOP_HOME)\bin;$(Join-Path $Root '.venv\Scripts');$($env:PATH)"
