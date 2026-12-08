"""
Wayra · Capa de datos de la web.

La web NUNCA llama al modelo ni a Open-Meteo directamente: solo lee un pronóstico
ya calculado. Así la demo no depende de que la API responda en ese momento.

Hay tres proveedores intercambiables; todos devuelven el mismo objeto `Pronostico`:

  1. desde_forecast_npz(ruta)  -> el archivo forecast.npz del rol B (contrato B -> C).
  2. desde_tabla(df o ruta)     -> una tabla larga (CSV o Parquet) con el contrato de
                                   CONTRATO_DATOS.md. Útil si el backend prefiere tablas.
  3. sintetico()                -> datos de EJEMPLO generados aquí, para desarrollar la
                                   interfaz sin el modelo. NO es una predicción real.

`cargar_auto()` elige solo: usa forecast.npz si existe (variable de entorno
WAYRA_FORECAST, app/forecast.npz o data/forecast.npz) y si no, el sintético.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import reglas

WEB = Path(__file__).resolve().parent        # app/web/
RAIZ = WEB.parent.parent                       # raíz del repositorio
UTC_A_PERU = timedelta(hours=-5)

# Límites del dominio WRF (por si no está data/static.npz)
LAT_MIN, LAT_MAX = -10.2642, -8.4031
LON_MIN, LON_MAX = -78.033, -77.1036
NY, NX = 70, 35

COLUMNAS_CONTRATO = [
    "modelo", "hora_utc", "hora_local", "fila", "col", "lat", "lon", "altitud_m",
    "temperatura_c", "humedad_pct", "viento_kmh",
]


# ---------------------------------------------------------------------------
# Objeto común
# ---------------------------------------------------------------------------
@dataclass
class Campos:
    """Variables en unidades de la web, cada una (H, 70, 35). Fila 0 = SUR."""
    T_C: np.ndarray
    RH: np.ndarray
    viento_kmh: np.ndarray


@dataclass
class Pronostico:
    times_utc: pd.DatetimeIndex          # (H,) con zona UTC
    lats: np.ndarray                     # (70,) sur -> norte
    lons: np.ndarray                     # (35,) oeste -> este
    dem: np.ndarray                      # (70, 35) metros
    wayra: Campos                        # salida del modelo de downscaling (3 km)
    gfs: Campos                          # GFS interpolado a la misma grilla (27 km)
    generated_at: str
    fuente: str
    es_ejemplo: bool
    dem_es_real: bool = True
    # se calculan en __post_init__
    estado: dict = field(default_factory=dict)       # {'wayra': (H,70,35), 'gfs': ...}
    dt: dict = field(default_factory=dict)
    vb: dict = field(default_factory=dict)

    def __post_init__(self):
        hora_local = self.horas_locales().hour.values[:, None, None]
        for nombre, c in (("wayra", self.wayra), ("gfs", self.gfs)):
            e, d, v = reglas.clasificar(c.T_C, c.RH, c.viento_kmh, hora_local)
            self.estado[nombre], self.dt[nombre], self.vb[nombre] = e, d, v

    # -- utilidades --------------------------------------------------------
    @property
    def H(self) -> int:
        return len(self.times_utc)

    def horas_locales(self) -> pd.DatetimeIndex:
        return (self.times_utc + UTC_A_PERU).tz_localize(None)

    def celda(self, lat: float, lon: float) -> tuple[int, int]:
        """Celda de 3 km más cercana (fila, col)."""
        return int(np.abs(self.lats - lat).argmin()), int(np.abs(self.lons - lon).argmin())

    def serie(self, fila: int, col: int, modelo: str = "wayra") -> pd.DataFrame:
        """Las H horas de una celda, con semáforo y motivo."""
        c = self.wayra if modelo == "wayra" else self.gfs
        df = pd.DataFrame({
            "hora_utc": self.times_utc,
            "hora_local": self.horas_locales(),
            "temperatura_c": c.T_C[:, fila, col],
            "humedad_pct": c.RH[:, fila, col],
            "viento_kmh": c.viento_kmh[:, fila, col],
            "delta_t": self.dt[modelo][:, fila, col],
            "viento_boquilla_kmh": self.vb[modelo][:, fila, col],
            "semaforo": self.estado[modelo][:, fila, col],
        })
        df["motivo"] = [reglas.motivo(d, v, e) for d, v, e in
                        zip(df.delta_t, df.viento_boquilla_kmh, df.semaforo)]
        return df

    def tabla(self, modelo: str = "wayra") -> pd.DataFrame:
        """Tabla larga con el contrato de CONTRATO_DATOS.md (una fila por hora y celda)."""
        c = self.wayra if modelo == "wayra" else self.gfs
        H = self.H
        F, C = np.meshgrid(np.arange(NY), np.arange(NX), indexing="ij")
        rep = lambda a: np.tile(a.ravel(), H)
        return pd.DataFrame({
            "modelo": modelo,
            "hora_utc": np.repeat(self.times_utc, NY * NX),
            "hora_local": np.repeat(self.horas_locales(), NY * NX),
            "fila": rep(F), "col": rep(C),
            "lat": rep(self.lats[F]), "lon": rep(self.lons[C]),
            "altitud_m": rep(self.dem),
            "temperatura_c": c.T_C.ravel(),
            "humedad_pct": c.RH.ravel(),
            "viento_kmh": c.viento_kmh.ravel(),
            "delta_t": self.dt[modelo].ravel(),
            "semaforo": self.estado[modelo].ravel(),
        })


# ---------------------------------------------------------------------------
# Relieve y grilla
# ---------------------------------------------------------------------------
def cargar_static(ruta: str | None = None):
    """(lats, lons, dem, es_real). Busca data/static.npz (de Kaggle); si no está,
    usa un relieve aproximado del valle para que la demo corra igual."""
    candidatos = [ruta, os.environ.get("WAYRA_STATIC"), RAIZ / "data" / "static.npz"]
    for c in candidatos:
        if c and Path(c).exists():
            s = np.load(c)
            return (s["wrf_lats"].astype(float), s["wrf_lons"].astype(float),
                    s["dem"].astype(float), True)
    lats = np.linspace(LAT_MIN, LAT_MAX, NY)
    lons = np.linspace(LON_MIN, LON_MAX, NX)
    return lats, lons, _dem_aproximado(lats, lons), False


def _dem_aproximado(lats, lons):
    """Relieve de juguete: valle del Santa entre la Cordillera Negra (oeste) y la Blanca (este)."""
    LA, LO = np.meshgrid(lats, lons, indexing="ij")
    eje = -77.60 - 0.12 * (LA + 9.3)                      # el río se va al noroeste
    x = LO - eje
    fondo = 2300 + 900 * (LA + 10.26) / 1.86 * -1 + 900   # el valle baja hacia el norte
    blanca = 2600 * np.exp(-((x - 0.22) / 0.10) ** 2)
    negra = 1600 * np.exp(-((x + 0.20) / 0.12) ** 2)
    rampa = 1800 * np.clip(np.abs(x) / 0.25, 0, 1)
    return np.clip(fondo + rampa + blanca + negra, 500, 6000)


def _suavizar(a, k):
    """Media móvil k x k sobre los dos últimos ejes (simula la celda gruesa del GFS)."""
    p = k // 2
    pad = [(0, 0)] * (a.ndim - 2) + [(p, p), (p, p)]
    ap = np.pad(a, pad, mode="edge")
    out = np.zeros_like(a, dtype=float)
    for i in range(k):
        for j in range(k):
            out += ap[..., i:i + a.shape[-2], j:j + a.shape[-1]]
    return out / (k * k)


# ---------------------------------------------------------------------------
# Proveedor 1: forecast.npz del rol B
# ---------------------------------------------------------------------------
def _campos_desde_Y(Y) -> Campos:
    """Y (H, 70, 35, 4) = RH %, T K, U m/s, V m/s  ->  Campos en °C y km/h."""
    Y = np.asarray(Y, dtype=float)
    return Campos(T_C=Y[..., 1] - 273.15,
                  RH=np.clip(Y[..., 0], 0, 100),
                  viento_kmh=np.hypot(Y[..., 2], Y[..., 3]) * 3.6)


def _parse_times(times) -> pd.DatetimeIndex:
    return pd.to_datetime([str(t) for t in np.asarray(times)], format="%Y%m%d%H", utc=True)


def desde_forecast_npz(ruta, static_ruta: str | None = None) -> Pronostico:
    z = np.load(ruta, allow_pickle=False)
    for k in ("times", "Y", "gfs"):
        if k not in z.files:
            raise ValueError(f"{ruta} no tiene la clave '{k}' (ver CONTRATO_DATOS.md)")
    lats, lons, dem, real = cargar_static(static_ruta)
    gen = str(z["generated_at"]) if "generated_at" in z.files else "desconocido"
    return Pronostico(_parse_times(z["times"]), lats, lons, dem,
                      _campos_desde_Y(z["Y"]), _campos_desde_Y(z["gfs"]),
                      generated_at=gen, fuente=f"forecast.npz ({Path(ruta).name})",
                      es_ejemplo=False, dem_es_real=real)


# ---------------------------------------------------------------------------
# Proveedor 2: tabla larga (CSV / Parquet / DataFrame)
# ---------------------------------------------------------------------------
def desde_tabla(df_o_ruta, static_ruta: str | None = None, generated_at: str = "") -> Pronostico:
    if isinstance(df_o_ruta, (str, Path)):
        r = str(df_o_ruta)
        df = pd.read_parquet(r) if r.endswith(".parquet") else pd.read_csv(r)
    else:
        df = df_o_ruta
    falta = {"modelo", "hora_utc", "fila", "col", "temperatura_c", "humedad_pct", "viento_kmh"} - set(df.columns)
    if falta:
        raise ValueError(f"A la tabla le faltan columnas: {sorted(falta)}")
    lats, lons, dem, real = cargar_static(static_ruta)
    times = pd.DatetimeIndex(sorted(pd.to_datetime(df["hora_utc"], utc=True).unique()))
    idx_t = {t: i for i, t in enumerate(times)}

    def campos(m):
        d = df[df["modelo"] == m]
        out = {k: np.full((len(times), NY, NX), np.nan) for k in ("temperatura_c", "humedad_pct", "viento_kmh")}
        ti = pd.to_datetime(d["hora_utc"], utc=True).map(idx_t).to_numpy()
        for k in out:
            out[k][ti, d["fila"].to_numpy(), d["col"].to_numpy()] = d[k].to_numpy()
        return Campos(out["temperatura_c"], out["humedad_pct"], out["viento_kmh"])

    return Pronostico(times, lats, lons, dem, campos("wayra"), campos("gfs"),
                      generated_at=generated_at or "desconocido", fuente="tabla",
                      es_ejemplo=False, dem_es_real=real)


# ---------------------------------------------------------------------------
# Proveedor 3: datos sintéticos de EJEMPLO
# ---------------------------------------------------------------------------
def _clima_sintetico(dem, horas_locales, dia_idx, rng):
    """Ciclo diario plausible para diciembre (época de lluvias) en el Callejón de Huaylas."""
    z = dem / 1000.0
    expo = np.clip((dem - _suavizar(dem, 9)) / 700.0, -1, 1)           # >0 lomas expuestas, <0 quebradas
    h = horas_locales[:, None, None].astype(float)
    ciclo = np.cos(2 * np.pi * (h - 14) / 24)                       # 1 a las 14 h, -1 a las 2 h
    n_dias = dia_idx.max() + 1
    anom_t = rng.normal(0, 1.2, size=n_dias)[dia_idx][:, None, None]
    anom_rh = rng.normal(0, 8, size=n_dias)[dia_idx][:, None, None]   # días más secos o más nublados
    T = 33.5 - 6.5 * z + (6.5 + 1.5 * (z < 2.6)) * ciclo + anom_t    # Huaraz (3050 m) ~ 7 a 20 °C
    RH = 70 - 22 * ciclo - 4 * anom_t + anom_rh + 4 * (z - 3)        # húmedo en la madrugada
    RH = np.clip(RH + rng.normal(0, 2, size=T.shape), 15, 100)
    tarde = np.clip(np.sin(np.pi * (h - 9) / 10), 0, None)           # viento de valle por la tarde
    fuerza = rng.uniform(0.8, 1.6, size=n_dias)[dia_idx][:, None, None]
    V = 4 + tarde * fuerza * (9 + 12 * np.clip(expo, 0, None) + 4 * (z - 2.5)) + _suavizar(rng.gamma(2, 1.0, size=T.shape), 3)
    return T, RH, np.clip(V, 0, None)


def sintetico(horas: int = 72, inicio_utc: datetime | None = None, semilla: int = 7,
              static_ruta: str | None = None) -> Pronostico:
    lats, lons, dem, real = cargar_static(static_ruta)
    if inicio_utc is None:
        inicio_utc = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    times = pd.date_range(inicio_utc, periods=horas, freq="h", tz="UTC") if inicio_utc.tzinfo is None \
        else pd.date_range(inicio_utc, periods=horas, freq="h")
    loc = (times + UTC_A_PERU).tz_localize(None)
    dia = (loc.normalize() - loc.normalize()[0]).days.values

    rng = np.random.default_rng(semilla)
    T, RH, V = _clima_sintetico(dem, loc.hour.values, dia, rng)
    # El "GFS" ve un relieve suavizado (celda de ~27 km = 9 celdas de 3 km)
    rng = np.random.default_rng(semilla)
    Tg, RHg, Vg = _clima_sintetico(_suavizar(dem, 9), loc.hour.values, dia, rng)
    Vg = _suavizar(Vg, 9)
    return Pronostico(times, lats, lons, dem, Campos(T, RH, V), Campos(Tg, RHg, Vg),
                      generated_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                      fuente="datos sintéticos de ejemplo", es_ejemplo=True, dem_es_real=real)


def guardar_forecast_npz(p: Pronostico, ruta) -> None:
    """Escribe un Pronostico con el formato del contrato B -> C (útil para pruebas)."""
    def a_Y(c: Campos):
        # Se reparte el viento todo en U (la web solo usa la velocidad)
        return np.stack([c.RH, c.T_C + 273.15, c.viento_kmh / 3.6, np.zeros_like(c.T_C)], -1).astype(np.float32)
    np.savez_compressed(ruta, times=np.array(list(p.times_utc.strftime("%Y%m%d%H")), dtype="U10"),
                        Y=a_Y(p.wayra), gfs=a_Y(p.gfs), generated_at=np.array(str(p.generated_at)))


# ---------------------------------------------------------------------------
# Selección automática
# ---------------------------------------------------------------------------
def ruta_forecast() -> Path | None:
    for c in (os.environ.get("WAYRA_FORECAST"), RAIZ / "app" / "forecast.npz", RAIZ / "data" / "forecast.npz"):
        if c and Path(c).exists():
            return Path(c)
    return None


def cargar_auto(forzar_ejemplo: bool = False) -> Pronostico:
    r = None if forzar_ejemplo else ruta_forecast()
    return desde_forecast_npz(r) if r else sintetico()
