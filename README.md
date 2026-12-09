# Wayra · ¿Cuándo fumigar?

Equipo **Los Castores**, Hackathon IA PUCP 2026.

Semáforo hora por hora para que un agricultor del Callejón de Huaylas sepa cuándo fumigar en las próximas 72 h.

- **Web:** https://wayra-asquni.streamlit.app
- **Bot de Telegram:** [@Wayra_ASQUNI_bot](https://t.me/Wayra_ASQUNI_bot). Corre en local: solo responde mientras alguien
  del equipo lo tenga encendido (ver [app/bot/README.md](app/bot/README.md)).
- **Video pitch:** https://youtu.be/9SaUye1IBZ4
- **Integrantes:** Josue Geraldo Ccahuantico López, Ronaldo Jhors Espinoza Ureta, Brayan Beker Armas Mollinedo, Miguel Angel Ruiz Tacas
- **Reporte del producto:** [REPORTE_PRODUCTO.md](REPORTE_PRODUCTO.md)

```text
GFS (Open-Meteo) → app/backend/pipeline.py → models/predict.py → app/forecast.npz → web (app/web) y bot
```

## Instalar y correr

Requiere Python 3.11 o superior. `data/static.npz` (relieve y grilla, 10 KB) ya viene en el repo; el resto de la data
de la competencia [hackathon-ia-pucp-2026](https://www.kaggle.com/competitions/hackathon-ia-pucp-2026) solo hace falta
para reentrenar (ver [data/README.md](data/README.md)).

```bash
pip install -r requirements.txt           # 1. instalar (mejor dentro de un entorno virtual)
python app/backend/pipeline.py            # 2. bajar el GFS y generar app/forecast.npz (--loop: cada 6 h)
python app/backend/consulta.py -9.53 -77.53   # 3. probar lookup (Huaraz)
```

Web: `pip install -r app/web/requirements.txt` y `streamlit run app/web/streamlit_app.py`.
Detalle del backend en [app/backend/README.md](app/backend/README.md).

Bot de Telegram: `pip install -r app/bot/requirements.txt`, poner el token en `app/bot/.env` y `python app/bot/bot.py`.
Los pasos completos (crear el bot con @BotFather, token, Windows) están en [app/bot/README.md](app/bot/README.md).

Pruebas: `python -m unittest discover -s tests` (backend) y `python -m pytest app/bot/tests app/web/tests` (bot y web).

## Modelo

El mismo de la submission de Kaggle: 0.3 × un ridge por píxel + 0.7 × el promedio de dos redes (una U-Net de ancho 96 y
una ResNet dilatada de ancho 96), con 3 semillas cada una. Usan el GFS de t-4 a t+2 y el relieve.
Score en validación (junio): 0.4749. Score público en Kaggle: 0.50355.

`models/predict.py` lo corre en CPU con `config.json`, `stats.npz`, `ridge.npz` y los `cnn_*.pt`.
Pronosticar 24 horas tarda unos 2.5 s en CPU (4 núcleos Intel Xeon de 2.1 GHz, medición de referencia).
Sin ninguno de ellos, el pipeline usa un **modelo de prueba** y lo marca como `modelo = "prueba"`.
Si faltan algunos o fallan al cargar, se detiene con error.

Los pesos (unos 89 MB) están en [models/](models/), así que no hay que bajarlos de otro lado.

## Reproducir el entrenamiento

El notebook es [train/submission_notebook.ipynb](train/submission_notebook.ipynb). Usa solo la data oficial.

1. En Kaggle, crea un notebook nuevo con *File → Import Notebook* y sube `train/submission_notebook.ipynb`.
2. En *Settings → Accelerator* elige una GPU (sin GPU tarda muchas horas).
3. En *Add Input* adjunta la competencia `hackathon-ia-pucp-2026` (el notebook busca `train.npz`, `test.npz`,
   `static.npz` y `sample_submission.csv` en `/kaggle/input`).
4. *Run all*. Al terminar quedan `submission.csv` y la carpeta `wayra_model/` en el *Output*.
5. Baja `wayra_model/` y copia su contenido (`config.json`, `stats.npz`, `ridge.npz` y los seis `cnn_*.pt`) a `models/`.

El notebook compara 5 candidatos con 3 semillas cada uno en la validación de junio, elige el ensamble y reentrena el
elegido con todo febrero a junio. La corrida completa tarda unas 2 horas en Kaggle con una GPU T4. Con `QUICK = True` en la primera
celda hace una prueba de pocos minutos (1 semilla, 1 época).

## Reglas del semáforo

La web usa [app/web/reglas.py](app/web/reglas.py) (ver [app/web/README.md](app/web/README.md)) y `lookup` usa
[app/backend/config.yaml](app/backend/config.yaml). Las diferencias están en el README del backend.

## Estructura

```text
app/web/      página en Streamlit
app/backend/  pipeline.py  consulta.py  semaforo.py  config.yaml
app/          forecast.npz  gfs_forecast.py
models/       predict.py, pesos y escaladores
data/         static.npz (sí se sube; train.npz y test.npz no)
train/        notebooks de entrenamiento
tests/
```

El GFS de Open-Meteo se usa solo como entrada del producto, nunca para entrenar.

## Referencia

Carhuancho, C. et al. (2025). *Generating high-resolution climate data in the Andes using artificial intelligence.*
Artificial Intelligence in Geosciences, 6, 100143. https://doi.org/10.1016/j.aiig.2025.100143
