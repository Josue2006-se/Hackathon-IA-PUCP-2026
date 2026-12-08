# Wayra · backend

Baja el GFS actual de Open-Meteo, lo pasa por el modelo del equipo y deja `app/forecast.npz` para la web y el bot.

```text
GFS (Open-Meteo) → pipeline.py → models/predict.py → app/forecast.npz → web (app/web)
                                                                      → lookup(lat, lon) para el bot
```

## Correr

Desde la raíz del repositorio, con Python 3.11 o superior y `data/static.npz` (pestaña *Data* de Kaggle):

```bash
pip install -r requirements.txt
python app/backend/pipeline.py                 # genera app/forecast.npz (--loop: cada 6 h)
python app/backend/consulta.py -9.53 -77.53    # prueba lookup (Huaraz)
```

Pruebas: `python -m unittest discover -s tests`

Para ver la web: `pip install -r app/web/requirements.txt` y `streamlit run app/web/streamlit_app.py`.

**Antes de la demo** hay que volver a correr el pipeline: `app/forecast.npz` está en el repo, pero envejece y la web
no oculta las horas que ya pasaron.

## `app/forecast.npz`

Cumple `app/web/CONTRATO_DATOS.md` y agrega `precip` y `modelo`. Se lee con `allow_pickle=False`.

| Clave | Forma | Contenido |
|---|---|---|
| `times` | `(H,)` U10 | `YYYYMMDDHH` UTC, desde la hora en que se generó (hasta 72) |
| `Y` | `(H, 70, 35, 4)` | Modelo: RH %, T K, U y V m/s. Fila 0 = sur |
| `gfs` | `(H, 70, 35, 4)` | GFS interpolado a la misma grilla |
| `precip` | `(H, 70, 35)` | Lluvia (mm) en las 4 h siguientes |
| `modelo` | texto | `real`, o `prueba` si no hay pesos |
| `generated_at` | texto | `YYYY-MM-DD HH:MM UTC` |

La escritura es atómica. Si Open-Meteo falla, se conserva el archivo anterior.

## Modelo

`models/predict.py` expone `predict(W, times) -> (N, 70, 35, 4)`, con `W` de forma `(N, 3, 17, 13, 4)`
(GFS en t-2, t-1, t). Usa `model_s10.pt`, `model_s11.pt`, `model_s12.pt` y `scalers.npz`, generados por
`train/submission_notebook.ipynb`. Si no hay ninguno, el pipeline usa un modelo de prueba y marca
`modelo = "prueba"`; si faltan algunos o fallan al cargar, se detiene con error.

## `lookup` para el bot

```python
from backend import lookup, FueraDeZona, SinPronostico    # con app/ en sys.path
r = lookup(-9.53, -77.53)
```

Devuelve `celda`, `altitud_m`, `modelo`, `horas` y `mejores` (ejemplo en `ejemplo_lookup.json`).

## Atención: dos semáforos distintos

| | Web (`app/web/reglas.py`) | `lookup` (`semaforo.py` + `config.yaml`) |
|---|---|---|
| Qué decide | Delta T; el viento fuerte baja un nivel | La peor entre viento, temperatura, humedad y lluvia |
| Lluvia | **No la usa** | Rojo desde 0.5 mm en las 4 h siguientes |

Para la misma hora y el mismo lugar pueden dar colores distintos. El equipo debe elegir uno antes de la demo.
