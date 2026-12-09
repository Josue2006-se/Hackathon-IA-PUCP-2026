"""Pruebas del bot. No usan red ni token: Telegram se reemplaza por objetos falsos.
Se corren con: python -m pytest app/bot/tests -q"""
import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

BOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BOT))

import bot  # noqa: E402
import mensajes  # noqa: E402
from mensajes import datos, reglas  # noqa: E402

INICIO = datetime(2026, 12, 8, 11, tzinfo=timezone.utc)      # 6 a. m. en Perú
AHORA = datetime(2026, 12, 8, 14, 30, tzinfo=timezone.utc)   # 9:30 a. m. en Perú


@pytest.fixture(scope="module")
def p():
    return datos.sintetico(inicio_utc=INICIO)


@pytest.fixture
def entorno(p, tmp_path, monkeypatch):
    monkeypatch.setattr(bot, "pronostico", lambda: p)
    monkeypatch.setattr(bot, "ARCHIVO_SUSCRIPTORES", tmp_path / "subs.json")


def falso_update(texto=None, lat=None, lon=None, chat_id=42):
    loc = SimpleNamespace(latitude=lat, longitude=lon) if lat is not None else None
    msg = SimpleNamespace(text=texto, location=loc, reply_text=AsyncMock())
    return SimpleNamespace(effective_message=msg, effective_chat=SimpleNamespace(id=chat_id))


def falso_context():
    return SimpleNamespace(chat_data={}, bot=SimpleNamespace(send_message=AsyncMock()))


def correr(coro):
    return asyncio.run(coro)


def enviado(update):
    return update.effective_message.reply_text.call_args.args[0]


# --- Textos ---------------------------------------------------------------------
def test_buscar_pueblo_sin_tildes_ni_mayusculas():
    assert mensajes.buscar_pueblo("  MARCARA ") == "Marcará"
    assert mensajes.buscar_pueblo("caraz") == "Caraz"
    assert mensajes.buscar_pueblo("Lima") is None


def test_buscar_pueblo_dentro_de_una_frase():
    assert mensajes.buscar_pueblo("Estoy en Mancos") == "Mancos"
    assert mensajes.buscar_pueblo("hola, soy de marcara!") == "Marcará"
    assert mensajes.buscar_pueblo("Vivo en Lima") is None


def test_ubicacion_cercana_y_fuera_del_valle():
    assert mensajes.pueblo_cercano(-9.28, -77.64)[0] == "Carhuaz"
    assert mensajes.nombre_ubicacion(*mensajes.UBICACIONES["Yungay"]) == "Yungay"
    assert mensajes.nombre_ubicacion(-9.25, -77.66).startswith("Tu chacra (a ")
    assert mensajes.dentro_del_valle(-9.53, -77.53)
    assert not mensajes.dentro_del_valle(-12.05, -77.04)   # Lima


def test_respuesta_usa_la_misma_logica_que_la_web(p):
    lat, lon = mensajes.UBICACIONES["Huaraz"]
    txt = mensajes.respuesta(p, "Huaraz", lat, lon, ahora_utc=AHORA)
    serie = p.serie(*p.celda(lat, lon))
    actual = serie[serie.hora_utc == "2026-12-08 14:00Z"].iloc[0]
    assert "Huaraz" in txt
    assert "Ahora (hoy, 9 a. m.)" in txt
    assert f"{mensajes.EMOJI[actual.semaforo]} {reglas.ETIQUETAS[actual.semaforo]}" in txt
    for v in mensajes.textos.mejores_ventanas(serie[serie.hora_utc >= "2026-12-08 14:00Z"], 3):
        assert mensajes.textos.frase_ventana(v, AHORA.date()) in txt
    assert "Datos de ejemplo" in txt


def test_respuesta_no_mira_horas_pasadas(p):
    lat, lon = mensajes.UBICACIONES["Caraz"]
    tarde = datetime(2026, 12, 9, 0, tzinfo=timezone.utc)    # 7 p. m. del 8 en Perú
    txt = mensajes.respuesta(p, "Caraz", lat, lon, ahora_utc=tarde)
    assert "Ahora (hoy, 7 p. m.):</b> 🌙" in txt
    assert "Hoy " not in txt.split("mejores horas")[1]


def test_sin_aviso_de_ejemplo_con_pronostico_real(p, tmp_path):
    ruta = tmp_path / "forecast.npz"
    datos.guardar_forecast_npz(p, ruta)
    real = datos.desde_forecast_npz(ruta)
    txt = mensajes.respuesta(real, "Recuay", *mensajes.UBICACIONES["Recuay"], ahora_utc=AHORA)
    assert "Datos de ejemplo" not in txt


# --- Manejadores con Telegram falso ------------------------------------------------
def test_start_explica_y_muestra_botones(entorno):
    u = falso_update("/start")
    correr(bot.start(u, falso_context()))
    assert enviado(u) == mensajes.BIENVENIDA
    teclado = u.effective_message.reply_text.call_args.kwargs["reply_markup"]
    botones = [b.text for fila in teclado.keyboard for b in fila]
    assert "Huaraz" in botones and teclado.keyboard[-1][0].request_location


def test_elegir_pueblo_responde_con_horas(entorno):
    u, c = falso_update("yungay"), falso_context()
    correr(bot.texto_libre(u, c))
    assert "Yungay" in enviado(u) and "/aviso" in enviado(u)
    assert c.chat_data["lugar"]["nombre"] == "Yungay"


def test_lugar_desconocido(entorno):
    u = falso_update("Chimbote")
    correr(bot.texto_libre(u, falso_context()))
    assert enviado(u).startswith("No conozco ese lugar")


def test_ubicacion_de_telegram(entorno):
    u, c = falso_update(lat=-9.25, lon=-77.66), falso_context()
    correr(bot.ubicacion(u, c))
    assert "de Carhuaz" in enviado(u)
    u = falso_update(lat=-12.05, lon=-77.04)
    correr(bot.ubicacion(u, falso_context()))
    assert enviado(u) == mensajes.FUERA_DEL_VALLE


def test_suscribirse_avisar_y_cancelar(entorno):
    c = falso_context()
    u = falso_update("/aviso")
    correr(bot.aviso(u, c))
    assert enviado(u).startswith("Primero dime")

    correr(bot.texto_libre(falso_update("Caraz"), c))
    correr(bot.aviso(u, c))
    assert bot.leer_suscriptores() == {"42": {"nombre": "Caraz", **dict(zip(("lat", "lon"), mensajes.UBICACIONES["Caraz"]))}}

    correr(bot.enviar_avisos(c))
    chat_id, texto = c.bot.send_message.call_args.args
    assert chat_id == 42 and "Aviso de las 6 p. m." in texto and "Caraz" in texto

    correr(bot.cancelar_aviso(u, c))
    assert bot.leer_suscriptores() == {}
    correr(bot.cancelar_aviso(u, c))
    assert enviado(u) == "No tenías el aviso activado."


def test_token_desde_entorno_o_env(monkeypatch, tmp_path):
    monkeypatch.setattr(bot, "CARPETA", tmp_path)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    assert bot.leer_token() == "123:abc"
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN")
    with pytest.raises(SystemExit):
        bot.leer_token()
    (tmp_path / ".env").write_text('TELEGRAM_BOT_TOKEN="456:def"\n', encoding="utf-8")
    assert bot.leer_token() == "456:def"


def test_crear_app_registra_comandos_y_aviso_diario():
    app = bot.crear_app("123456:ABCDEF")   # no se conecta: solo arma la aplicación
    comandos = {c for hs in app.handlers.values() for h in hs for c in getattr(h, "commands", [])}
    assert {"start", "aviso", "cancelar_aviso", "ayuda"} <= comandos
    assert [j.name for j in app.job_queue.jobs()] == ["aviso_6pm"]
