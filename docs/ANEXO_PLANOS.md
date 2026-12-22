# Anexo de planos (diseño final)

**PDF:** `docs/anexo_planos/Anexo_Planos_SCARA.pdf` (A3 apaisado, vectorial). Vistas previas: `docs/anexo_planos/png/`.
**Ensamblaje final:** `cad/Ensamblaje_Final/SCARA_ensamblaje_final.stp` (59 piezas en la pose del CAD) y `catalogo.json`.
**Generadores:** `pc/cad_tools/planos/` — `ensamblaje_final.py` (ensamblaje y marcas), `anexo.py` (hojas),
`hojas.py` (plano de pieza), `conjuntos.py` (conjuntos, cortes y globos), `dibujo.py` (motor de dibujo).

```powershell
pc\.venv\Scripts\python.exe pc\cad_tools\planos\ensamblaje_final.py     # solo si cambia el CAD (no sobrescribe)
pc\.venv\Scripts\python.exe pc\cad_tools\planos\anexo.py                # PDF completo (no sobrescribe el PDF)
pc\.venv\Scripts\python.exe pc\cad_tools\planos\anexo.py --solo 228 101 --out <carpeta>   # revisar hojas sueltas
```

## Qué contiene

| Plano | Contenido |
|---|---|
| ACR-SCARA-000 | Portada, índice y notas generales |
| 100 | Conjunto general: isométrica con globos y lista de piezas (ISO 7573) |
| 101 | Alzado y planta del conjunto con L1, L3, alcance, ventana de J1, base, alturas y tabla de datos principales |
| 102 | Corte B-B por el plano de los ejes J1 y J3, con plano de situación de los cortes |
| 103 | Lista de piezas completa (marcas 1–43, con la tornillería normalizada) |
| 104 | Corte C-C por el plano de J3 y del TCP: antebrazo y pinza |
| 110–140 | Subconjuntos (base y J1, columna y Z, codo y J3, pinza en explosionado): isométrica con globos, lista y corte |
| 111 | Montaje de los finales de J1 en la tapa: planta, detalle 2:1 de la peana con el faldón en la conmutación, sección 5:1 por un tornillo (M3 × 10, PCB, peana, tuerca en el canal en arco) y pasos de montaje y ajuste |
| 201–232 | Una hoja por pieza impresa (19): sección A-A, planta con traza de corte, perfil, isométrica, tabla de taladros, cotas de nivel y generales, y notas. El número de plano es 200 + la marca |

## Criterios

- **Normas:** primer diedro (ISO 5456-2), A3 con marco y zonas (UNE-EN ISO 5457), cajetín ISO 7200, líneas ISO 128,
  acotación ISO 129-1 y lista de piezas ISO 7573 sobre el cajetín. En los cortes de conjunto no se seccionan los ejes,
  varillas ni husillo (ISO 128-50); las piezas contiguas llevan rayados distintos.
- **Acotación de piezas impresas:** se acotan los rasgos funcionales que no se pueden comprobar a ojo, y la geometría
  completa es la del STEP citado en cada plano (definición por modelo, lo habitual en fabricación aditiva). Esos rasgos son:
  - todos los taladros y alojamientos cilíndricos, detectados en el sólido, con diámetro, pasante o ciego, profundidad,
    rebajes y punto de entrada respecto del origen 0;
  - los niveles de las caras horizontales (cotas por coordenadas desde la cara inferior);
  - las dimensiones generales;
  - los datos de engranajes cuando procede.
- **Marco de cada pieza:** el funcional. La base, la tapa y el plato base usan el eje de J1. La corona, el plato
  inferior, el accionador y el codo se dibujan con θ1 = 0 y el eje de J3 en x = 200. El antebrazo usa el eje de J3,
  con el TCP en x = 184,98. Las piezas de la pinza usan el eje del piñón, con X en la dirección de cierre.
- **Fuente de cada medida:** el CAD (`cad/As_Base_STEP.stp`, tapa y accionador de `cad/Tapa_Base/`, pinza de
  `pinza_v2.py`). No hay cotas inventadas. Lo que no está en el CAD se marca TODO: la correa de J3, la tornillería del resto
  del robot y el avance del husillo.

## Ensamblaje final

Parte de `cad/As_Base_STEP.stp`. Quita la pinza anterior (5 piezas) y añade la pinza v2 (7), las dos mitades de la tapa
(iguales al mm³ que las de `cad/Tapa_Base/Impresion_P1S/`), el accionador de faldón y los dos finales de J1 en sus
peanas. Para abrirlo en Solid Edge: *Abrir* el `.stp`, que crea un `.asm` con sus piezas. No se ha tocado ningún
`.par`/`.asm` existente.

**Versión vigente (29/10/2026):**
- 30 hojas.
- Autores: Adrián González, Ainara Fernández, María Reyes Verde y Sergio Álvarez.
- Pinza **v2.1**: solo M3 × 10 y tuercas M3.
- Mitad A con el taladro Ø15 para cables (la tapa sale de los archivos de `Impresion_P1S`).
- El ensamblaje final es la referencia del proyecto (D18).
- La versión anterior está en `_para_borrar/docs/anexo_planos/`.

## Pendiente

- Opciones abiertas que no entran en el diseño final dibujado: protoboard sobre la tapa (sin decidir) y mover las PCB
  de los finales (opción b del accionador). Se ha dibujado la opción (a): faldón actual.
- Tornillería M3/M4/M5 del resto del robot: contar en el montaje (marca 43).
