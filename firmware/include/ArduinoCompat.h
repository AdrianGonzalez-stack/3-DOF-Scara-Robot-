// Incluir en lugar de <Arduino.h> en los ficheros del proyecto.
// El core de Arduino define macros con nombres genéricos (p. ej. DISABLED en
// esp32-hal-gpio.h, solo para attachInterrupt) que chocan con los enums del control.
#pragma once

#include <Arduino.h>

#undef DISABLED
