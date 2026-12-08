# Wayra · Web (Streamlit)

Semáforo hora por hora para las próximas 72 h que le dice a un agricultor del Callejón de Huaylas
**cuándo conviene fumigar** su chacra, con el pronóstico bajado de 27 km (GFS) a 3 km (modelo Wayra).

![Inicio](capturas/inicio.png)

## Cómo correrla (un solo comando después de instalar)

Desde la **raíz del repositorio**:

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r app/web/requirements.txt
streamlit run app/web/streamlit_app.py
```

Se abre en el navegador en `http://localhost:8501`.

- Con `data/static.npz` (de Kaggle, ver `data/README.md`) el mapa usa el relieve oficial.
  Sin él, usa un relieve aproximado y la web igual corre.
- Con `app/forecast.npz` (lo genera el backend) la web muestra el pronóstico real del modelo.
  Sin él, muestra **datos sintéticos de ejemplo** y lo avisa en pantalla.

## Qué muestra

| Parte | Para qué |
|---|---|
| Selector de ubicación | Huaraz, Recuay, Marcará, Carhuaz, Mancos, Yungay, Caraz u otra coordenada |
| Deslizador de horas (0–71) | Elegir cualquier hora de los próximos 3 días |
| Tarjeta grande | Color de la hora elegida y el motivo, con Delta T, temperatura, humedad y viento |
| "Tus mejores horas" | Las 3 mejores ventanas, p. ej. «Hoy 6–9 a. m.: buena hora para fumigar» |
| Franja de 72 h | Semáforo de cada hora, Wayra (3 km) arriba y GFS (27 km) abajo |
| Mapa del valle | Celdas de 3 km coloreadas sobre el relieve, con los pueblos y tu chacra |
| GFS vs. Wayra | Mapas lado a lado, horas verdes de cada uno y la curva de Delta T en tu chacra |

![GFS vs. Wayra](capturas/gfs_vs_wayra.png)

## Cómo decide el color

1. **Delta T** (criterio principal), calculado con temperatura y humedad, que son las variables que el
   modelo predice mejor: 🟢 2–8 °C · 🟡 < 2 o 8–10 °C · 🔴 > 10 °C.
2. **Viento** (criterio secundario): es la variable menos precisa del modelo (~6 km/h de error), así que
   solo **baja la hora un nivel** si pasa de 15 km/h a la altura de la boquilla.
3. Solo se recomiendan horas de luz (6 a. m. a 6 p. m.).

Detalles y fuente en [`CONTRATO_DATOS.md`](CONTRATO_DATOS.md) y [`reglas.py`](reglas.py).

## Archivos

```text
app/web/
├── streamlit_app.py            ← la web
├── datos.py                    ← capa de datos: forecast.npz, tabla o datos sintéticos
├── reglas.py                   ← Delta T (Stull) y reglas del semáforo
├── textos.py                   ← ventanas de horas y frases en español
├── ubicaciones.py              ← pueblos del valle
├── generar_forecast_ejemplo.py ← crea un forecast.npz de ejemplo con el formato del contrato
├── CONTRATO_DATOS.md           ← qué debe entregar el backend
├── tests/test_web.py           ← pruebas:  python -m pytest app/web/tests -q
└── capturas/
```

## Pendiente

- Conectar el `forecast.npz` real del backend (rol B) con el modelo de Kaggle (rol A).
- Fuente de los umbrales revisada por el rol D (SENASA, FAO o INIA si hay).
- Lluvia de Open-Meteo como filtro extra (no sale del modelo).
- Bot de Telegram (siguiente paso del rol C).
