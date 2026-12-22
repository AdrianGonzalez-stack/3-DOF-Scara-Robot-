<#
.SYNOPSIS
  Pruebas del servo SG90 SUELTO con la app t16_servo_rango, por fases. Cada fase deja su registro en
  datos\raw\<fecha>_servo\. El servo no tiene realimentación: en cada fase hay que mirar el brazo.
.PARAMETER Fase
  subir     compila y sube t16_servo_rango (no mueve nada: el servo no recibe señal hasta la primera orden)
  vive      ¿se mueve? centro -> 1000 -> 2000 -> centro con rampa (unos 45° a cada lado del centro)
  salto     lo mismo sin rampa (como el ensayo del 08/12/2026): si con rampa va y con salto no, es la alimentación
  escalera  del centro a 2500 y luego a 500 µs en pasos de 50 µs cada 1,2 s, diciendo cada pulso:
            apuntar el último pulso de cada lado en el que el brazo todavía se movió
  barrido   ida y vuelta lenta entre las marcas min y max (o 1000-2000 si no hay marcas)
  off       deja el servo sin señal
.EXAMPLE
  .\scripts\consola\servo_pruebas.ps1 -Port COM12 -Fase subir
  .\scripts\consola\servo_pruebas.ps1 -Port COM12 -Fase vive
#>
param(
    [Parameter(Mandatory = $true)][string]$Port,
    [Parameter(Mandatory = $true)][ValidateSet('subir', 'vive', 'salto', 'escalera', 'barrido', 'off')][string]$Fase
)
. "$PSScriptRoot\..\_common.ps1"
Assert-Venv

if ($Fase -eq 'subir') {
    & "$PSScriptRoot\subir.ps1" -Env t16_servo_rango -Port $Port
    exit $LASTEXITCODE
}
$dir = "datos\raw\$(Get-Date -Format 'yyyy-MM-dd')_servo"
$cmds = switch ($Fase) {
    'vive'     { @('info', 'v 800', 'c', '@2', 'u 1000', '@2.5', 'u 2000', '@3', 'c', '@2', 'info') }
    'salto'    { @('info', 'v 0', 'c', '@1.5', 'u 1000', '@1.5', 'u 2000', '@1.5', 'u 1000', '@1.5', 'u 2000', '@1.5', 'c', '@1.5', 'v 800', 'info') }
    'escalera' { @('info', 'v 800', 'p 50', 'esc 500 2500 1.2', '@62', 'info') }
    'barrido'  { @('info', 'v 400', 'b', '@30', 'v 800', 'c', '@2') }
    'off'      { @('off', 'info') }
}
$send = Join-Path $PSScriptRoot 'send.py'
Invoke-Checked $Py (@($send, $Port, '--log', "$dir\t16_$Fase.log") + $cmds) $Root
