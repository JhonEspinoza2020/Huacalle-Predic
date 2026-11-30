param([string]$OutputFolder='../private-data/entrega-resultados')
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$destination=[IO.Path]::GetFullPath((Join-Path $projectRoot $OutputFolder))
if(-not (Test-Path -LiteralPath $destination)){throw 'Prepare primero el directorio de resultados.'}
$evidence=Join-Path $destination 'physical_offline.json'
$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){
 @{status='bloqueado';reason='WINDOWS_ADMIN_REQUIRED';adapters_changed=$false} | ConvertTo-Json | Set-Content -LiteralPath $evidence -Encoding utf8
 Write-Output 'Prueba física bloqueada: ejecutar PowerShell como administrador. No se modificaron adaptadores.'
 exit 2
}
$active=@(Get-NetAdapter -Physical | Where-Object Status -eq 'Up')
if(-not $active.Count){throw 'No se detectaron adaptadores físicos activos; verificar entorno antes de probar.'}
$disabled=@()
try{
 foreach($adapter in $active){Disable-NetAdapter -Name $adapter.Name -Confirm:$false;$disabled+=$adapter.Name}
 $stillActive=@(Get-NetAdapter -Physical | Where-Object Status -eq 'Up')
 if($stillActive.Count){throw 'Sigue existiendo conectividad física activa.'}
 $env:HUACALLE_PHYSICAL_OFFLINE='1'
 Push-Location $projectRoot
 try{& '.venv/Scripts/python.exe' scripts/verify_delivery.py (Join-Path $destination 'functional-physical.json');if($LASTEXITCODE -ne 0){throw 'Falló el flujo funcional desconectado.'}}
 finally{Pop-Location}
 @{status='aprobado';physical_adapters_disabled=$disabled.Count;test='functional-physical.json'} | ConvertTo-Json | Set-Content -LiteralPath $evidence -Encoding utf8
}finally{
 foreach($adapterName in $disabled){Enable-NetAdapter -Name $adapterName -Confirm:$false}
 Remove-Item Env:HUACALLE_PHYSICAL_OFFLINE -ErrorAction SilentlyContinue
}
