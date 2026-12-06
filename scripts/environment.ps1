# Dot-source this file from the repository root for the provisioned local runtime.
$projectRoot = Split-Path $PSScriptRoot -Parent
$env:JAVA_HOME = (Get-ChildItem "$projectRoot/.runtime/java" -Directory | Select-Object -First 1).FullName
$env:HADOOP_HOME = Join-Path $projectRoot '.runtime\hadoop'
$env:PATH = "$env:JAVA_HOME\bin;$env:HADOOP_HOME\bin;$projectRoot\.venv\Scripts;$env:PATH"
$env:TEMP = Join-Path $projectRoot '.runtime\tmp'
$env:TMP = $env:TEMP
$env:SPARK_LOCAL_DIRS = Join-Path $projectRoot '.runtime\spark'
$env:SPARK_LOCAL_IP = '127.0.0.1'
$env:PYTHONUTF8 = '1'
$env:PYSPARK_PYTHON = Join-Path $projectRoot '.venv\Scripts\python.exe'
$env:UV_CACHE_DIR = Join-Path $projectRoot '.runtime\uv-cache'
New-Item -ItemType Directory -Force $env:TEMP,$env:SPARK_LOCAL_DIRS | Out-Null
