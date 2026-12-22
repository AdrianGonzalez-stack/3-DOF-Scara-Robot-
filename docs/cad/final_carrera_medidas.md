# Final de carrera (módulo RAMPS 1.4): medidas

**Modelo usado:** producto `FinalCarrera` del ensamblaje `cad/As_Base_STEP.stp` (pieza de origen
`cad/Part/PiezasExternas/FinalCarrera.par`; hay 4 instancias: FinalCarrera#1 a #4). Se ha medido la
instancia FinalCarrera#1 llevándola a su sistema local con la inversa de su transformación del
ensamblaje. No hay ningún otro modelo de final en los STEP de `cad/`.

> **Aviso:** el modelo es **simplificado**: un sólido con la placa y el bloque del microinterruptor,
> **sin palanca, sin pines ni LED**. Todo lo relativo a la palanca son parámetros `TODO(verificar con calibre)`.

## Sistema local del modelo

- x: largo de la placa; y: ancho; z: normal a la placa (z = 0 en la cara inferior).
- Origen: centro de la placa en XY.

## Medidas

| Magnitud | Valor | Procedencia | Confianza |
|---|---|---|---|
| Placa (largo × ancho) | 39,6 × 16,4 mm | CAD: bbox local del sólido (x ±19,8, y ±8,2) | alta (modelo) |
| Espesor del "losa" de la placa en el modelo | 3,5 mm | CAD: escalón de la sección en z = 3,5 | media: una PCB real mide 1,6 mm; el modelo parece incluir componentes/soldaduras. **TODO** |
| Agujeros de fijación | 2 × Ø4,5 en (−3,27; 4,65) y (16,23; 4,65) | CAD: caras cilíndricas r = 2,25 del modelo | media: en los módulos RAMPS reales suelen ser Ø3,2 (M3). **TODO** |
| Distancia entre agujeros | 19,50 mm | CAD | media. **TODO** |
| Bloque del microinterruptor | x 0,1…12,8 · y 1,1…8,2 (12,7 × 7,1) | CAD: sección por encima de z = 3,5 | alta (modelo) |
| Altura del bloque (cara superior) | 7,0 mm sobre la cara inferior | CAD | alta (modelo) |
| Sentido de accionamiento | **en el plano de la PCB**: alambre articulado por fuera de la cara +y del cuerpo (y = 8,2, el borde de la PCB), que se empuja de lado hacia el cuerpo | corrección del usuario (29/10/2026) | alta |
| Palanca: bisagra (x, y local) y sentido | (1,1; 8,7), hacia +x | **TODO(verificar con calibre)** | baja |
| Palanca: tramo recto / diámetro | 15,0 mm / Ø1,0 | **TODO** | baja |
| Palanca: punta curvada | r 1,5, 90° hacia el cuerpo | **TODO** | baja |
| Palanca: altura del eje del alambre | 5,0 mm sobre la cara inferior de la PCB | **TODO** | baja |
| Palanca: hueco con el cuerpo en reposo / al conmutar / en el tope | 4,0 / 2,0 / 0 mm (al final del tramo recto) | **TODO** | baja |
| Pines (S/GND/VCC) y LED | no modelados | **TODO**: en el diseño se supone el conector en el extremo x negativo; con el cable enchufado debe quedar a ≤ 7 mm sobre la cara inferior de la PCB | baja |

> El primer diseño suponía una palanca que se pulsaba hacia la PCB (altura libre 4,0, conmutación −2,0, tope
> −4,0, pulsada desde arriba). **No es válido**: esa palanca no existe en este módulo.

## Cómo se usan en el diseño

- El módulo se monta **plano** (PCB horizontal) sobre una peana de la tapa, con el cuerpo y la palanca en el
  borde exterior.
- El accionador lleva un **faldón en arco concéntrico con J1** que baja hasta el plano de la palanca (z 23…33).
  La empuja hacia el cuerpo y la deja en la meseta con hueco constante, sea cual sea el ángulo.
- Con los valores TODO, la meseta queda con hueco 1,0 mm: **1,0 mm pasado de la conmutación y 1,0 mm antes
  del tope**. Los chaflanes de 30° en planta hacen que funcione en los dos sentidos.
- Detalle en `docs/cad/tapa_base_diseno.md` §4.4–4.6. Si las medidas reales difieren, se cambian en
  `pc/cad_tools/design/params.yaml` (`switch:`) y se regenera: el faldón se recalcula solo.
