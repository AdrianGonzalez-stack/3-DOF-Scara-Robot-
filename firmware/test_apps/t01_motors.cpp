// t01_motors: cada motor y cada canal del driver en lazo abierto.
// Probar PRIMERO con el eje libre (sin mecánica acoplada).
// Comandos:
//   a <j1|j2|j3>   eje elegido
//   f / b [pwm] [s] pulso adelante / atrás (0,25 y 0,6 s por defecto; pwm topado a TEST_APP_MAX_DUTY, máx. 3 s)  [pide "si"]
//   r              rampa suave 0 -> +0,35 -> 0 -> -0,35 -> 0 (2 s) [pide "si"]
//   k              pulso y FRENO al final (el eje debe pararse en seco)
//   l              pulso y LIBRE al final (el eje debe pararse por inercia)
//   ok / mal       anotar si el movimiento observado es correcto
//   nostall/stall  desactiva/activa la vigilancia de calado del eje (solo RAM; diagnóstico de ejes duros)
//   vmax <pwm>     tope de PWM del eje en RAM, hasta TEST_APP_MAX_DUTY (0,35, o hasta 0,6 si se compila con
//                  -DTEST_APP_MAX_DUTY_OVERRIDE=0.6f)
// Comprueba que IN1/IN2/PWM están bien cableados (el sentido real se fija en t04).
#include "TestKit.h"

namespace {
tk::TestRig rig;
int ax = 0;
enum Action { NONE = 0, FWD = 1, BACK, RAMP, BRAKE, COAST };
int rampStep = -1;
uint32_t rampT = 0;
int endAction = 0;  // 1 freno, 2 libre al acabar el pulso
uint32_t pulseEnd = 0;
int64_t c0 = 0;
float pulseDuty = 0.25f;           // |PWM| del pulso f/b; "f 0.4" lo cambia (máx. 0,6; TestKit lo topa a 0,35)
uint32_t pulseMs = 600;            // duración del pulso f/b; "f 0.3 2" = 2 s (máx. 3 s)
constexpr float MAX_PULSE_DUTY = 0.6f;
constexpr float MAX_PULSE_S = 3.0f;

// Lee "f [pwm] [s]" / "b [pwm] [s]" y prepara la pregunta de confirmación.
void askPulse(int act, const ParsedLine& pl) {
  float d = 0.25f, s = 0.6f;
  if (pl.argc > 1 && (!parseFloat(pl.argv[1], &d) || d <= 0.0f || d > MAX_PULSE_DUTY)) {
    rig.print("# PWM fuera de rango (0 < pwm <= %.2f)\n", static_cast<double>(MAX_PULSE_DUTY));
    return;
  }
  if (pl.argc > 2 && (!parseFloat(pl.argv[2], &s) || s < 0.05f || s > MAX_PULSE_S)) {
    rig.print("# duración fuera de rango (0,05 a %.1f s)\n", static_cast<double>(MAX_PULSE_S));
    return;
  }
  pulseDuty = d;
  pulseMs = static_cast<uint32_t>(s * 1000.0f);
  char q[56];
  snprintf(q, sizeof(q), "pulso %s (%c%.2f, %.1f s)", act == 1 ? "ADELANTE" : "ATRÁS", act == 1 ? '+' : '-',
           static_cast<double>(d), static_cast<double>(s));
  rig.ask(act, q);
}

void help() {
  rig.print("# a <j1|j2|j3> · f adelante · b atrás · r rampa · k freno · l libre · ok/mal · x parar · fin\n");
  rig.print("# Eje actual: %s. Tras cada prueba anota 'ok' si el giro fue suave y en los dos sentidos.\n", AXIS_NAMES[ax]);
}

// Pulsos largos (> 1 s, tope de TestKit): se encadenan tramos de 500 ms renovados cada 400 ms.
// La cadena se corta sola si el eje deja de estar en OPEN_LOOP (x / parada / fallo).
uint32_t holdEnd = 0, nextKick = 0;
float holdDuty = 0.0f;

void startPulse(float duty, int after, uint32_t ms) {
  {
    hal::LockGuard g(rig.lock());
    c0 = rig.axis(ax).counts();
  }
  const uint32_t now = millis();
  if (ms > 1000) {
    holdEnd = now + ms;
    holdDuty = duty;
    nextKick = now + 400;
    rig.pulse(ax, duty, 500);
  } else {
    holdEnd = 0;
    rig.pulse(ax, duty, ms);
  }
  endAction = after;
  pulseEnd = now + ms;
}

void serviceHold() {
  if (holdEnd == 0) return;
  const uint32_t now = millis();
  if (static_cast<int32_t>(now - holdEnd) >= 0) { holdEnd = 0; return; }
  if (static_cast<int32_t>(now - nextKick) < 0) return;
  bool running;
  {
    hal::LockGuard g(rig.lock());
    running = rig.axis(ax).mode() == AxisMode::OPEN_LOOP;
  }
  if (!running) { holdEnd = 0; return; }  // parado por x, fallo o final: no relanzar
  const uint32_t left = holdEnd - now;
  rig.pulse(ax, holdDuty, left < 500 ? left : 500);
  nextKick = now + 400;
}
}  // namespace

void setup() {
  rig.begin("motores y canales del TB6612 en lazo abierto (eje libre primero)");
  help();
}

void loop() {
  rig.printEvents();
  serviceHold();
  // Durante el pulso: cuentas del encoder cada 100 ms (diagnóstico de encoder que no cuenta en marcha)
  static uint32_t lastC = 0;
  if (endAction && millis() - lastC >= 100) {
    lastC = millis();
    int64_t c[NUM_AXES];
    {
      hal::LockGuard g(rig.lock());
      for (int i = 0; i < NUM_AXES; ++i) c[i] = rig.axis(i).counts();
    }
    // Cuentas de los 3 encoders (absolutas): detecta encoders cruzados entre ejes
    rig.print("C,%lu,j1=%lld,j2=%lld,j3=%lld\n", static_cast<unsigned long>(millis()), static_cast<long long>(c[0]),
              static_cast<long long>(c[1]), static_cast<long long>(c[2]));
  }
  // Rampa: cada 100 ms un nuevo escalón de PWM (pulsos de 150 ms encadenados)
  if (rampStep >= 0 && millis() - rampT >= 100) {
    static const float seq[] = {0.07f, 0.14f, 0.21f, 0.28f, 0.35f, 0.28f, 0.21f, 0.14f, 0.07f, 0.0f,
                                -0.07f, -0.14f, -0.21f, -0.28f, -0.35f, -0.28f, -0.21f, -0.14f, -0.07f, 0.0f};
    rampT = millis();
    if (rampStep < static_cast<int>(sizeof(seq) / sizeof(seq[0]))) {
      rig.pulse(ax, seq[rampStep], 150);
      ++rampStep;
    } else {
      rampStep = -1;
      rig.stopAll();
      rig.print("# rampa terminada: ¿giró suave en ambos sentidos? (ok/mal)\n");
    }
  }
  if (endAction && static_cast<int32_t>(millis() - pulseEnd) >= 0) {
    int64_t c1;
    {
      hal::LockGuard g(rig.lock());
      c1 = rig.axis(ax).counts();
      // El pulso ya termina en libre; para la prueba de freno: duty 0 (IN1=IN2=1) 0,4 s y luego libre
      if (endAction == 1) {
        rig.axis(ax).enable();  // dentro del mismo cerrojo: no llega a ejecutarse ningún tick con PID
        rig.axis(ax).openLoop(0.0f, 400, millis(), true);
      }
    }
    rig.print("# fin del pulso: cuentas del encoder %+lld (si 0: revisa el encoder con t02)\n",
              static_cast<long long>(c1 - c0));
    endAction = 0;
  }

  char* l = rig.readLine();
  if (!l) { vTaskDelay(1); return; }
  bool consumed;
  const int act = rig.confirmed(l, &consumed);
  if (consumed) {
    switch (act) {
      case FWD: startPulse(pulseDuty, 2, pulseMs); break;
      case BACK: startPulse(-pulseDuty, 2, pulseMs); break;
      case BRAKE: startPulse(0.25f, 1, 600); break;
      case COAST: startPulse(0.25f, 2, 600); break;
      case RAMP: rampStep = 0; rampT = millis(); break;
      default: break;
    }
    return;
  }
  ParsedLine pl;
  if (!parseLine(l, pl) || pl.argc <= 0) return;
  if (strEq(pl.argv[0], "a") && pl.argc > 1) {
    const int a = parseAxis(pl.argv[1]);
    if (a >= 0 && a < 3) ax = a;
    rig.print("# eje %s (PWM GPIO%d, IN1 GPIO%d, IN2 GPIO%d)\n", AXIS_NAMES[ax], AXIS_PINS[ax].pwm, AXIS_PINS[ax].in1,
              AXIS_PINS[ax].in2);
  } else if (strEq(pl.argv[0], "f")) {
    askPulse(FWD, pl);
  } else if (strEq(pl.argv[0], "b")) {
    askPulse(BACK, pl);
  } else if (strEq(pl.argv[0], "r")) {
    rig.ask(RAMP, "rampa suave ±0,35 durante 2 s");
  } else if (strEq(pl.argv[0], "k")) {
    rig.ask(BRAKE, "pulso con FRENO al final");
  } else if (strEq(pl.argv[0], "l")) {
    rig.ask(COAST, "pulso con LIBRE al final");
  } else if (strEq(pl.argv[0], "nostall") || strEq(pl.argv[0], "stall")) {
    // Diagnóstico: sin vigilancia de calado el pulso dura entero aunque el encoder no cuente
    // (para ver qué PWM necesita un eje duro). Solo en RAM: al reiniciar vuelve el valor guardado.
    const bool off = strEq(pl.argv[0], "nostall");
    {
      hal::LockGuard g(rig.lock());
      rig.cfg.axis[ax].stallDuty = off ? 1.0f : 0.20f;
    }
    rig.print("# %s: vigilancia de calado %s\n", AXIS_NAMES[ax], off ? "DESACTIVADA (solo pruebas)" : "activada");
  } else if (strEq(pl.argv[0], "vmax") && pl.argc > 1) {
    // Tope de PWM del eje en RAM (maxDuty), nunca por encima del tope de pruebas compilado
    float v;
    if (!parseFloat(pl.argv[1], &v) || v <= 0.0f || v > TEST_APP_MAX_DUTY) {
      rig.print("# vmax fuera de rango (0 < v <= %.2f)\n", static_cast<double>(TEST_APP_MAX_DUTY));
    } else {
      {
        hal::LockGuard g(rig.lock());
        rig.cfg.axis[ax].maxDuty = v;
      }
      rig.print("# %s: PWM máx. %.2f (solo RAM)\n", AXIS_NAMES[ax], static_cast<double>(v));
    }
  } else if (strEq(pl.argv[0], "ok") || strEq(pl.argv[0], "mal")) {
    char name[24];
    snprintf(name, sizeof(name), "motor_%s", AXIS_NAMES[ax]);
    rig.result(name, strEq(pl.argv[0], "ok"), strEq(pl.argv[0], "ok") ? "giro correcto" : "revisar cableado IN1/IN2/PWM/VM");
  } else {
    help();
  }
}
