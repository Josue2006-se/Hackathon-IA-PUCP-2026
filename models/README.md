# models/

Pesos del modelo final de Wayra: los mismos que generaron la submission de Kaggle (score público 0.50355) y que carga
el producto. Pesan unos 89 MB en total y **están todos en esta carpeta**, así que no hace falta bajarlos de otro lado.

| Archivo | Qué es |
|---|---|
| `config.json` | Ensamble elegido (`SELECTED`), peso del ridge (`WR` = 0.3), semillas, horas del GFS que usa y score de validación |
| `cnn_unet96_s0.pt`, `_s1`, `_s2` | U-Net de ancho 96, semillas 0, 1 y 2 (solo `state_dict`, sin optimizador) |
| `cnn_res96_e40_s0.pt`, `_s1`, `_s2` | ResNet dilatada de ancho 96, semillas 0, 1 y 2 |
| `ridge.npz` | Ridge por píxel |
| `stats.npz` | Climatologías y normalización calculadas con la data de entrenamiento |
| `predict.py` | `predict(X, times)`: corre el ensamble en CPU. Necesita además `data/static.npz` (incluido en el repo) |

Se generan con [train/submission_notebook.ipynb](../train/submission_notebook.ipynb) (carpeta `wayra_model/` de su salida).
