# Modelo final de Wayra

Estos son los pesos del modelo con el que hicimos el envío que obtuvo **0.50355** en Kaggle.

## Qué es

- Mezcla de dos partes: **30 % ridge** y **70 % redes neuronales**.
- Las redes son dos arquitecturas, cada una con 3 semillas (0, 1 y 2):
  - `unet96` (U-Net, ancho 96): `cnn_unet96_s0.pt`, `cnn_unet96_s1.pt`, `cnn_unet96_s2.pt`
  - `res96_e40` (red residual, ancho 96, 40 épocas): `cnn_res96_e40_s0.pt`, `cnn_res96_e40_s1.pt`, `cnn_res96_e40_s2.pt`
- Entrenado con todos los datos oficiales de la competencia.
- Usa una ventana del GFS de t-4 a t+2 (7 horas).
- Score de validación en junio: **0.4749**.

## Archivos

| Archivo | Contenido |
|---|---|
| `cnn_*.pt` | Pesos de las redes |
| `ridge.npz` | Parte ridge del modelo |
| `stats.npz` | Estadísticas de normalización |
| `config.json` | Configuración usada (ventana, mezcla, semillas, hiperparámetros y score de validación) |
