"""
Modelo final de Wayra para el producto: predict(X, times). Corre en CPU y no depende del notebook.

Replica wayra_predict del notebook final: WR x ridge por píxel + (1 - WR) x promedio de las CNN elegidas.
En esta carpeta: config.json (SELECTED, WR, SEEDS), cnn_<nombre>_s<semilla>.pt, ridge.npz y stats.npz.
Además necesita data/static.npz (de Kaggle) para la grilla y el relieve.

    X     : (N, 17, 13, 4) secuencia horaria del GFS: RH %, T K, U m/s, V m/s. Fila 0 = norte
    times : (N,) 'YYYYMMDDHH' en UTC
    salida: (N, 70, 35, 4) mismas unidades. Fila 0 = sur

Para cada hora usa el GFS de t-4 a t+2; si falta alguna, la más cercana hacia t.
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[1]
MODELS = Path(__file__).resolve().parent
STATIC = ROOT / 'data' / 'static.npz'
FMT = '%Y%m%d%H'


def hour(t):
    return np.array([int(str(k)[-2:]) for k in t])


def lag_index(t, lags):
    ts = [datetime.strptime(str(k), FMT) for k in t]
    pos = {k: i for i, k in enumerate(ts)}
    out = np.zeros((len(ts), len(lags)), int)
    for i, k in enumerate(ts):
        for j, lag in enumerate(lags):
            for l2 in (range(lag, -1, -1) if lag >= 0 else range(lag, 1)):   # la más cercana hacia t
                idx = pos.get(k - timedelta(hours=l2))
                if idx is not None:
                    out[i, j] = idx
                    break
    return out


def make_windows(X, t, L, lags, G_CLIM):
    W = X[L]                                                   # (N, 7, 17, 13, 4)
    hl = (hour(t)[:, None] - np.array(lags)[None]) % 24
    return np.concatenate([W, W - G_CLIM[hl]], -1).astype(np.float32)


def ridge_predict(P, X, t, L, G_CLIM, CLIM_Y, k):
    h = hour(t)
    Z = (((X - G_CLIM[h]).reshape(len(X), -1) - P['mu']) / P['sd']) @ P['Vt'].T
    Fm = np.concatenate([Z[L[:, j]] for j in range(L.shape[1])], 1)
    ang = 2 * np.pi * h / 24
    feats = np.concatenate([Fm, Fm[:, :k] * np.sin(ang)[:, None], Fm[:, :k] * np.cos(ang)[:, None]], 1)
    A = np.c_[(feats - P['fm']) / P['fs'], np.ones(len(X))]
    out = (A @ P['W']).reshape(-1, 70, 35, 4) + CLIM_Y[h]
    out[..., 0] = np.clip(out[..., 0], 0, 100)
    return out.astype(np.float32)


class Res(nn.Module):
    def __init__(self, c, d):
        super().__init__()
        self.c1 = nn.Conv2d(c, c, 3, padding=d, dilation=d)
        self.c2 = nn.Conv2d(c, c, 3, padding=1)

    def forward(self, x):
        return x + self.c2(F.gelu(self.c1(F.gelu(x))))


class Net(nn.Module):
    def __init__(self, grid, dem, channels, arch='base', width=96):
        super().__init__()
        self.register_buffer('grid', grid, persistent=False)
        self.register_buffer('dem', dem, persistent=False)
        self.channels, self.arch = channels, arch
        w = width
        if arch == 'base':
            self.enc = nn.Sequential(nn.Conv2d(channels + 2, w, 3, padding=1), nn.GELU(),
                                     nn.Conv2d(w, w, 3, padding=1), nn.GELU())
            self.dec = nn.Sequential(nn.Conv2d(w + 12, w, 3, padding=1), nn.GELU(),
                                     nn.Conv2d(w, w, 3, padding=1), nn.GELU(), nn.Conv2d(w, 4, 1))
        else:
            self.enc = nn.Sequential(nn.Conv2d(channels + 2, w, 3, padding=1), Res(w, 1), Res(w, 2))
            if arch == 'res':
                self.dec = nn.Sequential(nn.Conv2d(w + 12, w, 3, padding=1), Res(w, 1), Res(w, 2), Res(w, 4),
                                         Res(w, 8), nn.GELU(), nn.Conv2d(w, 4, 1))
            elif arch == 'unet':
                self.inp = nn.Sequential(nn.Conv2d(w + 12, w, 3, padding=1), Res(w, 1))
                self.d1 = nn.Sequential(nn.Conv2d(w, 2 * w, 3, stride=2, padding=1), Res(2 * w, 1))
                self.d2 = nn.Sequential(nn.Conv2d(2 * w, 2 * w, 3, stride=2, padding=1), Res(2 * w, 1), Res(2 * w, 2))
                self.u2 = nn.Conv2d(4 * w, 2 * w, 3, padding=1)
                self.u1 = nn.Conv2d(3 * w, w, 3, padding=1)
                self.out = nn.Sequential(Res(w, 1), nn.GELU(), nn.Conv2d(w, 4, 1))
            else:
                raise ValueError(f'arquitectura desconocida: {arch}')
        self.static = nn.Parameter(torch.zeros(1, 8, 70, 35))

    def forward(self, x, h):
        B = x.shape[0]
        x = x.permute(0, 1, 4, 2, 3).reshape(B, self.channels, 17, 13)
        ang = 2 * np.pi * h / 24
        hh = torch.stack([torch.sin(ang), torch.cos(ang)], 1)[..., None, None].expand(B, 2, 17, 13)
        f = F.grid_sample(self.enc(torch.cat([x, hh], 1)), self.grid.expand(B, -1, -1, -1), align_corners=True)
        f = torch.cat([f, self.dem.expand(B, -1, -1, -1), self.static.expand(B, -1, -1, -1)], 1)
        if self.arch != 'unet':
            return self.dec(f).permute(0, 2, 3, 1)
        e0 = self.inp(f)
        e1 = self.d1(e0)
        e2 = self.d2(e1)
        up = lambda a, ref: F.interpolate(a, size=ref.shape[-2:], mode='bilinear', align_corners=False)
        u = F.gelu(self.u2(torch.cat([up(e2, e1), e1], 1)))
        u = F.gelu(self.u1(torch.cat([up(u, e0), e0], 1)))
        return self.out(u).permute(0, 2, 3, 1)


def geometry(static_path):
    with np.load(static_path) as st:
        glat, glon, wlat, wlon, dem = (st[k] for k in ('gfs_lats', 'gfs_lons', 'wrf_lats', 'wrf_lons', 'dem'))
    LAT, LON = np.meshgrid(wlat, wlon, indexing='ij')
    gy = (LAT - glat[0]) / (glat[-1] - glat[0]) * 2 - 1
    gx = (LON - glon[0]) / (glon[-1] - glon[0]) * 2 - 1
    grid = torch.tensor(np.stack([gx, gy], -1)[None], dtype=torch.float32)
    dz = lambda a: (a - a.mean()) / a.std()
    rel = dem - gaussian_filter(dem, 4, mode='nearest')
    gyd, gxd = np.gradient(dem)
    return grid, torch.tensor(np.stack([dz(dem), dz(rel), dz(gyd), dz(gxd)]), dtype=torch.float32)[None]


def archivos(models_dir=MODELS):
    """Pesos y estadísticas que predict necesita, según config.json."""
    base = Path(models_dir)
    nombres = ['config.json', 'stats.npz', 'ridge.npz']
    if (base / 'config.json').exists():
        cfg = json.loads((base / 'config.json').read_text(encoding='utf-8'))
        nombres += [f"cnn_{c['name']}_s{s}.pt" for c in cfg['SELECTED'] for s in cfg['SEEDS']]
    return [base / n for n in nombres]


def predict(X, times, models_dir=MODELS, static_path=STATIC, bs=64):
    models_dir = Path(models_dir)
    X = np.asarray(X, np.float32)
    times = np.asarray(times).astype(str)
    assert X.shape[1:] == (17, 13, 4) and len(X) == len(times), (X.shape, times.shape)

    cfg = json.loads((models_dir / 'config.json').read_text(encoding='utf-8'))
    lags = cfg['LAGS']
    with np.load(models_dir / 'stats.npz') as z:
        S = {k: z[k] for k in z.files}
    with np.load(models_dir / 'ridge.npz') as z:
        R = {k: z[k] for k in z.files}

    L = lag_index(times, lags)
    ridge = ridge_predict(R, X, times, L, S['G_CLIM'], S['CLIM_Y'], cfg['RIDGE']['k'])
    cnns = []

    W = make_windows(X, times, L, lags, S['G_CLIM'])
    grid, dem = geometry(static_path)
    clim = torch.tensor(S['CLIM_Y'], dtype=torch.float32)
    asd = torch.tensor(S['ASD_Y'], dtype=torch.float32)
    h = torch.tensor(hour(times), dtype=torch.long)
    for c in cfg['SELECTED']:
        por_semilla = []
        for seed in cfg['SEEDS']:
            net = Net(grid, dem, len(lags) * W.shape[-1], c['arch'], c['width'])
            net.load_state_dict(torch.load(models_dir / f"cnn_{c['name']}_s{seed}.pt", map_location='cpu'))
            net.eval()
            out = []
            with torch.no_grad():
                for s in range(0, len(W), bs):
                    x = torch.tensor((W[s:s + bs] - S['mu_x']) / S['sd_x'], dtype=torch.float32)
                    pr = clim[h[s:s + bs]] + net(x, h[s:s + bs].float()) * asd
                    pr[..., 0] = pr[..., 0].clamp(0, 100)
                    out.append(pr.numpy())
            por_semilla.append(np.concatenate(out))
        cnns.append(np.mean(por_semilla, 0))
    return cfg['WR'] * ridge + (1 - cfg['WR']) * np.mean(cnns, 0)
