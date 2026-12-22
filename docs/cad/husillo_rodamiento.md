# Pieza entre el husillo de Z y el rodamiento: candidatas (13/12/2026)

> **Estado: sin pieza nueva.** La petición es alargar unos 10 mm «el cilindro que va hacia el rodamiento» de «la pieza que
> une el tornillo sin fin con el rodamiento». **Ninguna pieza del CAD cumple las tres cosas a la vez** (tocar el husillo,
> tener un cilindro hacia un rodamiento y poder crecer 10 mm). Hay cuatro piezas impresas posibles y no se ha elegido por
> vosotros: decid cuál es (A, B, C o E) con las figuras y se genera la versión alargada.

Medido en `cad/Ensamblaje_Final/SCARA_ensamblaje_final.stp` (pose del CAD, z del ensamblaje; cotas nominales, no medidas en
el robot). El husillo del CAD es un cilindro liso de Ø8 × 400 (z 16 a 416), a 9,34 mm del eje de J1. **No están modelados**
ni la tuerca del husillo ni los rodamientos lineales de las varillas (solo sus alojamientos). No hay ninguna pieza AXK:
los rodamientos del CAD son `Rod_22x8mm` (608), `RodAxial_104x80mm` y `RodAxial_42x25mm`.

![candidatas](husillo_rodamiento/candidatas_seccion.png)

## Candidatas

| | ¿Toca el husillo, su tuerca o su motor? | ¿Tiene un cilindro hacia un rodamiento? | ¿Caben 10 mm más en el CAD? |
|---|---|---|---|
| **A** Plato inferior | Sí: lleva colgado el motor de Z | Sí: Ø70, pasa por dentro de los dos axiales de J1 | **No (0 mm)** |
| **B** Corona de J1 | No: el husillo pasa por su hueco a 9,2 mm | Sí: Ø70, entra en el axial superior | **No (0 mm)** |
| **C** Placa superior | Sí: aloja el 608 donde entra la punta del husillo | **No**: el 608 va en un rebaje de la placa | No hay cilindro que alargar |
| **E** Codo (carro de Z) | Sí: aloja la tuerca del husillo | A medias: 4 alojamientos de rodamiento lineal en las varillas, no en el husillo | Sin comprobar (depende de cuál sea el cilindro) |
| D Acoplamiento (comercial) | Sí: une husillo y motor | No hay rodamiento | — |

### A · Plato inferior, gira con J1 (marca 5)

- Archivos: `cad/Part/PlatoInferior_Base.par`, `cad/Part/STP/PlatoInferior_Base.stp`. Plano ACR-SCARA-205. Montaje: pasos 3 a 5.
- Brida Ø104,5 (z −19 a −10): el rodamiento axial inferior apoya en su cara z = −10 (corona de r 40,15 a 52,25).
- **Cilindro Ø70 exterior y Ø50 interior, de z −14 a z 2.** Sobresale **12 mm** por encima del apoyo del rodamiento.
  Pasa por dentro de los dos rodamientos (Ø80,3 interior: 5,15 mm de holgura radial, no los centra) y por el Ø75 del
  plato base (2,5 mm). Su cara superior apoya en la corona en z = 2 y se atornilla a ella (4 × M5 × 20).
- Dentro del cilindro van el acoplamiento (a 6,3 mm) y el arranque del husillo.

![A](../montaje/img/pieza_PlatoInferior_Base.png)

### B · Corona de J1, z = 64 (marca 6)

- Archivos: `cad/Part/PlatoSuperior_Base_0.par`, `cad/Part/STP/PlatoSuperior_Base_0.stp`. Plano ACR-SCARA-206. Montaje: pasos 5 y 8.
- Lleva las 4 varillas. El rodamiento axial superior apoya en su cara z = 10 (nervio de r 40,4 a 52,0).
- **Cilindro Ø70 exterior y Ø45 interior, de z 14 a z 2.** Baja **8 mm** por debajo del apoyo del rodamiento y se junta
  con el cilindro de A.

![B](../montaje/img/pieza_PlatoSuperior_Base_0.png)

### C · Placa superior de columnas (marca 16)

- Archivos: `cad/Part/LimiteSuperoior.par`, `cad/Part/STP/LimiteSuperoior.stp`. Plano ACR-SCARA-216. Montaje: paso 18.
- Alojamiento del 608: **Ø22,1 × 7**, abierto por arriba (z 412 a 419), con paso Ø12 × 3 por debajo. El rodamiento del CAD
  mide Ø22 × Ø8 × 6: 0,05 mm de holgura radial y 0,0 con el husillo.
- El husillo entra **4 mm** en el rodamiento (z 412 a 416 de 412 a 418).
- Los únicos cilindros de la pieza son los 4 casquillos de las varillas (Ø12 interior, 12 mm bajo la placa).

![C](../montaje/img/pieza_LimiteSuperoior.png)

### E · Codo, carro de Z (marca 19) y su tapa (marca 20)

- Archivos: `cad/Part/Codo.par`, `cad/Part/STP/Codo.stp` (plano ACR-SCARA-219, paso 17) y `cad/Part/Codo_superior.par`,
  `cad/Part/STP/Codo_superior.stp` (plano ACR-SCARA-220, paso 15).
- Tuerca del husillo: rebaje Ø22,3 × 3 (z 233,37 a 236,37) y paso Ø10,3 (z 237,37 a 242,37) en el suelo del codo.
- En cada una de las 4 varillas, el codo y su tapa tienen un alojamiento **Ø21,3 × 22 con rebaje de brida Ø42,3 × 6**
  (el negativo `cad/Negativos/STP/Neg_Cojinete.stp` tiene Ø21,3 y Ø42,5). Es la forma de un rodamiento lineal con brida
  para varilla de Ø12; el rodamiento en sí no está en el CAD, así que su modelo exacto no se puede confirmar.
- Los otros rodamientos del codo (608 y axial 42 × 25) son los del eje de J3.

![E](../montaje/img/pieza_Codo.png)

### D · Acoplamiento motor–husillo (marca 15, comercial)

`cad/Part/PiezasExternas/acoplador.par`; pasos 3 y 10. Ø19 × 25, con Ø6 × 12,5 para el motor y Ø8 × 12,5 para el husillo.
Une el husillo con el motor, no con un rodamiento. Imagen: `docs/montaje/img/pieza_acoplador.png`.

## Qué pasa si se alargan 10 mm (comprobado en el CAD, sin fabricar nada)

- **A o B (cilindro Ø70).** Los dos cilindros se tocan cara con cara en z = 2. Entre los dos apoyos caben justo los 20 mm
  del paquete (rodamiento 6 + plato base 8 + rodamiento 6). **Con las medidas del CAD el máximo que cabe es 0 mm**: con
  10 mm más, los rodamientos quedan con 10 mm de juego vertical y la corona ya no los aprieta. Solo tendría sentido si el
  paquete real fuese unos 10 mm más alto que el del CAD (rodamientos más gruesos que los 6 mm modelados). Además:
  - Con la A alargada, la corona, las varillas y la placa superior suben 10 mm respecto del motor de Z y del husillo. La
    punta del husillo (z 416) queda **6 mm por debajo** del 608 (que pasa a z 422–428) y deja de entrar en él.
  - En los dos casos la corona sube 10 mm respecto del piñón de J1, de la tapa de la base y de los finales de J1.
- **C (placa superior).** No hay cilindro que alargar. Si el problema es que el husillo real no llega al rodamiento, la
  solución sería un cilindro nuevo bajo la placa que baje el alojamiento del 608. Sitio hay: con el carro en el tope
  geométrico de Z (carrera 246,6 mm), entre la tapa del codo y la cara inferior de la placa quedan 22,0 mm en el eje del
  husillo. Hay que medir antes cuánto le falta al husillo.
- **E (codo).** No se ha estudiado: antes hay que saber qué cilindro es.

## Qué hace falta para generar la pieza

1. Decir cuál es: A, B, C o E (o mandar una foto de la pieza con el cilindro señalado).
2. Decir para qué son los 10 mm (qué no llega o qué roza). Eso fija si basta con alargar el cilindro o hay que tocar otra cota.
3. Si es A o B: medir con calibre el grosor real de un rodamiento axial 104 × 80 y la altura del cilindro impreso.

No se ha comprobado nada en el robot. Las piezas A, B, C y E solo existen como `.par` de Solid Edge y como STEP exportado
en `cad/Part/STP/`. La versión nueva se haría sobre ese STEP, en una carpeta nueva y sin tocar el original.

Figura de los cortes: `docs/cad/husillo_rodamiento/candidatas_seccion.png` (hecha con `pc/cad_tools/occ_assembly.py`; el
guion era temporal y no se ha guardado en el repositorio).
