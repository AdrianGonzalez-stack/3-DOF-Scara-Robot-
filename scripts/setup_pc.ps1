<#
.SYNOPSIS
  Crea el entorno de PC: venv en pc\.venv con las dependencias fijadas (+ CAD opcional).
.EXAMPLE
  .\scripts\setup_pc.ps1            # PC + PlatformIO + pruebas
  .\scripts\setup_pc.ps1 -Cad       # además cadquery/OCP (gemelo 3D y herramientas CAD)
.NOTES
  Necesita Python 3.11 (py -3.11). Para los entornos native/sim_native de PlatformIO hace falta
  gcc: winget install BrechtSanders.WinLibs.POSIX.UCRT (firmware\tools\native_env.py lo encuentra).
#>
param([switch]$Cad)
. "$PSScriptRoot\_common.ps1"

if (-not (Test-Path $Py)) {
    Write-Host "Creando venv en $Venv"
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) { & py -3.11 -m venv $Venv } else { & python -m venv $Venv }
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el venv (¿está instalado Python 3.11?)' }
}
Invoke-Checked $Py @('-m', 'pip', 'install', '--upgrade', 'pip')
Invoke-Checked $Py @('-m', 'pip', 'install', '-r', (Join-Path $Pc 'requirements.txt'))
Invoke-Checked $Py @('-m', 'pip', 'install', '-e', $Pc)
if ($Cad) { Invoke-Checked $Py @('-m', 'pip', 'install', '-r', (Join-Path $Pc 'requirements-cad.txt')) }

$gcc = Get-Command gcc -ErrorAction SilentlyContinue
if (-not $gcc) {
    $winlibs = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\BrechtSanders.WinLibs*\mingw64\bin\gcc.exe" -ErrorAction SilentlyContinue
    if (-not $winlibs) { Write-Warning 'No hay gcc: los tests nativos y el SIL no compilarán (winget install BrechtSanders.WinLibs.POSIX.UCRT)' }
}
Write-Host 'Entorno listo.' -ForegroundColor Green
