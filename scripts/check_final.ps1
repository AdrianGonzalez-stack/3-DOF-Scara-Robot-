<#
.SYNOPSIS
  Puerta antes de entregar: falla si en el informe o en la presentación quedan PENDING:*, figuras de
  SIMULATION/SYNTHETIC, datos simulados en el deck o huecos sin rellenar (autores, fecha, enlace…).
.EXAMPLE
  .\scripts\check_final.ps1
  .\scripts\check_final.ps1 -AllowSim tarea_montecarlo     # aceptar a propósito una figura de simulación
#>
param([string]$AllowSim = '', [switch]$AllowPlaceholders)
. "$PSScriptRoot\_common.ps1"
Assert-Venv
$a = @('-m', 'analysis.check_final')
if ($AllowSim) { $a += @('--allow-sim', $AllowSim) }
if ($AllowPlaceholders) { $a += '--allow-placeholders' }
& $Py @a
exit $LASTEXITCODE
