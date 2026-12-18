param([string]$RuntimeRoot = '')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$frontendRoot = Join-Path $projectRoot 'frontend'
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
New-Item -ItemType Directory -Force -Path (Join-Path $projectRoot 'data') | Out-Null
if (-not (Test-Path -LiteralPath $pythonPath)) { throw 'Create .venv and install backend/requirements.txt first. See README.md.' }
if ($RuntimeRoot) {
    # A generated runtime mirror supports machines with little space on C:.
    $runtimeFrontend = Join-Path $RuntimeRoot 'frontend'
    New-Item -ItemType Directory -Force -Path $runtimeFrontend | Out-Null
    Copy-Item -LiteralPath (Join-Path $frontendRoot 'app') -Destination $runtimeFrontend -Recurse -Force
    Copy-Item -Path (Join-Path $frontendRoot 'package.json'),(Join-Path $frontendRoot 'next.config.ts'),(Join-Path $frontendRoot 'tsconfig.json') -Destination $runtimeFrontend -Force
    $frontendRoot = $runtimeFrontend
}
$pythonProcess = Start-Process -FilePath $pythonPath -ArgumentList '-m','uvicorn','backend.stark.main:app','--host','127.0.0.1','--port','8000' -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $projectRoot 'backend.stdout.log') -RedirectStandardError (Join-Path $projectRoot 'backend.stderr.log')
$nodeCommand = (Get-Command node).Source
$nextPath = Join-Path $frontendRoot 'node_modules\next\dist\bin\next'
if (-not (Test-Path -LiteralPath $nextPath)) { $nextPath = Join-Path (Split-Path $frontendRoot -Parent) 'node_modules\next\dist\bin\next' }
$nodeProcess = Start-Process -FilePath $nodeCommand -ArgumentList "`"$nextPath`"",'dev','--webpack','--hostname','127.0.0.1' -WorkingDirectory $frontendRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $projectRoot 'frontend.stdout.log') -RedirectStandardError (Join-Path $projectRoot 'frontend.stderr.log')
@{backend=$pythonProcess.Id;frontend=$nodeProcess.Id} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $projectRoot 'data\processes.json')
Write-Output "STARK: http://127.0.0.1:3000 (backend PID $($pythonProcess.Id), frontend PID $($nodeProcess.Id))"
