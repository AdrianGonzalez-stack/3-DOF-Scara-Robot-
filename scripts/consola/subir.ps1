<#
.SYNOPSIS
  Sube una app de prueba (o el firmware) SIN abrir monitor y SIN pedir confirmación. Pensado para que lo lance
  Claude Code después de que el usuario lo haya pedido. Para uso manual está scripts\flash_test.ps1.
.PARAMETER SinFinales
  OBSOLETO desde el 08/11/2026: LIMIT_ACTIVE_LOW = 1 ya es el valor por defecto de config.h (los finales reales dan
  pulsado = BAJO). Los finales sin conectar se leen como «no pulsado» con o sin este parámetro. Se mantiene para
  no romper órdenes antiguas; no cambia nada.
.EXAMPLE
  .\scripts\consola\subir.ps1 -Env t12_z_ciclo -Port COM12
#>
param(
    [Parameter(Mandatory = $true)][string]$Env,
    [Parameter(Mandatory = $true)][string]$Port,
    [switch]$SinFinales
)
. "$PSScriptRoot\..\_common.ps1"
Assert-Venv
if ($SinFinales) {
    Write-Host '-SinFinales ya no hace nada: LIMIT_ACTIVE_LOW = 1 es el valor por defecto (config.h)' -ForegroundColor Yellow
}
Remove-Item Env:PLATFORMIO_BUILD_FLAGS -ErrorAction SilentlyContinue
Invoke-Checked $Pio @('run', '-e', $Env, '-t', 'upload', '--upload-port', $Port) $Fw
