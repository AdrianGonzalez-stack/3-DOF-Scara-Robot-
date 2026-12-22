/* Estaciones 3D por diapositiva: STN[clave], con clave = la del archivo slides/<g><nn>_<clave>.html.
   Una diapositiva SIN entrada aquí usa la estación por defecto de su tipo (GUIA_INTEGRADOR.md, sección 4).
   Este archivo se inserta dentro del motor: puede usar HERO, QC, isAny(), keyed(), taskDemo(), setJaw(), fmt(), SELK().

   Campos (todos opcionales):
     az, el        cámara: acimut y elevación en grados (az 104 / el 20 = isométrica habitual; el 80 = planta; el 8 = alzado)
     box           [[x0,y0,z0],[x1,y1,z1]] mm que debe caber en pantalla (por defecto, el robot entero)
     zoom          0.84 por defecto; menor = más cerca
     a             fracción del ancho de pantalla que ocupa el 3D, a la derecha (0.55; 0.42 en diapositivas anchas)
     up            desplaza la escena hacia arriba (fracción del alto, p. ej. 0.08) para librar el cajetín de abajo a la derecha
     orbit         vaivén de cámara en grados (0 = quieta)
     q0            [J1 °, Z mm, J3 °] postura fija        poses  [[t, [J1,Z,J3]], …] postura animada en bucle (t en s)
     hl            ["prefijo", …] piezas resaltadas en naranja (por comienzo de nombre: assets/robot_parts_nombres.txt)
     hide          ["prefijo", …] piezas ocultas          ghost  0…1 robot en fantasma (0.86 detrás de texto ancho)
     fly           ["prefijo", …] piezas que caen desde arriba al entrar
     jaw           apertura de cada mordaza en mm (0 cerrada · 12.5 con cubo · 17 abierta)
     show          { task: 1 } pedestales A4, B5, C6 y F3 · { cubes: "start" | "stacked" | ["pick","pile","held"] }
     callouts      [{ part: "nombre exacto", t: "Title", s: "subtitle", dx, dy, hot: 1, ph: n }]  (dx, dy en unidades u)
     phases        [{ hl: [...], t: segundos }, …] resalta por turnos; ilumina los elementos con data-ph="n" de la diapositiva
     canvas        0 oculta el 3D (por defecto en class="st full")
     view          texto del cajetín «View» (o data-view en el <section>)
     enter(), tick(t), leave()   funciones propias para casos especiales (tick devuelve [J1,Z,J3] o null)

   Recorrido medido del robot (HECHOS.md): J1 150.6…200.7° · Z 12…246.6 mm · J3 −110.4…+76.9°. Una postura fuera de ese
   recorrido sale como aviso en la consola y verificar.py la cuenta como fallo. */
const STN = {
  // CHARLA 1: robot entero en la pose de reposo (J1 180°, Z 125 mm, J3 0°: S3 l.50–51), giro lento, sin resaltar
  title: { az: 118, el: 20, orbit: 14, a: 0.5, q0: [180, 125, 0], view: "Iso · rest pose" },

  // CHARLA 2: pose de reposo, vista lateral; una fase por fila de la tabla (J1 corona, Z husillo y columnas, J3 correa)
  mech: { az: 96, el: 12, orbit: 8, a: 0.47, ghost: 0, q0: [180, 125, 0], view: "Side · rest pose",
    hide: ["Codo_superior", "Cobertura_Codo"],
    phases: [
      { t: 4, hl: ["Pinion_Base", "PlatoSuperior_Base_0"] },
      { t: 4, hl: ["Tornillo_sin_fin", "Columna"] },
      { t: 4, hl: ["Polea_16mm", "Polea44mm", "Correa_J3"] }] },
};
