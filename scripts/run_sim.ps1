<#
.SYNOPSIS
  Arranca el simulador en socket://127.0.0.1:<Port> (por defecto el SIL del firmware; si no
  compila, el simulador Python). En tiempo real salvo -Fast.
.EXAMPLE
  .\scripts\run_sim.ps1                    # SIL en el 7777
  .\scripts\run_sim.ps1 -Kind fake -AllowNoHome
  # en otra consola:  .\scripts\run_gui.ps1   o   pc\.venv\Scripts\python -m robotctl send ping
#>
param([ValidateSet('auto', 'sil', 'fake')][string]$Kind = 'auto', [int]$Port = 7777, [switch]$AllowNoHome, [switch]$Fast)
. "$PSScriptRoot\_common.ps1"
Assert-Venv

$a = @('-m', 'sim.sil', '--kind', $Kind, '--port', "$Port")
if (-not $Fast) { $a += '--realtime' }   # el jog con hombre muerto (300 ms) necesita tiempo real
if ($AllowNoHome) { $a += '--allow-no-home' }
Invoke-Checked $Py $a $Pc
