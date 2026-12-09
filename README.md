# Wayra · ¿Cuándo fumigar?

Semáforo hora por hora para que un agricultor del Callejón de Huaylas sepa cuándo fumigar en las próximas 72 h.

- **Video pitch:** [pendiente]
- **Integrantes:** [pendiente]

```text
GFS (Open-Meteo) → app/backend/pipeline.py → models/predict.py → app/forecast.npz → web (app/web) y bot
```

## Instalar y correr

Requiere Python 3.11 o superior y `data/static.npz`, que se baja de la pestaña *Data* de la competencia
[hackathon-ia-pucp-2026](https://www.kaggle.com/competitions/hackathon-ia-pucp-2026) (no se incluye en el repo).

```bash
pip install -r requirements.txt           # 1. instalar (mejor dentro de un entorno virtual)
python app/backend/pipeline.py            # 2. bajar el GFS y generar app/forecast.npz (--loop: cada 6 h)
python app/backend/consulta.py -9.53 -77.53   # 3. probar lookup (Huaraz)
```

Web: `pip install -r app/web/requirements.txt` y `streamlit run app/web/streamlit_app.py`.
Detalle del backend en [app/backend/README.md](app/backend/README.md).

Pruebas: `python -m unittest discover -s tests`

## Modelo

El mismo de la submission de Kaggle: 0.3 × un ridge por píxel + 0.7 × el promedio de dos redes (una U-Net de ancho 96 y
una ResNet dilatada de ancho 96), con 3 semillas cada una. Usan el GFS de t-4 a t+2 y el relieve.
Score en validación (junio): 0.475.

`models/predict.py` lo corre en CPU con `config.json`, `stats.npz`, `ridge.npz` y los `cnn_*.pt`.
Sin ninguno de ellos, el pipeline usa un **modelo de prueba** y lo marca como `modelo = "prueba"`.
Si faltan algunos o fallan al cargar, se detiene con error.

## Reglas del semáforo

La web usa [app/web/reglas.py](app/web/reglas.py) (ver [app/web/README.md](app/web/README.md)) y `lookup` usa
[app/backend/config.yaml](app/backend/config.yaml). Las diferencias están en el README del backend.

## Estructura

```text
app/web/      página en Streamlit
app/backend/  pipeline.py  consulta.py  semaforo.py  config.yaml
app/          forecast.npz  gfs_forecast.py
models/       predict.py, pesos y escaladores
data/         static.npz (no se sube)
train/        notebooks de entrenamiento
tests/
```

El GFS de Open-Meteo se usa solo como entrada del producto, nunca para entrenar.

## Referencia

Carhuancho, C. et al. (2025). *Generating high-resolution climate data in the Andes using artificial intelligence.*
Artificial Intelligence in Geosciences, 6, 100143. https://doi.org/10.1016/j.aiig.2025.100143
