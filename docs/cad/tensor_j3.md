# Tensor de la correa de J3

> **Versión recomendada: v2** (`cad/Tensor_J3_v2/`, `pc/cad_tools/design/tensor_j3_v2.py`): dos rodamientos 8 × 22 en S sobre el
> ramal inferior. No recorta J3, usa los mismos agujeros y soportes del mismo tipo.
>
> | ajuste (hacia −y) | correa | polea 16 |
> |---|---|---|
> | +4 mm | 295,6 mm (montaje) | 140° |
> | 0 | 299,9 mm | 129° |
> | −2 mm | 302,5 mm | 124° |
>
> Rodillo O (lomo, fijo) en (−138; 16); rodillo I (dientes, regulable) en (−112; 21). Imprimir: 2 soportes, 2 bujes y 2 anillos.
> Tornillería: 4 × M4 × 15 + 4 tuercas y 2 × M4 × 30 + 2 tuercas + 4 arandelas. Validación: sin interferencias; 1,8 mm del soporte
> superior al antebrazo, 2,7 mm del inferior y 0,75 mm del lomo de la correa al antebrazo en −117°. El contacto del lado negativo
> sigue en −118°: el final MIN debe disparar antes.
>
> Ensamblajes de J3 con la correa modelada: `cad/Tensor_J3_v2/Ensamblaje/J3_ensamblaje_q3_*.stp` (q3 = 0°, −117° y +115°).
> Contacto de la correa con el antebrazo: −118° y +116,5°.
>
> Montaje: tuercas en las patas; soporte inferior al suelo; soporte superior a `Codo_superior`; rodamiento, buje y anillo de cada
> rodillo; correa en las poleas con O por fuera del lazo e I por dentro; cerrar y pasar los M4 × 30 de arriba abajo (cabezas bajo el
> techo: llave Allen corta por el lado abierto del codo); empujar I hacia fuera del lazo y apretar. TODO(HW): comprobar ese acceso.
>
> Lo que sigue describe la v1 (un rodamiento 17 × 30), que recorta J3 a unos −102°.

Generador: `pc/cad_tools/design/tensor_j3.py` (`--validate`, `--export <carpeta>`).
Archivos: `cad/Tensor_J3/` (`Imprimir/`: 4 STEP orientados sobre la cama; `Ensamblaje/`: las piezas en la pose del robot).

## 1. Por qué hace falta

La distancia entre ejes es fija (104,85 mm). El CAD tiene la zona dentada de las poleas en Ø12 y Ø37,5 (16 y 44 son las
pestañas), lo que corresponde a GT2 20/60 dientes: la correa necesaria mide 291,2 mm. La correa disponible mide unos 298 mm por
la línea de paso (29,2 cm por dentro de los dientes), es decir, 300 mm nominales. TODO(verificar): 150 dientes en la correa y
20/60 en las poleas.

## 2. Solución

Un rodamiento 17 × 30 (`BEARING_W` = 7 mm, TODO(verificar con calibre)) por dentro del ramal superior, en (−110; 43), empuja la
correa hacia fuera. Se fija sin taladrar a las dos parejas de agujeros Ø4,3 de `Codo` y `Codo_superior`.

Esas parejas están desplazadas unos 1,8 mm entre sí en el CAD. Por eso hay dos soportes, cada uno con los agujeros de su pieza, y
solo se unen por el eje del rodillo. La correa pasa entre los dos soportes.

| ajuste en la ranura | longitud de correa | abrazamiento polea 16 |
|---|---|---|
| −4 mm | 297,1 mm (montaje) | 131° |
| 0 | 300,4 mm | 123° |
| +2 mm | 302,3 mm | 120° |
| +4 mm | 304,3 mm | 117° |

## 3. Piezas e impresión

| pieza | cant. | orientación |
|---|---|---|
| Soporte superior | 1 | placa sobre la cama |
| Soporte inferior | 1 | placa sobre la cama |
| Buje | 1 | resalte sobre la cama |
| Anillo | 1 | plano |

Tornillería: 4 × M4 × 16 + 4 tuercas M4 (fijación a suelo y techo) y 1 × M4 × 30 + tuerca + 2 arandelas (eje del rodillo).

## 4. Montaje

1. Meter las 4 tuercas M4 por las ranuras de las patas.
2. Atornillar el soporte inferior al suelo desde abajo y el superior a `Codo_superior` desde arriba (M4 × 16, en el rebaje Ø10).
3. Montar el rodamiento en el buje y poner el anillo encima.
4. Poner la correa en las poleas y dejar el rodillo dentro del lazo, sobre la ranura del soporte inferior.
5. Cerrar `Codo_superior`, pasar el M4 × 30 por las dos ranuras y el buje, y apretar poco.
6. Empujar el rodillo hacia fuera hasta tensar la correa y apretar.

## 5. Límite de J3 (TODO(HW))

El rodillo acerca el ramal superior al antebrazo por el lado negativo: con 1,5 mm de holgura, J3 queda en **−102° … +113°**, frente
a −117° … +115°. Se conservan todos los puntos de `firmware/data/points.csv`.

El firmware hace el homing en el final MIN por defecto (`homeDir = -1`) y la calibración recorre los dos finales. Si el final
MIN de J3 sigue disparando cerca de −117°, la correa toca el antebrazo. Antes de mover J3 con el tensor hay que hacer que ese
final dispare hacia −100°, con un suplemento en el punto en que su palanca toca el codo, y actualizar `pc/config/geometry.yaml:46`.

Sin modificar la palanca, el ramal superior toca el antebrazo a **−105°** (a −118° sin tensor). El lado positivo no cambia: +115,5°.
Ensamblajes de J3 con la correa modelada: `cad/Tensor_J3/Ensamblaje/J3_ensamblaje_q3_*.stp` (q3 = 0°, +51° y −105°).

## 6. Validación (`tensor_j3.py --validate`)

- Sin interferencias con `Codo`, `Codo_superior`, `Cobertura_Codo`, motor, soporte del motor ni poleas en todo el ajuste. El único
  contacto es el apoyo plano de las patas en el techo.
- Antebrazo en todo el giro (−117° … +115°): 1,8 mm al soporte superior y 2,7 mm al inferior.
- La correa no se valida con sólidos: no está modelada. Su recorrido se calcula con tangentes.
