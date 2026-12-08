# Wayra · ¿Cuándo fumigar?

Semáforo hora por hora para que un agricultor del Callejón de Huaylas sepa cuándo fumigar en las próximas 72 h.

- **Video pitch:** [pendiente]
- **Integrantes:** [pendiente]

```text
GFS (Open-Meteo) → app/pipeline.py → modelo → data/forecast.npz → app/semaforo.py → lookup(lat, lon) → bot y web
```

## Instalar y correr

Requiere Python 3.11 o superior y `data/static.npz`, que se baja de la pestaña *Data* de la competencia
[hackathon-ia-pucp-2026](https://www.kaggle.com/competitions/hackathon-ia-pucp-2026) (no se incluye en el repo).

```bash
pip install -r requirements.txt           # 1. instalar (mejor dentro de un entorno virtual)
python app/pipeline.py                    # 2. bajar el GFS y generar data/forecast.npz (--loop: cada 6 h)
python app/backend.py -9.53 -77.53        # 3. probar lookup (Huaraz)
```

Pruebas: `python -m unittest discover -s tests`

## Modelo

El mismo de la submission de Kaggle (`train/submission_notebook.ipynb`): una CNN que corrige el GFS interpolado
a 3 km usando el relieve, con ventana de 3 horas (t-2, t-1, t) y promedio de 3 semillas.

`models/` debe tener `model_s10.pt`, `model_s11.pt`, `model_s12.pt` y `scalers.npz`.
Sin ninguno de ellos, el pipeline usa un **modelo de prueba** (interpolación y corrección por altura) y lo marca
como `modelo = "prueba"`. Si faltan solo algunos o fallan al cargar, el pipeline se detiene con error.

## Reglas del semáforo

Los umbrales están en [app/config.yaml](app/config.yaml). Se evalúan viento en la boquilla (viento a 10 m × 0.7),
temperatura, humedad y lluvia en las 4 h siguientes. Una condición en rojo hace roja la hora; sin rojos y con algún
ámbar, es ámbar. Solo se recomiendan inicios entre las 06:00 y las 17:00 (hora de Perú).

## Para el bot y la web

```python
from backend import lookup, FueraDeZona, SinPronostico    # con app/ en sys.path
r = lookup(-9.53, -77.53)
```

Ejemplo de salida: [app/ejemplo_lookup.json](app/ejemplo_lookup.json) (recortado a 6 horas).

- `hora_local`, `inicio` y `fin` son texto `YYYY-MM-DDTHH:MM` en hora de Perú.
- `mejores` tiene hasta 3 ventanas y puede venir vacía.
- `FueraDeZona`: el punto está fuera de latitud −10.26 a −8.40, longitud −78.03 a −77.10.
- `SinPronostico`: no hay `forecast.npz` o ya venció.

`data/forecast.npz`: `times` (UTC), `Y` y `gfs` (H, 70, 35, 4 = RH %, T K, U, V m/s; fila 0 = sur),
`precip` (H, 70, 35; mm en las 4 h siguientes), `modelo` y `generated_at`.

## Estructura

```text
app/     pipeline.py  semaforo.py  backend.py  model.py  config.yaml  gfs_forecast.py
models/  pesos y escaladores
data/    static.npz y forecast.npz (no se suben)
train/   notebooks de entrenamiento
tests/
```

El GFS de Open-Meteo se usa solo como entrada del producto, nunca para entrenar.

## Referencia

Carhuancho, C. et al. (2025). *Generating high-resolution climate data in the Andes using artificial intelligence.*
Artificial Intelligence in Geosciences, 6, 100143. https://doi.org/10.1016/j.aiig.2025.100143
