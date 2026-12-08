"""
Wayra · Reglas del semáforo para fumigar.

Criterio principal: índice Delta T (T - Tw), calculado solo con temperatura y
humedad relativa, las variables que el modelo predice mejor.
Criterio secundario: el viento. Solo puede BAJAR la hora un nivel cuando es
fuerte, porque es la variable más débil del modelo (error ~1.7 m/s ≈ 6 km/h).

Fuente de los rangos de Delta T (a confirmar por el rol D):
  GRDC, Spray Application Manual, módulo 10.3 "Temperature and humidity"
  https://grdc.com.au/resources-and-publications/grownotes/technical-manuals/spray-application-manual
  Rango favorable 2–8 °C; precaución por encima de 8 y por debajo de 2;
  por encima de 10 °C no se recomienda aplicar.

Todos los umbrales están en UMBRALES para ajustarlos sin tocar la lógica.
Si el rol B entrega su config.yaml, se puede cargar con `cargar_umbrales()`.
"""
from __future__ import annotations

import numpy as np

VERDE, AMARILLO, ROJO, NOCHE = "verde", "amarillo", "rojo", "noche"
NIVELES = [VERDE, AMARILLO, ROJO]          # orden de peor a mejor: índice mayor = peor

COLORES = {
    VERDE: "#2e9e44",
    AMARILLO: "#f2b705",
    ROJO: "#d64545",
    NOCHE: "#9aa3ad",
}
ETIQUETAS = {
    VERDE: "Buena hora para fumigar",
    AMARILLO: "Fumiga con precaución",
    ROJO: "No fumigues",
    NOCHE: "De noche: no se recomienda",
}

UMBRALES = {
    # Delta T (°C): criterio principal
    "dt_verde_min": 2.0,
    "dt_verde_max": 8.0,
    "dt_rojo": 10.0,
    # Viento a la altura de la boquilla (km/h): criterio secundario
    "viento_fuerte_kmh": 15.0,      # si lo supera, la hora baja un nivel
    "viento_calma_kmh": 3.0,        # solo se avisa (riesgo de inversión), no cambia el color
    "factor_boquilla": 0.7,         # de 10 m a ~2 m
    # Horas de luz (hora de Perú)
    "hora_inicio": 6,
    "hora_fin": 18,                 # la última hora recomendable empieza a las 17:00
}


def cargar_umbrales(ruta_yaml: str) -> dict:
    """Lee umbrales desde un YAML (por ejemplo el config.yaml del rol B)."""
    import yaml
    with open(ruta_yaml, encoding="utf-8") as f:
        u = yaml.safe_load(f) or {}
    return {**UMBRALES, **{k: v for k, v in u.items() if k in UMBRALES}}


def bulbo_humedo_stull(T_c, RH):
    """Temperatura de bulbo húmedo (°C) con la fórmula de Stull (2011).
    Válida aprox. para RH 5–99 % y T -20–50 °C, a nivel del mar.
    Stull, R. (2011). Wet-bulb temperature from relative humidity and air temperature.
    J. Appl. Meteor. Climatol., 50, 2267–2269."""
    T = np.asarray(T_c, dtype=float)
    RH = np.clip(np.asarray(RH, dtype=float), 1.0, 100.0)
    return (T * np.arctan(0.151977 * np.sqrt(RH + 8.313659))
            + np.arctan(T + RH) - np.arctan(RH - 1.676331)
            + 0.00391838 * RH ** 1.5 * np.arctan(0.023101 * RH)
            - 4.686035)


def delta_t(T_c, RH):
    """Delta T = T - Tw (°C). Siempre >= 0."""
    return np.maximum(np.asarray(T_c, float) - bulbo_humedo_stull(T_c, RH), 0.0)


def viento_boquilla(viento10_kmh, u=UMBRALES):
    return np.asarray(viento10_kmh, float) * u["factor_boquilla"]


def es_de_dia(hora_local, u=UMBRALES):
    h = np.asarray(hora_local)
    return (h >= u["hora_inicio"]) & (h < u["hora_fin"])


def clasificar(T_c, RH, viento10_kmh, hora_local, u=UMBRALES):
    """Clasifica (vectorizado). Devuelve (estado, delta_t, viento_boquilla_kmh).
    estado: array de textos 'verde' | 'amarillo' | 'rojo' | 'noche'."""
    dt = delta_t(T_c, RH)
    vb = viento_boquilla(viento10_kmh, u)

    # 1) Nivel base por Delta T: 0 verde, 1 amarillo, 2 rojo
    nivel = np.where((dt >= u["dt_verde_min"]) & (dt <= u["dt_verde_max"]), 0,
                     np.where(dt > u["dt_rojo"], 2, 1))
    # 2) Filtro suave de viento: si es fuerte, baja un nivel
    nivel = np.minimum(nivel + (vb > u["viento_fuerte_kmh"]).astype(int), 2)

    estado = np.array(NIVELES, dtype=object)[nivel]
    estado = np.where(es_de_dia(hora_local, u), estado, NOCHE)
    return estado, dt, vb


def motivo(dt, vb, estado, u=UMBRALES) -> str:
    """Frase corta con la razón de una hora (escalares)."""
    if estado == NOCHE:
        return "Fuera del horario de luz (6 a. m. a 6 p. m.)"
    partes = []
    if dt < u["dt_verde_min"]:
        partes.append(f"Delta T {dt:.1f} °C: aire muy húmedo, la gota escurre")
    elif dt > u["dt_rojo"]:
        partes.append(f"Delta T {dt:.1f} °C: aire muy seco, el producto se evapora")
    elif dt > u["dt_verde_max"]:
        partes.append(f"Delta T {dt:.1f} °C: aire algo seco")
    else:
        partes.append(f"Delta T {dt:.1f} °C: dentro del rango ideal (2–8)")
    if vb > u["viento_fuerte_kmh"]:
        partes.append(f"viento fuerte {vb:.0f} km/h (baja un nivel)")
    elif vb < u["viento_calma_kmh"]:
        partes.append(f"calma {vb:.0f} km/h: posible inversión, ojo con la deriva")
    return "; ".join(partes)
