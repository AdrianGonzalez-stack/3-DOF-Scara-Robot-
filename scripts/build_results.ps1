<#
.SYNOPSIS
  Comando único: regenera todas las tablas y figuras del informe y de la presentación a partir de datos\raw.
  Lo que tenga datos REALES sale con etiqueta REAL; lo que no, sale de la simulación con etiqueta SIMULATION.
  Nunca mezcla las dos en una misma figura. Al final reconstruye el deck y, si existe, el informe.
.EXAMPLE
  .\scripts\build_results.ps1            # simulación completa (~3 min) + datos reales + deck + informe
  .\scripts\build_results.ps1 -Fast      # sin el mapa de colisiones ni el Monte Carlo (más rápido)
  .\scripts\build_results.ps1 -NoSim     # solo los datos reales (deja la simulación como está)
.NOTES
  Convención de archivos de datos reales: docs\RUNBOOK_MEDIDAS.md. Fuentes usadas: informe\tablas\fuentes.json.
#>
param([switch]$Fast, [switch]$NoSim, [switch]$NoDeck, [switch]$NoReport)
. "$PSScriptRoot\_common.ps1"
Assert-Venv
$a = @('-m', 'analysis.build_results')
if ($Fast) { $a += '--fast' }
if ($NoSim) { $a += '--no-sim' }
if ($NoDeck) { $a += '--no-deck' }
if ($NoReport) { $a += '--no-report' }
Invoke-Checked $Py $a $Pc
