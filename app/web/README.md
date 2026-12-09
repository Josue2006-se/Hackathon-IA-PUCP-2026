# Wayra, la web

Wayra le dice a un agricultor del Callejón de Huaylas a qué hora le conviene fumigar en los
próximos tres días. Toma el pronóstico global (GFS, cuadros de 27 km), lo baja a 3 km con nuestro
modelo y lo convierte en un semáforo hora por hora para su zona.

![Inicio](capturas/inicio.png)

## Cómo correrla

Desde la raíz del repositorio:

```bash
python -m venv .venv
source .venv/bin/activate          # en Windows: .venv\Scripts\activate
pip install -r app/web/requirements.txt
streamlit run app/web/streamlit_app.py
```

Se abre en `http://localhost:8501`. Hay que correrla desde la raíz para que Streamlit tome
`.streamlit/config.toml` (colores y tipografía).

Dos archivos opcionales cambian lo que se ve:

- `data/static.npz`, de Kaggle (ya está en el repo): el mapa usa el relieve oficial y muestra la altitud.
  Sin él usa uno aproximado y oculta la altitud.
- `app/forecast.npz`, que genera el backend: la web muestra el pronóstico del modelo. Sin él muestra
  datos de ejemplo y lo avisa arriba de la página.

## Qué hay en la página

- Arriba, el nombre del lugar y su altitud (por ejemplo, «Huaraz · 3 183 m.s.n.m.»).
- Selector de lugar (Huaraz, Recuay, Marcará, Carhuaz, Mancos, Yungay, Caraz o coordenadas).
- Botones para elegir el día (Hoy, Mañana, Pasado mañana) y, debajo, un botón por cada hora de luz
  (6 a. m. a 5 p. m.) pintado con el color del semáforo. Al abrir, queda elegida la primera buena
  hora del día. No hay deslizadores: todo se toca con el dedo.
- Una tarjeta con la respuesta (buena hora, con cuidado o mejor no), el motivo en una frase y los
  datos de Delta T, temperatura, humedad y viento.
- Las tres mejores tandas de horas de los próximos días.
- El mapa del valle con cada zona de 3 km coloreada sobre el relieve.
- Una pestaña que pone el pronóstico global (27 km) y Wayra (3 km) lado a lado, con la franja de
  72 horas y la curva de cada variable en tu chacra.
- «Lo que Wayra cuida por ti» y, en el pie, las fuentes.

Si no hay `app/forecast.npz`, la página muestra datos de ejemplo y lo dice en una línea pequeña
debajo del lugar. Con el pronóstico real esa línea no aparece.

![Wayra frente al pronóstico global](capturas/gfs_vs_wayra.png)

En el celular las columnas se apilan y los botones de hora quedan de tres en tres:

<img src="capturas/celular.png" width="300" alt="Wayra en el celular">

## Cómo se decide el color

El color lo pone el Delta T, que sale de la temperatura y la humedad: verde entre 2 y 8 °C,
amarillo por debajo de 2 o entre 8 y 10, rojo por encima de 10.

El viento ajusta: si pasa de 15 km/h a la altura de la boquilla, la hora baja un nivel.

Fuera de las 6 a. m. a 6 p. m. no se recomienda fumigar.

Los rangos de Delta T vienen del *Spray Application Manual* de GRDC (módulo 10.3). Los detalles
están en `reglas.py` y en `CONTRATO_DATOS.md`.

## Archivos

| Archivo | Qué hace |
|---|---|
| `streamlit_app.py` | La página |
| `datos.py` | Lee `forecast.npz`, una tabla o genera datos de ejemplo |
| `reglas.py` | Delta T (fórmula de Stull) y reglas del semáforo |
| `estilo.py` | Colores, tipografía, logo y piezas HTML |
| `textos.py` | Fechas, horas y frases |
| `ubicaciones.py` | Pueblos del valle |
| `generar_forecast_ejemplo.py` | Escribe un `forecast.npz` de prueba con el formato acordado |
| `static/` | Tipografías (Fraunces y Work Sans, licencia OFL) e ícono |
| `tests/` | Pruebas: `python -m pytest app/web/tests -q` |

## Pendiente

- Cargar el `forecast.npz` real del backend con el modelo de Kaggle.
- Revisar los umbrales con una guía local (SENASA o INIA) si la encontramos.
- Sumar la lluvia de Open-Meteo como filtro.
- Bot de Telegram: listo en `app/bot/`, falta probarlo con el token real.
