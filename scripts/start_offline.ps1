param([switch]$Open)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$pythonPath=Join-Path $projectRoot '.venv\Scripts\python.exe'
$v3Python=Join-Path $projectRoot '.venv-v3\Scripts\python.exe'
$modelPath=Join-Path $projectRoot 'backend-sidecar\private\v3\model.joblib'
foreach($required in @($pythonPath,$v3Python,$modelPath,(Join-Path $projectRoot 'dist\index.html'))){
 if(-not (Test-Path -LiteralPath $required)){throw "Falta un componente local: $required. Consulte docs/entrega/09_Manual_Demostracion.md"}
}
$env:PREDICTEDU_AUTH='1'
$env:SIAGIE_V3_PYTHON=$v3Python
if(-not (Get-NetTCPConnection -State Listen -LocalPort 5000 -ErrorAction SilentlyContinue)){
 Start-Process -FilePath $pythonPath -ArgumentList 'backend-sidecar/app.py' -WorkingDirectory $projectRoot -WindowStyle Hidden | Out-Null
}
if(-not (Get-NetTCPConnection -State Listen -LocalPort 1420 -ErrorAction SilentlyContinue)){
 Start-Process -FilePath (Get-Command node.exe).Source -ArgumentList @('node_modules/vite/bin/vite.js','preview','--host','127.0.0.1','--port','1420','--strictPort') -WorkingDirectory $projectRoot -WindowStyle Hidden | Out-Null
}
Write-Output 'Acceso local: http://127.0.0.1:1420/ (use su cuenta institucional).'
$ready=$false
for($attempt=0;$attempt -lt 20;$attempt++){
 try{
  $status=Invoke-RestMethod -Uri 'http://127.0.0.1:5000/api/status' -TimeoutSec 1
  $page=Invoke-WebRequest -Uri 'http://127.0.0.1:1420/' -TimeoutSec 1
  if($status.status -eq 'ok' -and $page.StatusCode -eq 200){$ready=$true;break}
 }catch{}
 Start-Sleep -Milliseconds 200
}
if(-not $ready){throw 'Los servicios no respondieron. Compruebe puertos 5000/1420 y configuración local.'}
Write-Output 'Backend e interfaz responden correctamente.'
if($Open){Start-Process 'http://127.0.0.1:1420/'}
