# Reporte del producto · Los Castores · Wayra, ¿cuándo fumigar?

**Equipo:** Los Castores
**Integrantes:** Josue Geraldo Ccahuantico López, Ronaldo Jhors Espinoza Ureta, Brayan Beker Armas Mollinedo, Miguel Angel Ruiz Tacas
**Producto:** https://wayra-asquni.streamlit.app (web) y el bot de Telegram [@Wayra_ASQUNI_bot](https://t.me/Wayra_ASQUNI_bot), que corre en local (ver [app/bot/README.md](app/bot/README.md))
**Video pitch:** https://youtu.be/9SaUye1IBZ4
**Repositorio:** https://github.com/Josue2006-se/Hackathon-IA-PUCP-2026

---

## 1. ¿Qué modelo o arquitectura usaron?

Es un ensamble de tres partes: 0.3 × un ridge por píxel + 0.7 × el promedio de dos redes convolucionales, una U-Net de
ancho 96 y una ResNet dilatada de ancho 96, cada una entrenada con 3 semillas (0, 1 y 2). Para cada hora `t` el modelo
recibe el GFS de `t-4` a `t+2` (7 horas, cuadros de 27 km, 17 × 13 celdas) con RH, T, U y V, más la anomalía de cada
hora respecto a la climatología horaria del GFS. Las redes codifican el GFS en su grilla, lo llevan a la grilla de 3 km
(70 × 35) con `grid_sample` y ahí le suman el relieve oficial (altura, relieve local, pendiente norte-sur y este-oeste)
y la hora del día en seno y coseno. El ridge usa las 80 primeras componentes principales del GFS de esas 7 horas. Todo
sale solo de la data oficial de Kaggle (`train.npz`, `test.npz`, `static.npz`).

Las redes predicen la anomalía sobre la climatología horaria del WRF, normalizada por variable. La pérdida es el RMSE
de cada variable ponderado por su desviación dividida entre el denominador oficial de la métrica, para que el viento
(U y V), que es lo que más resta al score, pese más. Se entrenan con AdamW (lr 0.002, weight decay 0.001), OneCycle,
ruido gaussiano de 0.05 en la entrada y dropout. Validamos con un corte temporal: entrenamos de febrero a mayo y
medimos en junio completo con la métrica oficial (solo las horas 0, 3, …, 21 UTC). Con esa validación comparamos 5
candidatos y elegimos el ensamble y el peso del ridge de forma voraz. El modelo final se reentrenó con todo febrero a
junio. Todo está en [train/submission_notebook.ipynb](train/submission_notebook.ipynb).

| | |
|---|---|
| Arquitectura | 0.3 × ridge por píxel (80 componentes) + 0.7 × promedio de U-Net96 (25 épocas) y ResNet dilatada 96 (40 épocas), 3 semillas cada una. Entrada: GFS de t-4 a t+2 y relieve |
| Parámetros / tamaño de los pesos | Unos 4.2 M de parámetros por U-Net y 1.2 M por ResNet (estimado por el tamaño de los archivos en float32). Pesos en total: unos 89 MB en [models/](models/) (6 redes de 4.7 a 17 MB y `ridge.npz` de 27 MB) |
| Score en el leaderboard público | 0.50355 |
| Score en tu validación local | 0.4749 (junio, métrica oficial) |
| Tiempo de inferencia (24 horas de pronóstico) y hardware | Unos 2.5 s para 24 horas y 8 s para las 72 horas que usa el producto, con `models/predict.py` en CPU (4 núcleos Intel Xeon de 2.1 GHz, sin GPU; medición de referencia, promedio de 3 corridas). Entrenamiento: unas 2 h en Kaggle con GPU T4 |

## 2. ¿Para quién es y qué problema le resuelve?

Es para el pequeño agricultor del Callejón de Huaylas (Huaraz, Recuay, Marcará, Carhuaz, Mancos, Yungay, Caraz) que
fumiga su chacra con mochila. Hoy decide la hora mirando el cielo o una app de clima general, que da un solo número
para toda una zona de 27 km, cuando en el valle la temperatura, la humedad y el viento cambian mucho con la altura y la
ladera. Si fumiga con mucho calor y aire seco, el producto se evapora; si hay viento fuerte, la deriva se lo lleva a
otra chacra o al agua; si llueve después, se lava. En todos los casos pierde dinero en producto y tiene que volver a
fumigar.

Con Wayra elige el día y ve, hora por hora, si es buena hora, con cuidado o mejor no, en su propia zona de 3 km, con el
motivo en una frase («mucho viento», «aire muy seco»). Así puede planificar la jornada con hasta 3 días de
anticipación y concentrar el trabajo en las mejores tandas de horas que la app le sugiere.

## 3. ¿Cuál es la propuesta de valor del producto?

Wayra le dice al agricultor, en su celular y en un vistazo, a qué hora de los próximos 3 días le conviene fumigar en su
chacra, para que el producto quede en la planta y no se pierda por evaporación o deriva.

## 4. ¿Por qué tu producto es diferente a algo usual?

Una app de clima común da el pronóstico del GFS o de otro modelo global, con cuadros de 27 km o más, que en un valle
andino promedian el fondo del valle con las cumbres. Wayra usa nuestro modelo para bajar ese pronóstico a 3 km
teniendo en cuenta el relieve, y la web muestra lado a lado el pronóstico global y el de Wayra para que se vea la
diferencia. Además, no le muestra al agricultor cuatro números que tenga que interpretar: los convierte en una
decisión concreta (verde, ámbar o rojo) usando el Delta T, el indicador que usan las guías de aplicación de
agroquímicos (*Spray Application Manual* de GRDC), y el viento a la altura de la boquilla.

Está pensada para quien la va a usar: se toca con el dedo (no hay deslizadores), funciona en el celular, nombra los
pueblos del valle y explica cada color en una frase. El bot de Telegram lleva el mismo semáforo a un canal que el
agricultor ya usa, con un aviso diario a las 6 p. m. con las mejores horas para fumigar de los próximos días.

## 5. ¿Cómo usa el producto la salida de tu modelo?

El flujo es:

```text
GFS (Open-Meteo) → app/backend/pipeline.py → models/predict.py → app/forecast.npz → web (app/web) y bot (app/bot)
```

[app/backend/pipeline.py](app/backend/pipeline.py) baja el GFS actual de Open-Meteo con `app/gfs_forecast.py` (el
mismo recorte de 17 × 13 celdas que la data de Kaggle) y lo pasa por [models/predict.py](models/predict.py), que carga
los mismos pesos de la submission y corre en CPU. El resultado son 72 horas de mapas de 70 × 35 celdas de 3 km con RH,
T, U y V, que se guardan en `app/forecast.npz` junto con el GFS interpolado y la lluvia de Open-Meteo. Con `--loop` lo
repite cada 6 horas. Si Open-Meteo falla, se conserva el archivo anterior.

La web (Streamlit) y el bot leen ese archivo. Para el punto que elige el usuario toman su celda de 3 km y calculan,
hora por hora, el Delta T (fórmula de Stull con T y RH) y el viento a la altura de la boquilla (con U y V). Con eso
pintan el semáforo: verde si el Delta T está entre 2 y 8 °C, ámbar si está por debajo de 2 o entre 8 y 10, rojo si
pasa de 10; si el viento supera 15 km/h, la hora baja un nivel; fuera de las 6 a. m. a 6 p. m. no se recomienda
fumigar. La web también pinta el mapa completo del valle con el color de cada celda y compara con el GFS. El bot usa
las mismas reglas y textos de la web (`app/web/reglas.py`, `datos.py`, `textos.py`). No usamos LLM ni otras
fuentes de datos además de la lluvia de Open-Meteo, que guarda el backend.

## 6. Limitaciones y próximos pasos

En la validación, el viento (U y V) es la parte más débil del modelo: en el diagnóstico del baseline explicaba más de
la mitad de lo que se pierde de score, y los errores más altos estaban en la tarde (hacia las 21 UTC, 4 p. m. en Perú),
en la ladera occidental, alrededor del río Santa y en el borde oeste de la grilla. El modelo se entrenó con febrero a
junio de 2024, así que en meses más secos o en temporada de lluvias puede ser menos confiable. Los umbrales del
semáforo vienen de una guía australiana (GRDC) y no los hemos validado con agricultores ni con una guía local. La web
publicada lee el `app/forecast.npz` que está en el repositorio, así que hay que volver a correr el pipeline para que
el pronóstico esté al día; el bot corre en local y solo responde mientras la terminal esté abierta.

Con más tiempo: correr el pipeline cada 6 horas en un servidor y desplegar el bot de forma permanente; usar la lluvia
en el semáforo de la web (hoy solo la usa la función `lookup` del backend, que tiene reglas distintas y que hay que
unificar); revisar los umbrales con SENASA o INIA y con agricultores del valle; ajustar el semáforo por cultivo y por
producto; mejorar el viento con más capacidad o más variables del relieve; y probar la app con usuarios reales para
medir cuánto producto y cuántas fumigadas se ahorran.
