param([switch]$Restart)
$ErrorActionPreference='Stop'
$projectPath=Split-Path -Parent $PSScriptRoot
$pythonPath=Join-Path $projectPath '.venv/Scripts/python.exe'
$nodePath=(Get-Command node.exe).Source
$env:PREDICTEDU_DB_PATH=Join-Path $projectPath 'backend-sidecar/private/demo-entrega/demo.db'
$env:PREDICTEDU_AUTH='1'
$env:SIAGIE_LIVE_DEMO_USER='demo_en_vivo'
New-Item -ItemType Directory -Path (Join-Path $projectPath 'tmp') -Force | Out-Null
if(-not(Test-Path (Join-Path $projectPath 'dist/index.html'))){throw 'Falta la compilación local. Ejecute npm.cmd run build.'}
foreach($port in 5000,1420){
    $listener=Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
    if($listener -and $Restart){
        $owned=Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
        if(($port -eq 5000 -and $owned.CommandLine -notmatch 'backend-sidecar/app\.py') -or ($port -eq 1420 -and $owned.CommandLine -notmatch 'vite')){throw "El puerto $port pertenece a otro programa."}
        Stop-Process -Id $owned.ProcessId
    }elseif($listener){continue}
    if($port -eq 5000){
        Start-Process -FilePath $pythonPath -ArgumentList 'backend-sidecar/app.py' -WorkingDirectory $projectPath -WindowStyle Hidden -RedirectStandardOutput (Join-Path $projectPath 'tmp/course-backend.log') -RedirectStandardError (Join-Path $projectPath 'tmp/course-backend-error.log') | Out-Null
    }else{
        Start-Process -FilePath $nodePath -ArgumentList @('node_modules/vite/bin/vite.js','preview','--host','127.0.0.1','--port','1420','--strictPort') -WorkingDirectory $projectPath -WindowStyle Hidden -RedirectStandardOutput (Join-Path $projectPath 'tmp/course-ui.log') -RedirectStandardError (Join-Path $projectPath 'tmp/course-ui-error.log') | Out-Null
    }
}
Write-Output 'Huacalle-Predic: http://127.0.0.1:1420/ (procesamiento y datos locales).'
