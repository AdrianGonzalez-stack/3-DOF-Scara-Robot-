// Geometría del robot extraída del CAD (cad/As_Base_STEP.stp).
//
// Procedencia de cada constante: docs/cad/medidas_cad.md (clave entre corchetes).
// Generado/validado por pc/cad_tools/extract_kinematics.py; el test
// pc/tests/test_coherence.py comprueba que coincide con pc/config/geometry.yaml
// y este con docs/cad/medidas_cad.md. Si cambia el CAD: volver a extraer y actualizar los tres.
//
// Lo que NO está en el CAD es TODO(HW) (ver docs/PENDIENTES_HW.md).
#pragma once

// --- Cinemática (DH estándar, ver docs/KINEMATICS.md) -----------------------
constexpr double GEOM_L1 = 200.000;           // mm [L1] distancia J1-J3 en XY (confianza alta)
constexpr double GEOM_L3 = 184.980;           // mm [L3] distancia J3-TCP en XY (TCP = centro de la pinza; media)
constexpr double GEOM_Z0 = -40.597;           // mm [tcp_z_at_d2_0] z del TCP (punta de dedos) con d2 = 0 (media)
constexpr double GEOM_Z_TRAVEL = 246.600;     // mm [z_travel] carrera geométrica de Z entre topes (media)
constexpr double GEOM_D2_MIN_SAFE = 8.600;    // mm [d2_min_safe] por debajo, el motor del codo choca con el de J1 (θ1≈−16..24°)
constexpr double GEOM_J3_AXIS_X = -192.060;   // mm [j3_axis_x] en la pose del CAD
constexpr double GEOM_J3_AXIS_Y = 55.794;     // mm [j3_axis_y]
constexpr double GEOM_THETA1_CAD = 163.801;   // deg [theta1_cad] pose articular de exportación del STEP
constexpr double GEOM_THETA3_CAD = 51.008;    // deg [theta3_cad]
constexpr double GEOM_D2_CAD = 186.967;       // mm [d2_cad]
constexpr double GEOM_THETA3_MIN = -116.992;   // deg [theta3_geom_min] antebrazo/pinza contra columnas y codo (media)
constexpr double GEOM_THETA3_MAX = 117.008;    // deg [theta3_geom_max] (media)

// --- Transmisiones ------------------------------------------------------------
constexpr double GEOM_J1_GEAR_RATIO = 64.0 / 21.0;   // [j1_transmission_ratio] corona 64 : piñón 21, módulo 2 (media)
constexpr double GEOM_J3_BELT_RATIO = 44.0 / 16.0;   // [j3_transmission_ratio] polea 44 : 16 (media)
constexpr double GEOM_SCREW_D = 8.0;                 // mm [screw_d] husillo Ø8 × 400 mm

// --- Finales de J1 en la tapa de la base (cad/Tapa_Base, D17) ---------------------
// θ1 de conmutación con los finales centrados en sus agujeros alargados (ajuste 0°), en el mismo
// marco que GEOM_THETA1_CAD: docs/cad/tapa_base/resultados.json (accionamiento.finales).
// La palanca del final es TODO(verificar con calibre): confirmar con t06 en el robot.
constexpr double GEOM_J1_SW_HOME = 153.6;     // deg, "J1 inicio" (GPIO 23) conmuta bajando θ1
constexpr double GEOM_J1_SW_END = 196.7;      // deg, "J1 fin" (GPIO 22) conmuta subiendo θ1
constexpr double GEOM_J1_SW_MARGIN = 4.0;     // deg, límites blandos a esta distancia de cada final

// --- No están en el CAD: TODO(HW) ----------------------------------------------
constexpr double HW_ENCODER_CPR = 44.0;     // TODO(HW): cuentas x4 por vuelta del MOTOR (11 PPR típicos)
constexpr double HW_GEARBOX_RATIO = 30.0;   // TODO(HW): reducción del JGB37-520 (EJEMPLO 1:30); la da cal
constexpr double HW_SCREW_LEAD = 8.0;       // TODO(HW): avance del husillo [mm/vuelta]: TR8x8 = 8, TR8x2 = 2

// --- Zona prohibida sobre la base fija (TCP a baja altura) ---------------------------
// Huella XY de la base fija inflada con el radio de la pinza alrededor del TCP (61,67 mm);
// dentro de ella el TCP debe ir por encima de base_top_z (24) + 10 mm de margen.
constexpr double GEOM_KEEP_XMIN = -134.132;  // mm [keep_xmin] (media)
constexpr double GEOM_KEEP_XMAX = 239.132;   // mm [keep_xmax]
constexpr double GEOM_KEEP_YMIN = -176.632;  // mm [keep_ymin]
constexpr double GEOM_KEEP_YMAX = 176.632;   // mm [keep_ymax]
constexpr double GEOM_KEEP_Z = 37.000;       // mm [keep_z] (finales de J1 sobre la tapa: base_top_z = 27 + 10)
