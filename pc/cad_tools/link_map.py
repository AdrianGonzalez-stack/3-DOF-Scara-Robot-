"""Asignación de cada instancia del ensamblaje a un eslabón del robot.

Grupos:
  base     fijo al suelo
  j1       gira con J1 (corona, columnas, placa superior, motor y husillo de Z, finales de Z)
  j2       carro Z (codo): sube y baja con d2 y gira con J1
  j3       antebrazo: gira con J3 sobre el carro
  gripper  pinza (va con J3; las cremalleras se abren y cierran)

La propuesta se hace por nombre de pieza + posición geométrica (explicada en
`reason`). Las asignaciones con confianza "baja" se listan para revisión.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import numpy as np

# Reglas por nombre (prefijo del producto, número de instancia opcional).
# (patrón regex sobre "Producto#n", grupo, confianza, motivo)
RULES = [
    (r"^Base#\d+$", "base", "alta", "carcasa de la base apoyada en el suelo (z mín. = -68 mm)"),
    (r"^PlatoBase#\d+$", "base", "media", "plato fijo entre los dos rodamientos axiales de J1"),
    (r"^Pinion_Base#\d+$", "base", "alta", "piñón de J1 en el eje del motor fijo (x = 85 mm)"),
    (r"^motor_dc#3$", "base", "alta", "motor de J1, fijo en la base junto al piñón"),
    (r"^SoporteMotor#3$", "base", "alta", "soporte del motor de J1"),
    (r"^RodAxial_104x80mm#\d+$", "base", "baja", "rodamiento axial de J1 (una pista fija y otra giratoria)"),
    (r"^PlatoSuperior_Base_0#\d+$", "j1", "alta", "corona de 64 dientes solidaria al giro de J1"),
    (r"^PlatoInferior_Base#\d+$", "j1", "media", "plato inferior que aprieta los rodamientos; gira con la corona"),
    (r"^Columna#\d+$", "j1", "alta", "varillas guía de Z (r = 50 mm), giran con J1"),
    (r"^LimiteSuperoior#\d+$", "j1", "alta", "placa superior que une las columnas"),
    (r"^Tornillo_sin_fin#\d+$", "j1", "alta", "husillo de Z (gira sobre sí mismo, va montado en J1)"),
    (r"^acoplador#\d+$", "j1", "alta", "acoplamiento motor Z - husillo"),
    (r"^motor_dc#1$", "j1", "media", "motor de Z bajo el husillo; gira con J1 (cable con torsión)"),
    (r"^SoporteMotor#1$", "j1", "media", "soporte del motor de Z"),
    (r"^Rod_22x8mm#3$", "j1", "alta", "rodamiento superior del husillo en la placa superior"),
    (r"^FinalCarrera#3$", "j1", "media", "final de Z abajo (home) sobre la corona"),
    (r"^FinalCarrera#4$", "j1", "media", "final de Z arriba bajo la placa superior"),
    (r"^fin_carrera_soporte_superior#\d+$", "j1", "alta", "soporte del final de Z arriba"),
    (r"^Codo#\d+$", "j2", "alta", "cuerpo del codo (carro Z)"),
    (r"^Codo_superior#\d+$", "j2", "alta", "tapa superior del codo"),
    (r"^Cobertura_Codo#\d+$", "j2", "alta", "cubierta del codo"),
    (r"^Rod_22x8mm#[12]$", "j2", "alta", "rodamientos radiales del eje de J3 en el codo"),
    (r"^RodAxial_42x25mm#\d+$", "j2", "media", "rodamientos axiales de J3 (pista fija en el codo)"),
    (r"^motor_dc#2$", "j2", "alta", "motor de J3 colgado del codo"),
    (r"^SoporteMotor#2$", "j2", "alta", "soporte del motor de J3"),
    (r"^Polea_16mm#\d+$", "j2", "alta", "polea motriz de 16 mm en el motor de J3"),
    (r"^FinalCarrera#[12]$", "j3", "alta", "finales de J3 (inicio/fin): apoyados en el antebrazo (distancia 0), su palanca toca el codo"),
    (r"^antebrazo\s*#\d+$", "j3", "alta", "antebrazo"),
    (r"^Polea44mm#\d+$", "j3", "alta", "polea conducida de 44 mm, solidaria al antebrazo"),
    (r"^Barra_150mm#\d+$", "j3", "baja", "eje de J3 (puede ir fijo al antebrazo o al codo)"),
    (r"^(tapa_pinza|Caja_Servo|Servomotor|Pinion_Pinza)#\d+$", "gripper", "alta", "cuerpo de la pinza"),
    (r"^Cremallera_Pinza#\d+$", "gripper", "alta", "dedo/cremallera de la pinza (móvil al abrir/cerrar)"),
    # diseño final (cad/Ensamblaje_Final): tapa de la base en dos mitades, accionador y finales de J1, pinza v2
    (r"^Tapa_Base_mitad_[AB]#\d+$", "base", "alta", "tapa de la base (fija), dos mitades impresas"),
    (r"^FinalCarrera#[56]$", "base", "alta", "finales de J1 (inicio/fin) en las peanas de la tapa"),
    (r"^Accionador_J1#\d+$", "j1", "alta", "accionador de faldón de los finales de J1, gira con la corona"),
    (r"^(Carcasa|Tapa_pinza|Pinon)_v2#\d+$", "gripper", "alta", "cuerpo de la pinza v2"),
    (r"^(Cremallera|Mordaza)_v2#\d+$", "gripper", "alta", "cremallera/mordaza de la pinza v2 (móvil al abrir/cerrar)"),
    (r"^Brazo_SG90#\d+$", "gripper", "alta", "brazo en cruz del SG90, encajado en el piñón v2.2 (gira con él)"),
    (r"^Tensor_(Soporte_superior|Soporte_inferior|Buje_[OI]|Anillo_[OI])#\d+$", "j2", "alta", "tensor de la correa de J3, fijo al codo"),
    (r"^Rod_22x8mm#[45]$", "j2", "alta", "rodillos del tensor de J3, fijos al codo"),
    (r"^Correa_J3#\d+$", "j2", "alta", "correa de J3 entre la polea motriz, el tensor y la polea conducida"),
    (r"^(Torn|Tuer|Aran)_base_", "base", "alta", "tornillería de la base"),
    (r"^(Torn|Tuer|Aran)_j1_", "j1", "alta", "tornillería de la columna"),
    (r"^(Torn|Tuer|Aran)_j2_", "j2", "alta", "tornillería del codo"),
    (r"^(Torn|Tuer|Aran)_j3_", "j3", "alta", "tornillería del antebrazo"),
    (r"^(Torn|Tuer|Aran)_gripper_", "gripper", "alta", "tornillería de la pinza"),
]

GROUPS = ("base", "j1", "j2", "j3", "gripper")


def classify(instance_path: str) -> dict:
    leaf = instance_path.split("/")[-1]
    for pat, group, conf, reason in RULES:
        if re.match(pat, leaf):
            return {"group": group, "confidence": conf, "reason": reason}
    if "pinza" in instance_path.lower():
        return {"group": "gripper", "confidence": "media", "reason": "dentro del subensamblaje de la pinza"}
    return {"group": "base", "confidence": "baja", "reason": "sin regla: se asume fija (revisar)"}


def build_link_map(instance_paths: list[str]) -> dict:
    parts = {}
    for p in instance_paths:
        parts[p] = classify(p)
    ambiguous = [p for p, v in parts.items() if v["confidence"] == "baja"]
    return {"groups": list(GROUPS), "parts": parts, "ambiguous": ambiguous}


def write_yaml(link_map: dict, path: str | Path, joints: dict | None = None) -> None:
    import yaml
    doc = {
        "descripcion": "Mapa de eslabones generado por pc/cad_tools/link_map.py a partir del STEP. "
                       "Revisar las piezas de confianza baja.",
        "grupos": link_map["groups"],
        "ejes": joints or {},
        "piezas": {k: v for k, v in link_map["parts"].items()},
        "ambiguas": link_map["ambiguous"],
    }
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        yaml.safe_dump(doc, fh, allow_unicode=True, sort_keys=False, width=120)
