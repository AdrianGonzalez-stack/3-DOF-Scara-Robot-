<#
.SYNOPSIS
  Abre la consola de enseñanza (Tkinter). Por defecto se conecta al simulador del 7777.
.EXAMPLE
  .\scripts\run_gui.ps1                         # simulador (arráncalo antes con run_sim.ps1)
  .\scripts\run_gui.ps1 -Port COM5              # robot real por USB
  .\scripts\run_gui.ps1 -Port COM7              # robot real por Bluetooth (puerto SPP)
#>
param([string]$Port = 'socket://127.0.0.1:7777')
. "$PSScriptRoot\_common.ps1"
Assert-Venv
Invoke-Checked $Py @('-m', 'gui.teach_pendant', '--port', $Port) $Pc
