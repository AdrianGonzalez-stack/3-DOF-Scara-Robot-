"""The eight data plots of 13/12/2026 in slide format (16:9) with English labels.

    pc\\.venv\\Scripts\\python.exe -X utf8 -B docs\\presentacion\\v2\\assets\\graficas\\scripts\\s_13dic.py

Same code and data as docs/imagenes_2026-12-13/graficas/scripts/g_apilado.py, g_movel.py and g_homing.py
(composition of es/, labels of en/).  See slide_comun.py.
"""
import slide_comun as sc

a = sc.run_existing("g_apilado.py")
for f in ("fig_axes", "fig_xy", "fig_error", "fig_compare", "fig_speed"):
    a[f]()
m = sc.run_existing("g_movel.py")
m["fig_line"]()
m["fig_triangle"]()
h = sc.run_existing("g_homing.py")
h["fig"]()
