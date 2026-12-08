"""
Wayra · GFS (Open-Meteo) -> predict -> data/forecast.npz

    python app/pipeline.py          # una vez
    python app/pipeline.py --loop   # repite cada 6 h

forecast.npz:
    times (H,) 'YYYYMMDDHH' UTC, desde la hora actual (hasta 72)
    Y     (H,70,35,4) salida del modelo: RH %, T K, U m/s, V m/s. Fila 0 = SUR
    gfs   (H,70,35,4) GFS de la misma hora interpolado a 3 km
    precip(H,70,35)   mm acumulados en las 4 h siguientes
    modelo 'real' | 'prueba'      generated_at 'YYYY-MM-DDTHH:MM:SSZ'
"""
import argparse
import os
import sys
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

import model
from gfs_forecast import LATS, LONS, get_gfs_forecast

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / 'data' / 'static.npz'
MODELS = ROOT / 'models'
FORECAST = ROOT / 'data' / 'forecast.npz'

HORAS = 72          # horas que se publican
HORAS_LLUVIA = 4    # se suman t+1 .. t+4
FMT = '%Y%m%d%H'


def cargar_static(path=STATIC):
    if not Path(path).exists():
        raise FileNotFoundError(f'No encuentro {path}. Bájalo de la pestaña Data de Kaggle (ver README).')
    with np.load(path) as d:
        st = {k: d[k] for k in d.files}
    # orientación: GFS fila 0 = norte, WRF fila 0 = sur, y la grilla que se descarga es la de static.npz
    assert st['gfs_lats'][0] > st['gfs_lats'][-1], 'gfs_lats[0] debe ser el norte'
    assert st['wrf_lats'][0] < st['wrf_lats'][-1], 'wrf_lats[0] debe ser el sur'
    assert np.allclose(st['gfs_lats'], LATS) and np.allclose(st['gfs_lons'], LONS), \
        'La grilla de gfs_forecast.py no coincide con static.npz'
    return st


def interpolar(campo, st):
    """(N,17,13,C) en grilla GFS -> (N,70,35,C) en grilla WRF, igual que en el entrenamiento."""
    grid, _ = model._geometry(st)
    x = torch.tensor(np.asarray(campo, np.float32)).permute(0, 3, 1, 2)
    o = F.grid_sample(x, grid.expand(len(x), -1, -1, -1), align_corners=True)
    return o.permute(0, 2, 3, 1).numpy()


def altura_gfs(st):
    """Altura aproximada que 've' el GFS: DEM promediado a la grilla gruesa e interpolado de vuelta."""
    ig = np.abs(st['wrf_lats'][:, None] - st['gfs_lats'][None]).argmin(1)
    jg = np.abs(st['wrf_lons'][:, None] - st['gfs_lons'][None]).argmin(1)
    grueso = np.full((len(st['gfs_lats']), len(st['gfs_lons'])), np.nan)
    for i in np.unique(ig):
        for j in np.unique(jg):
            grueso[i, j] = st['dem'][np.ix_(ig == i, jg == j)].mean()
    # fuera del dominio WRF se repite el borde
    filas = np.clip(np.arange(grueso.shape[0]), ig.min(), ig.max())
    cols = np.clip(np.arange(grueso.shape[1]), jg.min(), jg.max())
    grueso = grueso[np.ix_(filas, cols)]
    return interpolar(grueso[None, ..., None], st)[0, ..., 0]


def predict_prueba(W, times, st):
    """MODELO DE PRUEBA (no es el de Kaggle): GFS interpolado + gradiente térmico de 6.5 °C/km."""
    Y = interpolar(np.asarray(W)[:, 2], st)
    Y[..., 1] -= 0.0065 * (st['dem'] - altura_gfs(st))
    return Y


def archivos_modelo(models_dir=MODELS):
    return [Path(models_dir) / f'model_s{s}.pt' for s in model.SEEDS] + [Path(models_dir) / 'scalers.npz']


def elegir_modelo(models_dir=MODELS):
    """'real' si están todos los archivos, 'prueba' si no hay ninguno. A medias es un error."""
    faltan = [p.name for p in archivos_modelo(models_dir) if not p.exists()]
    if not faltan:
        return 'real'
    if len(faltan) == len(archivos_modelo(models_dir)):
        return 'prueba'
    raise FileNotFoundError(f'Modelo real incompleto en {models_dir}: faltan {", ".join(faltan)}')


def ventanas(X, times, objetivo):
    """(N,3,17,13,4) con t-2, t-1, t. Si falta una hora previa se repite la actual."""
    pos = {str(t): i for i, t in enumerate(times)}
    W = []
    for t in objetivo:
        i = pos[t]
        dt = datetime.strptime(t, FMT)
        W.append([X[pos.get((dt - timedelta(hours=lag)).strftime(FMT), i)] for lag in (2, 1, 0)])
    return np.asarray(W, np.float32)


def horas_objetivo(times, P, ahora):
    """Horas desde 'ahora' que tienen GFS y la lluvia completa de las 4 h siguientes."""
    pos = {str(t): i for i, t in enumerate(times)}
    objetivo, lluvia = [], []
    for k in range(HORAS):
        dt = ahora + timedelta(hours=k)
        t = dt.strftime(FMT)
        # Open-Meteo reporta la lluvia de la hora anterior: para t se suman t+1 .. t+4
        sig = [(dt + timedelta(hours=j)).strftime(FMT) for j in range(1, HORAS_LLUVIA + 1)]
        if t not in pos or any(s not in pos for s in sig):
            continue
        p = P[[pos[s] for s in sig]].sum(0)
        if np.isnan(p).any():     # sin dato de lluvia no se asume que no llueve
            continue
        objetivo.append(t)
        lluvia.append(p)
    return objetivo, np.asarray(lluvia, np.float32)


def guardar(path, **datos):
    """Escritura atómica: archivo temporal y renombrar."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.stem + '.tmp.npz')
    np.savez_compressed(tmp, **datos)
    for intento in range(10):     # en Windows falla si alguien está leyendo justo en ese instante
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if intento == 9:
                raise
            time.sleep(0.5)


def correr(salida=FORECAST, static_path=STATIC, models_dir=MODELS, descargar=None, ahora=None):
    st = cargar_static(static_path)
    ahora = (ahora or datetime.now(timezone.utc)).replace(minute=0, second=0, microsecond=0)
    modelo = elegir_modelo(models_dir)

    descargar = descargar or (lambda: get_gfs_forecast(
        forecast_hours=HORAS + HORAS_LLUVIA + 2, past_hours=3, with_precip=True))
    X, times, P = descargar()

    objetivo, lluvia = horas_objetivo(times, P, ahora)
    if not objetivo:
        raise RuntimeError('El GFS descargado no cubre ninguna hora desde ahora.')
    W = ventanas(X, times, objetivo)

    if modelo == 'real':
        Y = model.predict(W, objetivo, models_dir=models_dir, static_path=static_path)
    else:
        print('AVISO: no hay pesos en models/. Se usa el MODELO DE PRUEBA.', file=sys.stderr)
        Y = predict_prueba(W, objetivo, st)
    if Y.shape != (len(objetivo), 70, 35, 4) or not np.isfinite(Y).all():
        raise ValueError(f'Salida del modelo inválida: forma {Y.shape} o valores no finitos')
    Y[..., 0] = np.clip(Y[..., 0], 0, 100)

    guardar(salida,
            times=np.array(objetivo),
            Y=Y.astype(np.float32),
            gfs=interpolar(W[:, 2], st),
            precip=np.clip(interpolar(lluvia[..., None], st)[..., 0], 0, None),
            modelo=np.array(modelo),
            generated_at=np.array(datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')))
    print(f'{salida}: {len(objetivo)} h ({objetivo[0]} a {objetivo[-1]} UTC), modelo {modelo}')


def main():
    ap = argparse.ArgumentParser(description='Genera data/forecast.npz')
    ap.add_argument('--loop', action='store_true', help='repetir cada 6 h')
    a = ap.parse_args()
    while True:
        try:
            correr()
        except Exception:
            traceback.print_exc()
            print('ERROR: no se actualizó el pronóstico; se conserva el forecast.npz anterior.', file=sys.stderr)
            if not a.loop:
                sys.exit(1)
        if not a.loop:
            return
        time.sleep(6 * 3600)


if __name__ == '__main__':
    main()
