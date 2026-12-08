# Contrato de datos · Backend (rol B) → Web (rol C)

La web **solo lee un pronóstico ya calculado**. No llama al modelo ni a Open-Meteo.
Hay dos formas válidas de entregárselo; la web acepta cualquiera de las dos.

## Opción 1 (recomendada): `forecast.npz`

Es el contrato B → C ya acordado en `ROLES_B_C_D_instrucciones.txt`.

| Clave | Forma | Contenido |
|---|---|---|
| `times` | `(H,)` texto `U10` | `'YYYYMMDDHH'` en **UTC**, próximas 72 h |
| `Y` | `(H, 70, 35, 4)` float32 | Salida de `predict(W, times)`: `RH` %, `T` **K**, `U` m/s, `V` m/s. **Fila 0 = sur**, columna 0 = oeste |
| `gfs` | `(H, 70, 35, 4)` float32 | El GFS de Open-Meteo interpolado a la misma grilla, mismas unidades y orientación (para "GFS vs. Wayra") |
| `generated_at` | escalar texto | Cuándo se generó, por ejemplo `'2026-12-08 12:00 UTC'` |

Guardar así (importante: `times` como texto, no como objeto, porque la web lee con `allow_pickle=False`):

```python
np.savez_compressed("app/forecast.npz",
                    times=np.array(times, dtype="U10"),
                    Y=Y.astype(np.float32), gfs=gfs.astype(np.float32),
                    generated_at=np.array("2026-12-08 12:00 UTC"))
```

**Dónde ponerlo.** La web busca, en este orden:
1. la ruta de la variable de entorno `WAYRA_FORECAST`;
2. `app/forecast.npz`;
3. `data/forecast.npz`.

Si no encuentra ninguno, muestra **datos sintéticos de ejemplo** con un aviso amarillo.
La grilla y el relieve se leen de `data/static.npz` (de Kaggle) o de `WAYRA_STATIC`.

## Opción 2: tabla larga (CSV o Parquet)

Una fila por **modelo × hora × celda**. Se carga con `datos.desde_tabla("ruta.csv")`.

| Columna | Tipo | Descripción |
|---|---|---|
| `modelo` | texto | `"wayra"` (salida del modelo) o `"gfs"` (GFS interpolado) |
| `hora_utc` | fecha-hora | Hora en UTC |
| `hora_local` | fecha-hora | Hora de Perú (UTC − 5). Opcional al entregar; la web la calcula |
| `fila`, `col` | entero | Celda de la grilla 70 × 35 (fila 0 = sur) |
| `lat`, `lon` | float | Centro de la celda. Opcional |
| `altitud_m` | float | Del DEM. Opcional |
| `temperatura_c` | float | Temperatura a 2 m, °C |
| `humedad_pct` | float | Humedad relativa, % |
| `viento_kmh` | float | Velocidad del viento a 10 m, km/h (`sqrt(U²+V²) × 3.6`) |
| `delta_t` | float | Opcional: si no viene, la web lo calcula |
| `semaforo` | texto | Opcional: `verde` / `amarillo` / `rojo` / `noche`. Si no viene, la web lo calcula |

`Pronostico.tabla("wayra")` devuelve exactamente esta tabla (útil para el bot o para exportar).

## Qué calcula la web (en `reglas.py`)

- **Delta T** = T − Tw, con Tw por la fórmula de Stull (2011). **Criterio principal.**
  - 🟢 2 a 8 °C · 🟡 < 2 o 8 a 10 °C · 🔴 > 10 °C
- **Viento a la boquilla** = viento a 10 m × 0.7. **Criterio secundario**: si pasa de 15 km/h,
  la hora baja un nivel (verde → amarillo, amarillo → rojo). Calma (< 3 km/h) solo se avisa.
- Solo horas de luz (6 a. m. a 6 p. m.); el resto sale como `noche`.
- Umbrales en el diccionario `UMBRALES`; `reglas.cargar_umbrales("config.yaml")` los lee de un YAML
  con las mismas claves si el backend prefiere un `config.yaml`.

Fuente de los rangos de Delta T (a confirmar por el rol D): GRDC, *Spray Application Manual*,
módulo 10.3 "Temperature and humidity".

## Cómo probar el contrato sin el modelo

```bash
python app/web/generar_forecast_ejemplo.py --salida app/forecast.npz   # npz de ejemplo con el formato
streamlit run app/web/streamlit_app.py                                 # la web lo lee solo
```

Cuando exista el real, basta con reemplazar `app/forecast.npz`. **Ojo:** el de ejemplo no es el modelo;
bórrenlo antes de grabar la demo.
