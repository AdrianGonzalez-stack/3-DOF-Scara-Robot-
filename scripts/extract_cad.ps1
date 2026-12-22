<#
.SYNOPSIS
  Vuelve a extraer del CAD la geometría y regenera lo que depende de ella.
  Úsalo cuando cambie cad\As_Base_STEP.stp (exportado de Solid Edge).
.DESCRIPTION
  1. cad_tools.extract_kinematics -> docs\cad\medidas_cad.md/.json, nubes del gemelo
  2. cad_tools.export_geometry   -> pc\config\geometry.yaml (y comprobación con firmware\include\geometry.h)
  3. analysis.kinematics_derivation -> docs\KINEMATICS.md, casos compartidos de prueba
  4. sim.twin meshes             -> mallas y datos del visor 3D (pc\sim\viewer)
  Al final ejecuta test_coherence: si geometry.h no coincide, hay que actualizarlo a mano.
.EXAMPLE
  .\scripts\extract_cad.ps1
  .\scripts\extract_cad.ps1 -Fast -NoMeshes
#>
param([switch]$Fast, [switch]$NoMeshes)
. "$PSScriptRoot\_common.ps1"
Assert-Venv
& $Py -c "import cadquery" 2>$null
if ($LASTEXITCODE -ne 0) { throw 'Falta cadquery: .\scripts\setup_pc.ps1 -Cad' }

$ek = @('-m', 'cad_tools.extract_kinematics')
if ($Fast) { $ek += '--fast' }
Invoke-Checked $Py $ek $Pc
Invoke-Checked $Py @('-m', 'cad_tools.export_geometry') $Pc
Invoke-Checked $Py @('-m', 'analysis.kinematics_derivation') $Pc
if (-not $NoMeshes) { Invoke-Checked $Py @('-m', 'sim.twin', 'meshes') $Pc }
Push-Location $Pc
& $Py -m pytest -q tests\test_coherence.py tests\test_kinematics.py
$rc = $LASTEXITCODE
Pop-Location
if ($rc -ne 0) { Write-Host 'La geometría extraída no coincide con firmware\include\geometry.h: revisa y actualiza.' -ForegroundColor Red; exit 1 }
Write-Host 'CAD extraído y coherente.' -ForegroundColor Green
