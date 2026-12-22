<#
.SYNOPSIS
  Ejecuta todas las pruebas sin hardware: tests nativos del firmware (Unity) y pytest del PC.
.EXAMPLE
  .\scripts\test_all.ps1             # todo menos las pruebas lentas
  .\scripts\test_all.ps1 -Slow       # incluye Monte Carlo
  .\scripts\test_all.ps1 -NoFirmware # solo pytest
#>
param([switch]$Slow, [switch]$NoFirmware)
. "$PSScriptRoot\_common.ps1"
Assert-Venv

$rc = 0
if (-not $NoFirmware) {
    Write-Host '== Firmware: pio test -e native' -ForegroundColor Cyan
    Push-Location $Fw; & $Pio test -e native; if ($LASTEXITCODE -ne 0) { $rc = 1 }; Pop-Location
    Write-Host '== Firmware: pio run -e sim_native (SIL para pytest)' -ForegroundColor Cyan
    Push-Location $Fw; & $Pio run -e sim_native; if ($LASTEXITCODE -ne 0) { $rc = 1 }; Pop-Location
}
Write-Host '== PC: pytest' -ForegroundColor Cyan
$args_ = @('-m', 'pytest', '-q')
if (-not $Slow) { $args_ += @('-m', 'not slow') }
Push-Location $Pc; & $Py @args_; if ($LASTEXITCODE -ne 0) { $rc = 1 }; Pop-Location

if ($rc -eq 0) { Write-Host 'Todas las pruebas pasan.' -ForegroundColor Green } else { Write-Host 'Hay pruebas que fallan.' -ForegroundColor Red }
exit $rc
