# Rutas comunes de los scripts (se carga con: . "$PSScriptRoot\_common.ps1")
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
$Pc = Join-Path $Root 'pc'
$Fw = Join-Path $Root 'firmware'
$Venv = Join-Path $Pc '.venv'
$Py = Join-Path $Venv 'Scripts\python.exe'
$Pio = Join-Path $Venv 'Scripts\pio.exe'
# Salida de las herramientas en UTF-8 (tildes en consola y en los ficheros)
$env:PYTHONUTF8 = '1'
[Console]::OutputEncoding = [Text.Encoding]::UTF8

function Assert-Venv {
    if (-not (Test-Path $Py)) { throw "No existe $Py. Ejecuta antes scripts\setup_pc.ps1" }
}

function Invoke-Checked([string]$Exe, [string[]]$Arguments, [string]$Where = $Root) {
    Push-Location $Where
    try {
        & $Exe @Arguments
        if ($LASTEXITCODE -ne 0) { throw "falló: $Exe $($Arguments -join ' ') (código $LASTEXITCODE)" }
    } finally { Pop-Location }
}
