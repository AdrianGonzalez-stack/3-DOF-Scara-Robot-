<#
.SYNOPSIS
  Muestra en directo datos\raw\consola\sesion.log: en verde lo que se envía a la placa, en blanco lo que responde.
  Solo lectura; las órdenes se mandan con scripts\consola\send.py.
.EXAMPLE
  Start-Process powershell -ArgumentList '-NoExit','-ExecutionPolicy','Bypass','-File','scripts\consola\visor.ps1'
#>
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$host.UI.RawUI.WindowTitle = 'ESP32 - registro en directo (solo lectura)'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$log = Join-Path $root 'datos\raw\consola\sesion.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
if (-not (Test-Path $log)) { New-Item -ItemType File $log | Out-Null }
Write-Host 'Registro en directo: en VERDE lo que se envía a la placa, en blanco lo que responde.' -ForegroundColor Cyan
Get-Content $log -Wait -Tail 30 -Encoding UTF8 | ForEach-Object {
    if ($_ -match ' >>> ') { Write-Host $_ -ForegroundColor Green }
    elseif ($_ -match ' FAIL |error|ERROR') { Write-Host $_ -ForegroundColor Red }
    elseif ($_ -match ' PASS ') { Write-Host $_ -ForegroundColor Yellow }
    else { Write-Host $_ }
}
