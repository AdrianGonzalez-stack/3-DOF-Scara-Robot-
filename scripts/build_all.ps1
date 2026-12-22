<#
.SYNOPSIS
  Compila (sin subir) el firmware principal, las 12 apps de prueba t00..t11 y el simulador SIL.
.EXAMPLE
  .\scripts\build_all.ps1
  .\scripts\build_all.ps1 -Only robot,sim_native
#>
param([string[]]$Only)
. "$PSScriptRoot\_common.ps1"
Assert-Venv

$envs = @('robot', 't00_hello', 't01_motors', 't02_encoders', 't03_limits', 't04_motor_encoder_dir', 't05_gripper',
          't06_homing', 't07_calibration', 't08_pid_step', 't09_bluetooth', 't10_kinematics_hw', 't11_trajectory',
          't01b_pines', 't03b_identificar', 't12_z_ciclo', 't13_z_tope', 't14_j3_dinamica', 't15_dueto', 't16_servo_rango',
          'sim_native')
if ($Only) { $envs = $envs | Where-Object { $Only -contains $_ } }
$fail = @()
foreach ($e in $envs) {
    Write-Host "== pio run -e $e" -ForegroundColor Cyan
    Push-Location $Fw
    & $Pio run -e $e
    $rc = $LASTEXITCODE
    Pop-Location
    if ($rc -ne 0) { $fail += $e }
}
if ($fail) { Write-Host "Fallan: $($fail -join ', ')" -ForegroundColor Red; exit 1 }
Write-Host "Compilados $($envs.Count) entornos sin errores." -ForegroundColor Green
