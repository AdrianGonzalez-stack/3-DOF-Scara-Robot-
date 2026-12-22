# Simulación y gemelo digital

Todo se puede probar sin hardware: los mismos programas de PC, la GUI y los scripts se conectan a un
simulador por `socket://127.0.0.1:7777` en lugar de a `COM5`.

## 1. Simuladores

| | SIL (`sim_native`) | Simulador Python (`pc/sim/fake_robot.py`) |
|---|---|---|
| Qué es | **El mismo firmware** (Robot, Axis, Shell, Trajectory...) compilado para el PC con la HAL simulada | Reimplementación en Python con el mismo protocolo y las mismas reglas |
| Planta | `SimPlant.cpp` | `pc/sim/plant.py` (mismo modelo) |
| Compilar | `pio run -e sim_native` (en `firmware/`; necesita gcc, ver `setup_pc.ps1`) | — |
| Para qué | validar el firmware real antes de subirlo | respaldo si no hay compilador; pruebas en proceso (deterministas y rápidas); `cal` no está |
| Arrancar | `.\scripts\run_sim.ps1` (SIL si compila, si no Python) · `-Kind fake` · `-Fast` (más rápido que el tiempo real; **el jog necesita tiempo real**) | |

Opciones del SIL: `--realtime --plant plant.ini --data carpeta --params fichero.bin --allow-no-home --trace traza.csv --seed N`.
`python -m sim.sil` arranca cualquiera de los dos con una **copia** de `firmware/data` (no modifica el repositorio).
La transcripción golden (`pc/tests/data/golden_transcript.txt`) se comprueba contra los dos.

## 2. Modelo de la planta (`pc/config/plant.yaml`)

Por eje: motor DC (R, L, Ke, Kt, inercia y rozamiento viscoso del rotor), reductora (relación, rendimiento),
transmisión (corona 64:21 en J1, correa en J3 — Relación de J3: 2,75 provisional (pestañas 44/16); 3,00 esperada (GT2 20/60). PENDING:t07 —, husillo en J2), inercia/masa de la carga (CAD,
ESTIMADA), rozamiento de Coulomb y estático, holgura, gravedad en Z, retardo de la correa, límites de
corriente del TB6612, encoder cuantizado y finales con histéresis y rebotes. Integración a 250 µs.

Valores ESTIMADOS o típicos de catálogo: se sustituyen con un ensayo real y `python -m analysis.fit_plant`.

## 3. Gemelo 3D (`pc/sim/twin.py`)

- **Colisiones**: nubes de puntos de la superficie del STEP (`pc/sim/assets/clouds.npz`) agrupadas por eslabón
  (`pc/config/link_map.yaml`); distancias mínimas con árboles KD (resolución ≈ 4 mm). `python -m sim.twin map`
  → `informe/figuras/mapa_colisiones.png`.
- **Mallas y visor**: `python -m sim.twin meshes` → STL por eslabón (`pc/sim/assets/*.stl`) y
  `pc/sim/viewer/robot_data.js`. Abre `pc/sim/viewer/index.html` en el navegador (necesita conexión para
  three.js): deslizadores θ1/d2/θ3, TCP y zona prohibida, y reproducción de trayectorias (cargar
  `pc/sim/viewer/trayectoria_demo.json`).

## 4. Tarea y Monte Carlo (`pc/sim/task_sim.py`)

`python -m sim.task_sim [--n 40]`: homing + `demo_stack.rbt` en el simulador Python en proceso; registra la
trayectoria, el tiempo de ciclo, el error del TCP en cada `grip` y la holgura con el CAD. Después repite la
tarea con la planta perturbada (rozamientos ±30 %, holguras ±50 %, inercias ±20 %, rendimiento ±10 %,
fuente 11,4–12,6 V). Resultados con los puntos de EJEMPLO dentro de la ventana de J1 de la tapa (D17;
`python -m sim.task_sim --n 40`, `informe/tablas/montecarlo_tarea.md`):

| Magnitud | Valor |
|---|---|
| Ejecuciones con éxito | 40 / 40 |
| Tiempo de ciclo | 202,4 ± 0,7 s (`speed 40`; el codo cambia de lado entre cubos y pila, D19) |
| Error del TCP al coger/soltar | máx. nominal 1,37 mm · p95 1,37 mm |
| TCP en la zona prohibida | 0 muestras |
| θ1 durante la tarea | 162°–186° (límites 157,6°–192,7°) |
| Holgura mínima con el CAD | 1,5 mm |

## 5. Trayectorias (`pc/analysis/trajectories.py`)

`movej` frente a `movel` entre c1 y c3 (EJEMPLO, +40 mm en z, 253 mm de recorrido): `movej` tarda 3,4 s y se
separa 28,8 mm de la recta. `movel` tarda 13,2 s y sigue la recta con 1,8 mm de error simulado. No lo limita la
velocidad cartesiana, sino la articular: el planificador escala el perfil con dq/ds a lo largo de la recta
(`informe/tablas/trayectorias.md`).

## 6. Regenerar todo

`.\scripts\run_analysis.ps1` (≈ 3 min): cinemática, espacio de trabajo, PID, homing/ISO, trayectorias, mapa de
colisiones y Monte Carlo. Resumen en `informe/tablas/run_all.md`. `-Quick` solo para comprobar que todo
funciona (sobrescribe el mapa y el Monte Carlo con versiones de baja resolución).

> Todo lo que sale de aquí es **SIMULACIÓN** (marca de agua en las figuras): sirve para preparar las pruebas
> y comparar estrategias, no sustituye a los ensayos reales.
