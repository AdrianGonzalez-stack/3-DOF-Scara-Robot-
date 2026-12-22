<#
.SYNOPSIS
  Sube al ESP32 el firmware principal o una app de prueba (t00..t11 y las de diagnóstico t01b, t03b, t12…t16) y abre el monitor serie.
  ¡MUEVE HARDWARE! Solo con el robot montado, la fuente de 12 V a mano y la guía docs/GUIA_PRUEBAS.md.
.EXAMPLE
  .\scripts\flash_test.ps1 -Env t00_hello -Port COM5
  .\scripts\flash_test.ps1 -Env robot -Port COM5 -Fs      # además sube firmware\data (LittleFS)
.NOTES
  Pide confirmación escrita antes de subir. Orden recomendado: t00 → t11 (cada uno valida lo que usa el siguiente).
#>
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('robot', 't00_hello', 't01_motors', 't02_encoders', 't03_limits', 't04_motor_encoder_dir', 't05_gripper',
                 't06_homing', 't07_calibration', 't08_pid_step', 't09_bluetooth', 't10_kinematics_hw', 't11_trajectory',
                 't01b_pines', 't03b_identificar', 't12_z_ciclo', 't13_z_tope', 't14_j3_dinamica', 't15_dueto', 't16_servo_rango')]
    [string]$Env,
    [Parameter(Mandatory = $true)][string]$Port,
    [switch]$Fs,
    [switch]$NoMonitor
)
. "$PSScriptRoot\_common.ps1"
Assert-Venv

$moves = $Env -notin @('t00_hello', 't02_encoders', 't03_limits', 't03b_identificar', 't09_bluetooth', 't16_servo_rango')
Write-Host "Vas a subir '$Env' a $Port." -ForegroundColor Yellow
if ($moves) {
    Write-Host 'Esta prueba MUEVE MOTORES. Antes de seguir:' -ForegroundColor Yellow
    Write-Host '  - robot sujeto y zona despejada; mano en el interruptor de la fuente de 12 V'
    Write-Host '  - los drivers no tienen desconexión por software (STBY a VCC): la parada real es cortar los 12 V'
    Write-Host '  - Z subida a mano si está baja y sin calibrar (zona de choque de los motores)'
}
$ok = Read-Host "Escribe SUBIR para continuar"
if ($ok -cne 'SUBIR') { Write-Host 'Cancelado.'; exit 1 }

Push-Location $Fw
try {
    & $Pio run -e $Env -t upload --upload-port $Port
    if ($LASTEXITCODE -ne 0) { throw 'falló la subida' }
    if ($Fs -and $Env -eq 'robot') {
        & $Pio run -e robot -t uploadfs --upload-port $Port
        if ($LASTEXITCODE -ne 0) { throw 'falló la subida del sistema de ficheros' }
    }
    if (-not $NoMonitor) { & $Pio device monitor -p $Port -b 115200 }
} finally { Pop-Location }
