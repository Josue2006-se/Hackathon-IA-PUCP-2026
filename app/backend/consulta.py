"""
Wayra · lookup(lat, lon) para el bot. Solo lee app/forecast.npz; nunca llama a Open-Meteo.

    python app/backend/consulta.py -9.28 -77.60
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'app'))

from backend import semaforo  # noqa: E402

STATIC = ROOT / 'data' / 'static.npz'
FORECAST = ROOT / 'app' / 'forecast.npz'

LAT_ZONA = (-10.26, -8.40)
LON_ZONA = (-78.03, -77.10)
UTC_PERU = timedelta(hours=-5)
ISO = '%Y-%m-%dT%H:%M'


class FueraDeZona(ValueError):
    """El punto no está dentro del área que cubre el modelo."""


class SinPronostico(RuntimeError):
    """No hay forecast.npz o ya venció: hay que correr app/backend/pipeline.py."""


def _leer(path):
    if not Path(path).exists():
        raise SinPronostico('Todavía no hay pronóstico. Corre: python app/backend/pipeline.py')
    with np.load(path) as d:          # se carga todo y se cierra, para no bloquear al pipeline
        return {k: d[k] for k in d.files}


def mejores_ventanas(horas, n=3):
    """Bloques consecutivos del mismo día y color. Verdes primero (más largos, más cercanos), luego ámbar."""
    bloques = []
    previo = None
    for h in horas:
        t = datetime.strptime(h['hora_local'], ISO)
        estado = h['estado']
        if estado == semaforo.ROJO:
            previo = None
            continue
        if previo and previo['estado'] == estado and previo['_fin'] == t and previo['_ini'].date() == t.date():
            previo['_fin'] = t + timedelta(hours=1)
        else:
            previo = {'estado': estado, '_ini': t, '_fin': t + timedelta(hours=1)}
            bloques.append(previo)
    bloques.sort(key=lambda b: (b['estado'] != semaforo.VERDE, -(b['_fin'] - b['_ini']), b['_ini']))
    return [{'inicio': b['_ini'].strftime(ISO), 'fin': b['_fin'].strftime(ISO), 'estado': b['estado']}
            for b in bloques[:n]]


def lookup(lat: float, lon: float, forecast_path=FORECAST, static_path=STATIC, ahora=None) -> dict:
    lat, lon = float(lat), float(lon)
    if not (LAT_ZONA[0] <= lat <= LAT_ZONA[1] and LON_ZONA[0] <= lon <= LON_ZONA[1]):
        raise FueraDeZona(
            f'El punto ({lat:.4f}, {lon:.4f}) está fuera de la zona que cubre Wayra: '
            f'latitud {LAT_ZONA[0]} a {LAT_ZONA[1]}, longitud {LON_ZONA[0]} a {LON_ZONA[1]}.')

    f = _leer(forecast_path)
    with np.load(static_path) as st:
        i = int(np.abs(st['wrf_lats'] - lat).argmin())
        j = int(np.abs(st['wrf_lons'] - lon).argmin())
        altitud = float(st['dem'][i, j])

    cfg = semaforo.cargar_config()
    ahora = (ahora or datetime.now(timezone.utc)).replace(minute=0, second=0, microsecond=0, tzinfo=None)

    horas = []
    for k, t in enumerate(f['times']):
        utc = datetime.strptime(str(t), '%Y%m%d%H')
        if utc < ahora:
            continue
        local = utc + UTC_PERU
        RH, T, U, V = (float(x) for x in f['Y'][k, i, j])
        viento = float(semaforo.viento_kmh(U, V, cfg))
        estado, motivos = semaforo.evaluar(viento, T - 273.15, RH, f['precip'][k, i, j], local.hour, cfg)
        horas.append({'hora_local': local.strftime(ISO), 'estado': estado, 'motivos': motivos,
                      'viento_kmh': round(viento, 1), 'T_C': round(T - 273.15, 1), 'RH': round(RH, 1),
                      'gfs_T_C': round(float(f['gfs'][k, i, j, 1]) - 273.15, 1)})
    if not horas:
        raise SinPronostico('El pronóstico guardado ya venció. Corre: python app/backend/pipeline.py')

    return {'celda': (i, j), 'altitud_m': altitud, 'modelo': str(f['modelo']),
            'horas': horas, 'mejores': mejores_ventanas(horas)}


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit('Uso: python app/backend/consulta.py LAT LON   (ej. -9.28 -77.60)')
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        print(json.dumps(lookup(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=1))
    except (FueraDeZona, SinPronostico) as e:
        sys.exit(str(e))
