# Qué necesita la web del backend

La web no corre el modelo: solo lee un pronóstico ya calculado. Acepta dos formatos.

## 1. `forecast.npz` (el acordado)

| Clave | Forma | Contenido |
|---|---|---|
| `times` | `(H,)`, texto `U10` | `YYYYMMDDHH` en UTC, las próximas 72 horas |
| `Y` | `(H, 70, 35, 4)`, float32 | Salida de `predict(W, times)`: RH en %, T en kelvin, U y V en m/s. Fila 0 al sur, columna 0 al oeste |
| `gfs` | `(H, 70, 35, 4)`, float32 | El GFS de Open-Meteo interpolado a la misma grilla, con las mismas unidades y orientación |
| `generated_at` | texto | Cuándo se generó, por ejemplo `2026-12-08 12:00 UTC` |

`times` tiene que ir como texto y no como objeto, porque la web abre el archivo con
`allow_pickle=False`:

```python
np.savez_compressed("app/forecast.npz",
                    times=np.array(times, dtype="U10"),
                    Y=Y.astype(np.float32),
                    gfs=gfs.astype(np.float32),
                    generated_at=np.array("2026-12-08 12:00 UTC"))
```

La web lo busca en este orden: la variable de entorno `WAYRA_FORECAST`, `app/forecast.npz` y
`data/forecast.npz`. Si no encuentra ninguno, muestra datos de ejemplo con un aviso. La grilla y el
relieve salen de `data/static.npz` (o de `WAYRA_STATIC`).

## 2. Tabla larga en CSV o Parquet

Una fila por modelo, hora y celda. Se carga con `datos.desde_tabla("archivo.csv")`.

| Columna | Descripción |
|---|---|
| `modelo` | `wayra` o `gfs` |
| `hora_utc` | Fecha y hora en UTC |
| `fila`, `col` | Celda de la grilla de 70 × 35 (fila 0 al sur) |
| `temperatura_c` | Temperatura a 2 m, en °C |
| `humedad_pct` | Humedad relativa, en % |
| `viento_kmh` | Velocidad del viento a 10 m, en km/h (`sqrt(U² + V²) × 3.6`) |
| `hora_local`, `lat`, `lon`, `altitud_m`, `delta_t`, `semaforo` | Opcionales; la web los calcula si faltan |

`Pronostico.tabla("wayra")` devuelve una tabla con este mismo formato, por si el bot la necesita.

## Lo que calcula la web

Está en `reglas.py`:

- Delta T = T − Tw, con Tw según Stull (2011). Verde de 2 a 8 °C, amarillo por debajo de 2 o de
  8 a 10, rojo por encima de 10. Fuente: GRDC, *Spray Application Manual*, módulo 10.3.
- Viento en la boquilla = viento a 10 m × 0.7. Si pasa de 15 km/h la hora baja un nivel. Por debajo
  de 3 km/h solo se avisa del riesgo de inversión.
- Solo horas de 6 a. m. a 6 p. m.; las demás salen como `noche`.

Los umbrales están en el diccionario `UMBRALES`. Si el backend tiene un `config.yaml` con las mismas
claves, `reglas.cargar_umbrales("config.yaml")` lo lee.

## Para probar sin el modelo

```bash
python app/web/generar_forecast_ejemplo.py --salida app/forecast.npz
streamlit run app/web/streamlit_app.py
```

Ese archivo tiene datos inventados. Hay que borrarlo antes de grabar la demo.
