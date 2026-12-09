"""
Reglas del semáforo de Wayra.

El color de cada hora lo decide el Delta T (T - Tw), que sale solo de la
temperatura y la humedad: son las dos variables que el modelo predice mejor.
El viento entra después y nada más puede bajar la hora un nivel cuando sopla
fuerte, porque es la variable más floja del modelo (error de ~1.7 m/s, unos 6 km/h).

Rangos de Delta T tomados de GRDC, Spray Application Manual, módulo 10.3
"Temperature and humidity" (pendiente de revisión por el rol D):
https://grdc.com.au/resources-and-publications/grownotes/technical-manuals/spray-application-manual
De 2 a 8 °C es lo ideal; arriba de 8 y debajo de 2 hay que tener cuidado;
arriba de 10 no se recomienda aplicar.

Los umbrales están en UMBRALES. Si el backend usa un config.yaml con las mismas
claves, se cargan con cargar_umbrales().
"""
from __future__ import annotations

import numpy as np

VERDE, AMARILLO, ROJO, NOCHE = "verde", "amarillo", "rojo", "noche"
NIVELES = [VERDE, AMARILLO, ROJO]   # el índice sube conforme empeora

COLORES = {
    VERDE: "#4f8a3c",      # chacra
    AMARILLO: "#e2a72e",   # quinua madura
    ROJO: "#b9442e",       # arcilla
    NOCHE: "#cfd3d6",
}
ETIQUETAS = {
    VERDE: "Buena hora para fumigar",
    AMARILLO: "Se puede, pero con cuidado",
    ROJO: "Mejor no fumigues ahora",
    NOCHE: "Es de noche, espera la mañana",
}

UMBRALES = {
    "dt_verde_min": 2.0,        # Delta T en °C
    "dt_verde_max": 8.0,
    "dt_rojo": 10.0,
    "viento_fuerte_kmh": 15.0,  # en la boquilla; si lo pasa, la hora baja un nivel
    "viento_calma_kmh": 3.0,    # solo se avisa (posible inversión), no cambia el color
    "factor_boquilla": 0.7,     # paso aproximado del viento a 10 m a unos 2 m
    "hora_inicio": 6,           # horas de luz, hora de Perú
    "hora_fin": 18,             # la última hora que se recomienda empieza a las 17:00
}


def cargar_umbrales(ruta_yaml: str) -> dict:
    import yaml
    with open(ruta_yaml, encoding="utf-8") as f:
        u = yaml.safe_load(f) or {}
    return {**UMBRALES, **{k: v for k, v in u.items() if k in UMBRALES}}


def bulbo_humedo_stull(T_c, RH):
    """Temperatura de bulbo húmedo en °C (Stull, 2011, J. Appl. Meteor. Climatol. 50: 2267-2269).
    Vale más o menos para HR entre 5 y 99 % y T entre -20 y 50 °C."""
    T = np.asarray(T_c, dtype=float)
    RH = np.clip(np.asarray(RH, dtype=float), 1.0, 100.0)
    return (T * np.arctan(0.151977 * np.sqrt(RH + 8.313659))
            + np.arctan(T + RH) - np.arctan(RH - 1.676331)
            + 0.00391838 * RH ** 1.5 * np.arctan(0.023101 * RH)
            - 4.686035)


def delta_t(T_c, RH):
    return np.maximum(np.asarray(T_c, float) - bulbo_humedo_stull(T_c, RH), 0.0)


def viento_boquilla(viento10_kmh, u=UMBRALES):
    return np.asarray(viento10_kmh, float) * u["factor_boquilla"]


def es_de_dia(hora_local, u=UMBRALES):
    h = np.asarray(hora_local)
    return (h >= u["hora_inicio"]) & (h < u["hora_fin"])


def clasificar(T_c, RH, viento10_kmh, hora_local, u=UMBRALES):
    """Devuelve (estado, delta_t, viento en la boquilla). Funciona con arreglos de cualquier forma."""
    dt = delta_t(T_c, RH)
    vb = viento_boquilla(viento10_kmh, u)

    nivel = np.where((dt >= u["dt_verde_min"]) & (dt <= u["dt_verde_max"]), 0,
                     np.where(dt > u["dt_rojo"], 2, 1))
    nivel = np.minimum(nivel + (vb > u["viento_fuerte_kmh"]).astype(int), 2)

    estado = np.array(NIVELES, dtype=object)[nivel]
    estado = np.where(es_de_dia(hora_local, u), estado, NOCHE)
    return estado, dt, vb


def motivo(dt, vb, estado, u=UMBRALES) -> str:
    """La razón de una hora, en una o dos frases cortas."""
    if estado == NOCHE:
        return "Wayra solo recomienda horas con luz, de 6 a. m. a 6 p. m."
    if dt < u["dt_verde_min"]:
        txt = f"El aire está muy húmedo (Delta T {dt:.1f} °C): la gota no seca y escurre de la hoja."
    elif dt > u["dt_rojo"]:
        txt = f"El aire está muy seco (Delta T {dt:.1f} °C): el producto se evapora antes de llegar a la planta."
    elif dt > u["dt_verde_max"]:
        txt = f"El aire está algo seco (Delta T {dt:.1f} °C): usa gota más gruesa."
    else:
        txt = f"Humedad y temperatura en su punto (Delta T {dt:.1f} °C)."
    if vb > u["viento_fuerte_kmh"]:
        enlace = "Pero" if u["dt_verde_min"] <= dt <= u["dt_verde_max"] else "Además"
        txt += f" {enlace} corre viento fuerte, {vb:.0f} km/h: el producto se puede ir a la chacra vecina."
    elif vb < u["viento_calma_kmh"]:
        txt += " Casi no corre viento: fíjate que la nube de la fumigación no se quede flotando."
    return txt
