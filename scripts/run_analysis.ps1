<#
.SYNOPSIS
  Regenera las figuras y tablas del informe desde la simulación (pc\analysis\run_all.py).
.EXAMPLE
  .\scripts\run_analysis.ps1                  # completo (varios minutos)
  .\scripts\run_analysis.ps1 -Quick           # comprobación rápida (baja resolución: no usar para el informe)
  .\scripts\run_analysis.ps1 -Skip cad,montecarlo
  .\scripts\run_analysis.ps1 -Step datos\raw\20261101_escalon_j2.csv   # métricas de un ensayo REAL
#>
param([switch]$Quick, [string[]]$Skip, [string]$Step)
. "$PSScriptRoot\_common.ps1"
Assert-Venv
if ($Step) {
    Invoke-Checked $Py @('-m', 'analysis.step_metrics', (Resolve-Path $Step).Path, '--source', 'REAL') $Pc
    exit 0
}
$a = @('-m', 'analysis.run_all')
if ($Quick) { $a += '--quick' }
if ($Skip) { $a += @('--skip', ($Skip -join ',')) }
Invoke-Checked $Py $a $Pc
