"""
Escribe un forecast.npz de EJEMPLO con el formato del contrato B -> C.

Sirve para probar la web leyendo un archivo, igual que cuando el backend
(rol B) genere el real. No usa el modelo: son datos sintéticos.

    python app/web/generar_forecast_ejemplo.py --salida app/forecast.npz
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import datos  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default=str(datos.RAIZ / "app" / "forecast_ejemplo.npz"))
    ap.add_argument("--horas", type=int, default=72)
    a = ap.parse_args()
    datos.guardar_forecast_npz(datos.sintetico(horas=a.horas), a.salida)
    print("Guardado", a.salida)
