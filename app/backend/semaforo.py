"""Semáforo de fumigación. Todos los umbrales salen de config.yaml."""
from pathlib import Path

import numpy as np
import yaml

CONFIG = Path(__file__).resolve().parent / 'config.yaml'
VERDE, AMBAR, ROJO = 'verde', 'ambar', 'rojo'
_ORDEN = {VERDE: 0, AMBAR: 1, ROJO: 2}


def cargar_config(path=CONFIG):
    with open(path, encoding='utf-8') as f:
        return yaml.safe_load(f)


def viento_kmh(U, V, cfg):
    """Viento en la boquilla (km/h) a partir de U y V a 10 m (m/s)."""
    return np.sqrt(np.square(U) + np.square(V)) * 3.6 * cfg['factor_boquilla']


def estado_viento(v, cfg):
    lo, hi = cfg['viento_kmh']['verde']
    (a_lo, _), (_, a_hi) = cfg['viento_kmh']['ambar']
    if v < a_lo or v > a_hi:
        return ROJO
    return VERDE if lo <= v <= hi else AMBAR


def estado_temperatura(T, cfg):
    c = cfg['temperatura_c']
    if T >= c['rojo_desde']:
        return ROJO
    return VERDE if c['verde'][0] <= T <= c['verde'][1] else AMBAR


def estado_humedad(rh, cfg):
    c = cfg['humedad_pct']
    if rh <= c['rojo_hasta']:
        return ROJO
    return VERDE if rh > c['verde_mayor_que'] else AMBAR


def estado_lluvia(p, cfg):
    c = cfg['lluvia_4h_mm']
    if p >= c['rojo_desde']:
        return ROJO
    return VERDE if p < c['cero_tolerancia'] else AMBAR


def _num(x):
    return f'{x:.1f}'.removesuffix('.0')


def evaluar(viento, T_C, RH, lluvia_mm, hora_local, cfg):
    """
    viento en km/h (ya en la boquilla), T en °C, RH en %, lluvia en mm (4 h siguientes),
    hora_local 0-23. Devuelve (estado, motivos).
    """
    # 2 decimales: quita el ruido de float32 en los bordes (p. ej. 25.000006 °C)
    viento, T_C, RH, lluvia_mm = (round(float(x), 2) for x in (viento, T_C, RH, lluvia_mm))
    partes = [
        (estado_viento(viento, cfg), f'viento {_num(viento)} km/h'),
        (estado_temperatura(T_C, cfg), f'temperatura {_num(T_C)} °C'),
        (estado_humedad(RH, cfg), f'humedad {_num(RH)} %'),
        (estado_lluvia(lluvia_mm, cfg), f'lluvia {_num(lluvia_mm)} mm'),
    ]
    estado = max((e for e, _ in partes), key=_ORDEN.get)
    motivos = [m for e, m in partes if e != VERDE]
    inicio, fin = cfg['horas_permitidas_local']
    if not inicio <= hora_local < fin:
        return ROJO, ['fuera de horario'] + motivos
    return estado, motivos
