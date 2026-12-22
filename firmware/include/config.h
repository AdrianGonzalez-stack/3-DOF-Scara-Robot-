// Configuración ligada al hardware: pines, frecuencias y umbrales de seguridad.
//
// Fuente de verdad de los pines (con docs/PINOUT.md; pc/tests/test_coherence.py comprueba que coinciden).
// docs/electronica/Pinout_completo_robot.pdf (ESP-ELE-001 rev. B) y Guia_montaje_electronica.pdf se generan a partir de
// aquí con pc/cad_tools/electronica/pinout_docs.py.
// Este fichero no incluye Arduino.h: lo usan también los tests nativos y el simulador.
#pragma once

#include <cstdint>

#define FW_VERSION "1.0.0"

#ifndef APP_NAME
#define APP_NAME "robot"
#endif

// ---------------------------------------------------------------------------
// Ejes
// ---------------------------------------------------------------------------
enum AxisId : uint8_t { J1 = 0, J2 = 1, J3 = 2, NUM_AXES = 3 };

constexpr const char* AXIS_NAMES[NUM_AXES] = {"j1", "j2", "j3"};
constexpr const char* AXIS_UNITS[NUM_AXES] = {"deg", "mm", "deg"};
// Nombres de los finales (para t03 y el comando lim)
constexpr const char* LIMIT_MIN_NAMES[NUM_AXES] = {"J1 inicio", "J2 abajo", "J3 inicio"};
constexpr const char* LIMIT_MAX_NAMES[NUM_AXES] = {"J1 fin", "J2 arriba", "J3 fin"};

struct AxisPins {
  int8_t pwm;
  int8_t in1;
  int8_t in2;
  int8_t encA;
  int8_t encB;
  int8_t limMin;  // "inicio" / "abajo" = HOME
  int8_t limMax;  // "fin" / "arriba"
  uint8_t ledcChannel;
};

// PINOUT AUTORITATIVO (docs/PINOUT.md). Orden: J1, J2, J3.
// 08/11/2026: J2 y J3 intercambian driver (J2 al canal B del driver 1, J3 al driver 2 en paralelo); PDF rev. B.
constexpr AxisPins AXIS_PINS[NUM_AXES] = {
    // pwm in1 in2 encA encB min max ledc
    {32, 25, 33, 36, 39, 23, 22, 0},  // J1 base  · driver 1 canal A
    {14, 26, 27, 4, 15, 21, 19, 2},   // J2 Z     · driver 1 canal B
    {16, 5, 17, 34, 35, 18, 13, 4},   // J3 codo  · driver 2 canales A+B en paralelo (finales: min=18, max=13; medido 08/12/2026)
};

// Pinza SG90 (solo señal; 5 V desde VIN)
constexpr int8_t GRIPPER_PIN = 2;
constexpr uint8_t GRIPPER_LEDC_CH = 6;

// Pines prohibidos (comprobado en test_coherence): 0, 1, 3, 12.

// ---------------------------------------------------------------------------
// Comunicaciones
// ---------------------------------------------------------------------------
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr const char* BT_DEVICE_NAME = "Robot-SCARA";
constexpr int PROTO_LINE_MAX = 120;            // longitud máxima de una línea del protocolo

// ---------------------------------------------------------------------------
// Lazo de control y PWM
// ---------------------------------------------------------------------------
constexpr uint32_t CONTROL_HZ = 200;
constexpr float CONTROL_DT = 1.0f / CONTROL_HZ;
constexpr uint32_t MOTOR_PWM_FREQ = 20000;   // 20 kHz: inaudible
constexpr uint8_t MOTOR_PWM_BITS = 10;
constexpr uint32_t SERVO_PWM_FREQ = 50;
constexpr uint8_t SERVO_PWM_BITS = 16;
constexpr float VEL_FILTER_TAU = 0.02f;      // s, filtro de la velocidad estimada
constexpr uint16_t ENCODER_GLITCH_FILTER = 250;  // ciclos APB (~3 us) del filtro del PCNT
constexpr uint32_t CONTROL_TASK_STACK = 6144;
constexpr uint8_t CONTROL_TASK_CORE = 1;

// ---------------------------------------------------------------------------
// Finales de carrera
// ---------------------------------------------------------------------------
// Medido el 08/11/2026 con t03b_identificar (finales de J1 y J2): reposo = ALTO, pulsado = BAJO.
// OJO: con INPUT_PULLUP un cable S suelto se lee como "NO pulsado" (no falla hacia el lado
// seguro): vigilar los cables y el sondeo "conectado/SUELTO" al arrancar. Los finales de J3 sin
// conectar se leen como no pulsados.
#ifndef LIMIT_ACTIVE_LOW
#define LIMIT_ACTIVE_LOW 1
#endif
constexpr uint8_t LIMIT_DEBOUNCE_SAMPLES = 3;   // muestras iguales consecutivas (a 200 Hz = 15 ms)

// ---------------------------------------------------------------------------
// Seguridad
// ---------------------------------------------------------------------------
constexpr float HARD_MAX_DUTY = 0.95f;          // tope absoluto, ningún parámetro lo supera
constexpr float DEFAULT_MAX_DUTY = 0.40f;       // PWM máximo por defecto (conservador)
#ifdef TEST_APP_MAX_DUTY_OVERRIDE
// Solo con -DTEST_APP_MAX_DUTY_OVERRIDE=0.6 explícito (08/11/2026: subir Z más rápido sin finales)
constexpr float TEST_APP_MAX_DUTY = TEST_APP_MAX_DUTY_OVERRIDE;
static_assert(TEST_APP_MAX_DUTY > 0.0f && TEST_APP_MAX_DUTY <= 0.6f, "tope de pruebas fuera de (0, 0,6]");
#else
constexpr float TEST_APP_MAX_DUTY = 0.35f;      // tope de las pruebas de hardware
#endif
constexpr uint32_t OPEN_LOOP_DEFAULT_MS = 500;  // caducidad de pwm sin argumento
constexpr uint32_t OPEN_LOOP_MAX_MS = 2000;     // caducidad máxima de pwm
constexpr uint32_t HOMING_PHASE_TIMEOUT_MS = 30000;      // J1 y J3: tiempo máximo de cada fase de home/cal
// Z recorre sus ~383 000 cuentas en 65-85 s a PWM 0,95 (t12_z_ciclo, t13_z_tope): con 30 s, cal j2 no terminaba
// nunca. Si el eje no arranca o el final no conmuta, corta antes la vigilancia de calado, que durante la búsqueda
// de un final actúa también con el PWM de homing (Axis.cpp).
constexpr uint32_t HOMING_PHASE_TIMEOUT_J2_MS = 180000;
// Postura de reposo de Z al terminar home all (13/12/2026): centro del recorrido útil, no el límite inferior.
// Se recorta a los límites blandos del eje.
constexpr float HOME_ALL_Z_REST = 125.0f;
constexpr uint32_t DEADMAN_MS = 300;            // jog: parada si no llega jog ni hb
constexpr uint32_t CONTROLLER_IDLE_MS = 5000;   // se libera el control tras 5 s sin órdenes
constexpr uint32_t WATCHDOG_STALE_MS = 100;     // la tarea de control no avanza -> parada
constexpr uint32_t TASK_WDT_TIMEOUT_S = 2;      // watchdog hardware de la tarea de control
constexpr float STALL_COUNTS_PER_S = 30.0f;     // por debajo de esto el motor se considera parado

// En los tests se puede permitir mover sin homing (nunca en el robot real).
#ifndef ALLOW_MOVE_WITHOUT_HOME
#define ALLOW_MOVE_WITHOUT_HOME 0
#endif
