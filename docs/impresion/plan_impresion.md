# Plan de impresión del robot SCARA

Generado por `pc/cad_tools/impresion/plan_impresion.py`, que lamina con la CLI de Bambu Studio 2.03. Total: **12 platos, 69 h y 2,02 kg de PETG**.

- **Material y perfil base:** todo en PETG genérico, capa 0,20 mm, boquilla 0,4, PEI texturizada y perfil de Bambu «0.20mm Standard».
- **Impresoras:** P1S (256 × 256) para todo, salvo el codo y la tapa del codo (310 mm), que necesitan una impresora de cama ≥ 320 mm (laminados para la Bambu H2S, 340 × 320). Si solo hay P1S, se puede encargar esas dos piezas a un servicio de impresión.
- **Platos ya laminados** (listos para enviar a la impresora): `cad/Impresion/Platos/*.3mf`. Los STL orientados están en `cad/Impresion/STL/`.

## Perfiles por función

| Perfil | Para qué | Perímetros | Relleno | Capas sup./inf. | Soportes | Por qué |
|---|---|---|---|---|---|---|
| **A** | Estructural grande | 3 | 10 % gyroid | 4 | árbol (auto) | mucho volumen y carga repartida: la rigidez la dan los perímetros y las caras; relleno bajo para no gastar 1 kg en la base |
| **B** | Platos y soportes | 4 | 25 % gyroid | 5 | árbol (auto) | aprietan rodamientos y llevan tornillos y tuercas cautivas: más perímetros alrededor de cada agujero |
| **C** | Engranajes | 6 | 60 % gyroid | 6 | no | con 6 perímetros los dientes salen macizos; el relleno alto evita que el cubo ceda al apretar |
| **D** | Pequeñas de precisión | 4 | 40 % gyroid | 5 | no | piezas pequeñas: casi todo es perímetro; el 40 % da rigidez en tornillos y ejes |

## Orden de los platos

Se imprimen en el orden en que se necesitan al montar (`docs/montaje/Montaje_SCARA.pdf`). El plato P01 lleva la galga del brazo del servo: según el bolsillo que encaje, se elige la variante del piñón de la pinza que va en el plato de los engranajes.

| Plato | Perfil | Impresora | Piezas | Tiempo | PETG | Archivo |
|---|---|---|---|---|---|---|
| **P01** | D | P1S | Soporte superior del tensor J3, Soporte inferior del tensor J3, 2 × Mordaza, Galga del brazo del servo, Suplementos del brazo (6), Tapa de la pinza, 2 × Buje del rodillo tensor, 2 × Anillo del rodillo tensor | 3,1 h | 86 g | `perfil_D_P1S.3mf` (plato 1) |
| **P02** | A | P1S | Base | 15,0 h | 550 g | `perfil_A_P1S_m1.3mf` (plato 1) |
| **P03** | B | P1S | Plato base (fijo) | 3,9 h | 99 g | `perfil_B_P1S.3mf` (plato 2) |
| **P04** | C | P1S | Corona J1 z = 64, Piñón J1 z = 21, Piñón de la pinza v2.2, 2 × Cremallera de la pinza | 6,0 h | 146 g | `perfil_C_P1S.3mf` (plato 1) |
| **P05** | B | P1S | Plato inferior, Carcasa de la pinza, Accionador de finales J1, Soporte del final de Z superior | 5,3 h | 140 g | `perfil_B_P1S.3mf` (plato 1) |
| **P06** | B | P1S | Tapa de la base, mitad A | 1,8 h | 63 g | `perfil_B_P1S_m2.3mf` (plato 1) |
| **P07** | B | P1S | Tapa de la base, mitad B | 1,9 h | 63 g | `perfil_B_P1S_m3.3mf` (plato 1) |
| **P08** | A | P1S | Placa superior de columnas | 1,9 h | 62 g | `perfil_A_P1S.3mf` (plato 3) |
| **P09** | A | H2S | Codo (carro Z) | 11,1 h | 282 g | `perfil_A_H2S_m19.3mf` (plato 1) |
| **P10** | A | H2S | Tapa superior del codo | 4,8 h | 148 g | `perfil_A_H2S_m20.3mf` (plato 1) |
| **P11** | A | P1S | Cubierta del codo | 3,6 h | 133 g | `perfil_A_P1S.3mf` (plato 1) |
| **P12** | A | P1S | Antebrazo | 10,5 h | 243 g | `perfil_A_P1S.3mf` (plato 2) |

## Piezas

| Marca | Pieza | Cant. | Perfil | Orientación | Tamaño (mm) | Nota |
|---|---|---|---|---|---|---|
| G | Galga del brazo del servo | 1 | D | tal cual (orientación de diseño) | 43 × 122 × 2 | imprimir PRIMERO: elige la holgura del piñón de la pinza |
| 1 | Base | 1 | A | tal cual, girada 90° en planta | 230 × 250 × 80 | 250 × 230: ocupa toda la cama |
| 2 | Tapa de la base, mitad A | 1 | B | tal cual (orientación de diseño) | 250 × 125 × 8 |  |
| 3 | Tapa de la base, mitad B | 1 | B | tal cual (orientación de diseño) | 250 × 115 × 8 |  |
| 4 | Plato base (fijo) | 1 | B | tal cual | 120 × 120 × 24 |  |
| 5 | Plato inferior | 1 | B | girada 180° sobre X | 104 × 104 × 46 |  |
| 6 | Corona J1 z = 64 | 1 | C | girada 180° sobre X | 132 × 132 × 44 |  |
| 7 | Piñón J1 z = 21 | 1 | C | tal cual | 46 × 46 × 12 |  |
| 8 | Accionador de finales J1 | 1 | B | girada 180° sobre X (boca abajo) | 115 × 78 × 16 | boca abajo: placa superior sobre la cama |
| 16 | Placa superior de columnas | 1 | A | tal cual | 130 × 130 × 22 |  |
| 17 | Soporte del final de Z superior | 1 | B | girada 180° sobre X | 27 × 60 × 16 |  |
| 19 | Codo (carro Z) | 1 | A | girada +90° sobre X | 310 × 94 × 150 | 310 mm: no cabe en la P1S |
| 20 | Tapa superior del codo | 1 | A | tal cual | 310 × 150 × 30 | 310 mm: no cabe en la P1S |
| 21 | Cubierta del codo | 1 | A | tal cual | 202 × 150 × 74 |  |
| 22 | Antebrazo | 1 | A | tal cual (orientación de diseño) | 250 × 70 × 78 | abrir a Ø6 los 6 rebajes de los tornillos de la pinza |
| 28 | Carcasa de la pinza | 1 | B | tal cual (orientación de diseño) | 70 × 75 × 49 | boca abajo sobre el anillo |
| 29 | Tapa de la pinza | 1 | D | tal cual (orientación de diseño) | 56 × 66 × 4 |  |
| 30 | Piñón de la pinza v2.2 | 1 | C | tal cual (orientación de diseño) | 40 × 42 × 12 | variante de holgura según la galga |
| 31 | Cremallera de la pinza | 2 | C | tal cual (orientación de diseño) | 66 × 10 × 7 |  |
| 32 | Mordaza | 2 | D | tal cual (orientación de diseño) | 38 × 59 × 34 |  |
| 44 | Soporte superior del tensor J3 | 1 | D | tal cual (orientación de diseño) | 44 × 53 × 32 |  |
| 45 | Soporte inferior del tensor J3 | 1 | D | tal cual (orientación de diseño) | 45 × 51 × 31 |  |
| 46 | Buje del rodillo tensor | 2 | D | tal cual (orientación de diseño) | 12 × 12 × 11 |  |
| 47 | Anillo del rodillo tensor | 2 | D | tal cual (orientación de diseño) | 12 × 12 × 2 |  |
| 91 | Suplementos del brazo (6) | 1 | D | tal cual (orientación de diseño) | 21 × 199 × 2 | solo el que pida la medida D |

## Miniaturas de los platos

**P01** (D, P1S): ![P01](img/perfil_D_P1S_plato1.png)

**P02** (A, P1S): ![P02](img/perfil_A_P1S_m1_plato1.png)

**P03** (B, P1S): ![P03](img/perfil_B_P1S_plato2.png)

**P04** (C, P1S): ![P04](img/perfil_C_P1S_plato1.png)

**P05** (B, P1S): ![P05](img/perfil_B_P1S_plato1.png)

**P06** (B, P1S): ![P06](img/perfil_B_P1S_m2_plato1.png)

**P07** (B, P1S): ![P07](img/perfil_B_P1S_m3_plato1.png)

**P08** (A, P1S): ![P08](img/perfil_A_P1S_plato3.png)

**P09** (A, H2S): ![P09](img/perfil_A_H2S_m19_plato1.png)

**P10** (A, H2S): ![P10](img/perfil_A_H2S_m20_plato1.png)

**P11** (A, P1S): ![P11](img/perfil_A_P1S_plato1.png)

**P12** (A, P1S): ![P12](img/perfil_A_P1S_plato2.png)

## Notas

- La orientación de las piezas sin orientación de diseño es la de menor coste entre sus 6 caras posibles: voladizo + 30 mm² por mm de altura − 2 × área apoyada. Revisa en Bambu Studio las de la base y el codo antes de imprimir.
- La base (250 × 230) llena la cama de la P1S: va girada 90° y desplazada para no pisar la zona de calibración.
- Pinza: imprime la galga del P01, elige la holgura y usa `cad/Pinza/Rediseno_v2_2/Imprimir/Variantes_holgura/` si no es la de 0,20 (el plato P04 lleva la de 0,20).
- Antebrazo: tras imprimirlo, abre a Ø6 los 6 rebajes de los tornillos de la pinza (docs/cad/pinza_v2.md § 6).
