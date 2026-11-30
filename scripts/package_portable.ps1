param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$stage = Join-Path (New-Item -ItemType Directory -Path $OutputDirectory -Force).FullName 'Huacalle-Predic'
if (Test-Path -LiteralPath $stage) { throw 'Use un directorio de salida nuevo.' }
function Copy-Tree($source, $target, $extra) {
    & robocopy $source $target /E /NFL /NDL /NJH /NJS /NP @extra
    if ($LASTEXITCODE -ge 8) { throw "Error copiando $source" }
}
foreach ($pair in @(@('.venv','python'), @('.venv-v3','python-v3'))) {
    $venv = Join-Path $root $pair[0]
    $pythonBase = & (Join-Path $venv 'Scripts/python.exe') -c 'import sys; print(sys.base_prefix)'
    if ($LASTEXITCODE -ne 0) { throw 'Entorno Python no disponible.' }
    $target = Join-Path $stage $pair[1]
    Copy-Tree $pythonBase $target @('/XD','site-packages','__pycache__','tcl','Tools','Scripts','include','libs','/XF','*.pyc')
    Copy-Tree (Join-Path $venv 'Lib/site-packages') (Join-Path $target 'Lib/site-packages') @('/XD','__pycache__','/XF','*.pyc')
}
Copy-Tree (Join-Path $root 'dist') (Join-Path $stage 'dist') @()
$backend = Join-Path $stage 'backend-sidecar'
Copy-Tree (Join-Path $root 'backend-sidecar') $backend @('/XD','private','uploads','__pycache__','/XF','*.db*','*.joblib','*.pkl','*.pyc')
$modelDir = (New-Item -ItemType Directory -Path (Join-Path $backend 'private/demo120') -Force).FullName
foreach ($file in 'model.json','model.joblib') {
    Copy-Item -LiteralPath (Join-Path $root "backend-sidecar/private/demo120/$file") -Destination $modelDir
}
$scripts = (New-Item -ItemType Directory -Path (Join-Path $stage 'scripts') -Force).FullName
foreach ($file in 'portable_demo.py','prepare_academic_demo.py') {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $scripts
}
foreach ($file in 'Abrir Huacalle-Predic.cmd','LEEME.txt') {
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot "portable/$file") -Destination $stage
}
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'portable/Estudiantes_Nuevos.xlsx') -Destination $stage
if (-not $env:HUACALLE_PACKAGE_DEMO_PASSWORD) { throw 'Configure HUACALLE_PACKAGE_DEMO_PASSWORD.' }
& (Join-Path $stage 'python/python.exe') -I (Join-Path $scripts 'portable_demo.py') --prepare-only
if ($LASTEXITCODE -ne 0) { throw 'No se pudo preparar la base ficticia.' }
$zip = Join-Path (Split-Path -Parent $stage) 'Huacalle-Predic-Windows-Demo.zip'
& tar.exe -a -cf $zip --exclude 'Huacalle-Predic/backend-sidecar/private/backups' -C (Split-Path -Parent $stage) 'Huacalle-Predic'
if ($LASTEXITCODE -ne 0) { throw 'No se pudo generar el ZIP.' }
Get-Item -LiteralPath $zip
