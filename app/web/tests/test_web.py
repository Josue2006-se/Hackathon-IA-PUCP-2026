"""Pruebas de la web. Se corren con: python -m pytest app/web/tests -q"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB))

import datos  # noqa: E402
import reglas  # noqa: E402
import textos  # noqa: E402


def test_stull_valor_de_referencia():
    # Stull (2011): T = 20 °C, RH = 50 % -> Tw ≈ 13.7 °C
    assert reglas.bulbo_humedo_stull(20, 50) == pytest.approx(13.7, abs=0.1)


def test_semaforo_delta_t_y_viento():
    T = np.array([15, 15, 30, 15, 15])
    RH = np.array([60, 98, 20, 60, 98])
    v10 = np.array([5, 5, 5, 40, 40])           # 40 km/h a 10 m -> 28 km/h en la boquilla
    est, dt, vb = reglas.clasificar(T, RH, v10, hora_local=np.full(5, 9))
    assert list(est) == ["verde", "amarillo", "rojo", "amarillo", "rojo"]
    est, *_ = reglas.clasificar(T, RH, v10, hora_local=np.full(5, 22))
    assert set(est) == {"noche"}


def test_textos():
    assert textos.texto_rango(6, 9) == "6–9 a. m."
    assert textos.texto_rango(11, 14) == "11 a. m.–2 p. m."
    serie = pd.DataFrame({
        "hora_local": pd.date_range("2026-12-09 05:00", periods=6, freq="h"),
        "semaforo": ["noche", "verde", "verde", "verde", "amarillo", "verde"],
        "delta_t": [1, 4, 4, 4, 9, 5],
    })
    v = textos.mejores_ventanas(serie)
    assert textos.frase_ventana(v[0], pd.Timestamp("2026-12-09").date()) == "Hoy, 6–9 a. m."
    assert textos.detalle_ventana(v[0]) == "Buena hora · 3 horas seguidas"


def test_sintetico_y_npz_coinciden(tmp_path):
    p = datos.sintetico(horas=24)
    assert p.wayra.T_C.shape == (24, 70, 35) and p.es_ejemplo
    ruta = tmp_path / "forecast.npz"
    datos.guardar_forecast_npz(p, ruta)
    q = datos.desde_forecast_npz(ruta)
    assert not q.es_ejemplo
    np.testing.assert_allclose(q.wayra.T_C, p.wayra.T_C, atol=1e-3)
    np.testing.assert_allclose(q.wayra.viento_kmh, p.wayra.viento_kmh, atol=1e-3)
    assert (q.estado["wayra"] == p.estado["wayra"]).mean() > 0.999


def test_tabla_ida_y_vuelta():
    p = datos.sintetico(horas=6)
    tabla = pd.concat([p.tabla("wayra"), p.tabla("gfs")])
    assert len(tabla) == 2 * 6 * 70 * 35
    assert set(datos.COLUMNAS_CONTRATO) <= set(tabla.columns)
    q = datos.desde_tabla(tabla)
    np.testing.assert_allclose(q.gfs.RH, p.gfs.RH)


def test_app_arranca():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(WEB / "streamlit_app.py"), default_timeout=60).run()
    assert not at.exception, at.exception
    at.selectbox[0].select("Caraz").run()
    at.segmented_control[0].set_value(at.segmented_control[0].options[1]).run()
    assert not at.exception, at.exception
    at.pills[0].set_value(at.pills[0].options[-1]).run()
    assert not at.exception, at.exception
    assert at.pills[0].options[-1] == "5 p. m."   # las horas van de 6 a. m. a 5 p. m.
