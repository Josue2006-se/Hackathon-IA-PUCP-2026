"""Modelo real de Wayra: predict(W, times). Replica train/submission_notebook.ipynb (residuo sobre el GFS,
ensamble de 3 semillas). Los pesos y scalers.npz están en esta misma carpeta."""
from pathlib import Path
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
SEEDS = (10, 11, 12)
NC = 12


class Net(nn.Module):
    def __init__(self, grid, dem, w=64):
        super().__init__()
        # no persistentes: no están en el state_dict del notebook
        self.register_buffer('grid', grid, persistent=False)
        self.register_buffer('dem', dem, persistent=False)
        self.enc = nn.Sequential(nn.Conv2d(NC + 2, w, 3, padding=1), nn.GELU(),
                                 nn.Conv2d(w, w, 3, padding=1), nn.GELU())
        self.static = nn.Parameter(torch.zeros(1, 8, 70, 35))
        self.dec = nn.Sequential(nn.Conv2d(w + 9, w, 3, padding=1), nn.GELU(),
                                 nn.Conv2d(w, w, 3, padding=1), nn.GELU(),
                                 nn.Conv2d(w, 4, 1))

    def forward(self, x, h):
        B = x.shape[0]
        x = x.permute(0, 1, 4, 2, 3).reshape(B, NC, 17, 13)
        ang = 2 * np.pi * h / 24
        hh = torch.stack([torch.sin(ang), torch.cos(ang)], 1)[..., None, None].expand(B, 2, 17, 13)
        f = self.enc(torch.cat([x, hh], 1))
        f = F.grid_sample(f, self.grid.expand(B, -1, -1, -1), align_corners=True)
        f = torch.cat([f, self.dem.expand(B, -1, -1, -1), self.static.expand(B, -1, -1, -1)], 1)
        return self.dec(f).permute(0, 2, 3, 1)


def _geometry(st):
    glat, glon = st['gfs_lats'], st['gfs_lons']
    LAT, LON = np.meshgrid(st['wrf_lats'], st['wrf_lons'], indexing='ij')
    gy = (LAT - glat[0]) / (glat[-1] - glat[0]) * 2 - 1
    gx = (LON - glon[0]) / (glon[-1] - glon[0]) * 2 - 1
    grid = torch.tensor(np.stack([gx, gy], -1)[None], dtype=torch.float32)
    dem = st['dem']
    dem = torch.tensor((dem - dem.mean()) / dem.std(), dtype=torch.float32)[None, None]
    return grid, dem


def predict(W, times, models_dir=ROOT / 'models', static_path=ROOT / 'data' / 'static.npz'):
    st = np.load(static_path)
    sc = np.load(Path(models_dir) / 'scalers.npz')
    grid, dem = _geometry(st)
    W = np.asarray(W, np.float32)
    h = torch.tensor([int(str(t)[-2:]) for t in times], dtype=torch.long)
    x = torch.tensor((W - sc['mu_x']) / sc['sd_x'], dtype=torch.float32)
    now = torch.tensor(W[:, 2], dtype=torch.float32).permute(0, 3, 1, 2)
    G = F.grid_sample(now, grid.expand(len(W), -1, -1, -1), align_corners=True).permute(0, 2, 3, 1)
    base = G + torch.tensor(sc['bias'], dtype=torch.float32)[h]
    asd = torch.tensor(sc['anom_sd'], dtype=torch.float32)

    outs = []
    for s in SEEDS:
        net = Net(grid, dem)
        net.load_state_dict(torch.load(Path(models_dir) / f'model_s{s}.pt', map_location='cpu'))
        net.eval()
        with torch.no_grad():
            outs.append(base + net(x, h.float()) * asd)
    out = torch.stack(outs).mean(0)
    m = h == 0                      # 00 UTC: U y V = GFS + sesgo
    out[m, ..., 2:] = base[m, ..., 2:]
    return out.numpy()
