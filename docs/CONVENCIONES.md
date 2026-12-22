# Convenciones

## Unidades
- Longitudes en **mm**, ángulos en **grados** en toda interfaz (protocolo, ficheros, GUI). Radianes solo dentro del cálculo.
- Tiempos en **ms** en el protocolo (`wait`, `pwm`, `stream`) y en **s** en el análisis.
- PWM (`duty`) adimensional en [−1, 1].

## Sistema de referencia (D04)
- Origen: eje de J1, en el centro de `PlatoBase`, 68 mm por encima del apoyo de la base.
- **Z hacia arriba**, X hacia el motor de J1 (lado del piñón), Y = Z × X. Visto desde arriba, antihorario positivo.
- **θ1**: ángulo del vector J1→J3 respecto a +X. **d2**: altura del carro Z sobre su posición más baja del CAD.
  **θ3**: ángulo del vector J3→TCP respecto al eslabón 1.
- **TCP**: eje del piñón de la pinza, a la altura de la punta de los dedos (D05). z_TCP = z0 + d2 con z0 = −40,6 mm.
- φ = θ1 + θ3 (orientación de la pinza en planta). Codo `+` si θ3 ≥ 0.
- Tabla DH y matrices: `docs/KINEMATICS.md`.

## Sentidos positivos de cada eje
| Eje | Positivo | Final MIN (home) | Final MAX |
|---|---|---|---|
| J1 | antihorario visto desde arriba | «J1 inicio» | «J1 fin» |
| J2 | hacia arriba | «J2 abajo» | «J2 arriba» |
| J3 | antihorario visto desde arriba | «J3 inicio» | «J3 fin» |

PWM positivo → cuentas positivas → movimiento en el sentido positivo (se ajusta con `motdir`/`encdir`, t04).

## Nombres
- Ejes `j1 j2 j3` en el protocolo y los ficheros; «J1 J2 J3» en el texto.
- Puntos y programas: 1–15 caracteres `[A-Za-z0-9_]`.
- Identificadores del código en inglés; comentarios, mensajes y documentación en español.
- Ficheros de datos: `datos/raw/AAAAMMDD_HHMMSS_<nombre>.csv` (robotctl), `datos/puntos/`.

## Marcas en el código y los documentos
| Marca | Significado |
|---|---|
| `TODO(HW)` | valor que no está en el CAD; se mide en el robot (`docs/PENDIENTES_HW.md`) |
| `EJEMPLO` | valor provisional para poder probar (puntos, homeoff de J1/J3...) |
| `ESTIMADO` / `EST` / `TIP` | modelo de la planta: estimado o valor típico de catálogo |
| `TODO(verificar con calibre)` | cota de una pieza diseñada que hay que medir antes de imprimir |
| `[clave]` | en `geometry.h`/`geometry.yaml`: fila de `docs/cad/medidas_cad.md` de la que sale el valor |

## Origen de figuras y tablas
`SIM` (simulación), `SINTÉTICO` (datos inventados para probar un script) o `REAL`. Las que no son `REAL`
llevan marca de agua (`pc/analysis/style.py`).

## Formatos de fichero
- Puntos (`points.csv`): `nombre,j1_deg,j2_mm,j3_deg,pinza_deg` (pinza opcional); `#` comentario.
- Programas (`.rbt`): ver `docs/PROTOCOLO.md` §4.
- Parámetros (`robotctl params pull`): una orden `set` por línea.
- Telemetría: `D,t_ms,q1,q2,q3,r1,r2,r3,u1,u2,u3,x,y,z,state`.

## Código
- Firmware: C++17, `-Wall -Wextra -Werror`; en la tarea de control, sin `delay`, sin heap, sin `String` y sin `printf`.
- Python 3.11, rutas con `pathlib`, ficheros en UTF-8.
- Scripts de Windows en PowerShell 5.1 (`scripts/*.ps1`, UTF-8 **con** BOM).
