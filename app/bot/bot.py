"""
Bot de Telegram de Wayra.

Se corre desde la raíz del repositorio:  python app/bot/bot.py
El token se lee de la variable de entorno TELEGRAM_BOT_TOKEN o del archivo app/bot/.env
(ver .env.example). Nunca se sube al repositorio.
"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

from telegram import BotCommand, KeyboardButton, ReplyKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (Application, CommandHandler, ContextTypes, MessageHandler,
                          filters)

import mensajes
from mensajes import UBICACIONES, datos

CARPETA = Path(__file__).resolve().parent
ARCHIVO_SUSCRIPTORES = Path(os.environ.get("WAYRA_SUSCRIPTORES", CARPETA / "suscriptores.json"))
HORA_AVISO = time(18, 0, tzinfo=timezone(timedelta(hours=-5)))   # 6 p. m. de Perú, sin horario de verano

log = logging.getLogger("wayra.bot")


# --- Pronóstico ------------------------------------------------------------------
_cache: dict = {"clave": None, "p": None}


def pronostico() -> datos.Pronostico:
    """El mismo que usa la web: forecast.npz si existe, si no datos de ejemplo.
    Se vuelve a leer cada hora o cuando cambia el archivo."""
    ruta = datos.ruta_forecast()
    clave = (datetime.now(timezone.utc).strftime("%Y%m%d%H"), str(ruta),
             ruta.stat().st_mtime if ruta else None)
    if _cache["clave"] != clave:
        _cache["p"], _cache["clave"] = datos.cargar_auto(), clave
    return _cache["p"]


# --- Suscripciones al aviso de las 6 p. m. --------------------------------------
def leer_suscriptores() -> dict:
    if ARCHIVO_SUSCRIPTORES.exists():
        return json.loads(ARCHIVO_SUSCRIPTORES.read_text(encoding="utf-8"))
    return {}


def guardar_suscriptores(subs: dict) -> None:
    ARCHIVO_SUSCRIPTORES.write_text(json.dumps(subs, ensure_ascii=False, indent=1), encoding="utf-8")


# --- Teclado ---------------------------------------------------------------------
def teclado() -> ReplyKeyboardMarkup:
    pueblos = list(UBICACIONES)
    filas = [pueblos[i:i + 3] for i in range(0, len(pueblos), 3)]
    filas.append([KeyboardButton("📍 Mandar mi ubicación", request_location=True)])
    return ReplyKeyboardMarkup(filas, resize_keyboard=True)


async def _responder(update: Update, context: ContextTypes.DEFAULT_TYPE, lugar: str, lat: float, lon: float):
    context.chat_data["lugar"] = {"nombre": lugar, "lat": lat, "lon": lon}
    texto = mensajes.respuesta(pronostico(), lugar, lat, lon)
    texto += "\n\nPara recibir esto todos los días a las 6 p. m., escribe /aviso."
    await update.effective_message.reply_text(texto, parse_mode=ParseMode.HTML, reply_markup=teclado())


# --- Comandos --------------------------------------------------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(mensajes.BIENVENIDA, reply_markup=teclado())


async def ayuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "Elige tu pueblo o manda tu ubicación y te digo las mejores horas para fumigar.\n\n"
        "🟢 buena hora · 🟡 se puede, con cuidado · 🔴 mejor no · 🌙 de noche\n\n"
        "/aviso: te escribo todos los días a las 6 p. m.\n"
        "/cancelar_aviso: dejo de escribirte",
        reply_markup=teclado())


async def texto_libre(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pueblo = mensajes.buscar_pueblo(update.effective_message.text or "")
    if pueblo is None:
        await update.effective_message.reply_text(
            "No conozco ese lugar. Elige tu pueblo en los botones o mándame tu ubicación.",
            reply_markup=teclado())
        return
    await _responder(update, context, pueblo, *UBICACIONES[pueblo])


async def ubicacion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    loc = update.effective_message.location
    if not mensajes.dentro_del_valle(loc.latitude, loc.longitude):
        await update.effective_message.reply_text(mensajes.FUERA_DEL_VALLE, reply_markup=teclado())
        return
    await _responder(update, context, mensajes.nombre_ubicacion(loc.latitude, loc.longitude),
                     loc.latitude, loc.longitude)


async def aviso(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lugar = context.chat_data.get("lugar")
    if not lugar:
        await update.effective_message.reply_text(
            "Primero dime dónde está tu chacra: elige tu pueblo o manda tu ubicación, "
            "y después escribe /aviso.", reply_markup=teclado())
        return
    subs = leer_suscriptores()
    subs[str(update.effective_chat.id)] = lugar
    guardar_suscriptores(subs)
    await update.effective_message.reply_text(
        f"Listo. Todos los días a las 6 p. m. te mando las mejores horas para {lugar['nombre']}.\n"
        "Para dejar de recibirlo escribe /cancelar_aviso.")


async def cancelar_aviso(update: Update, context: ContextTypes.DEFAULT_TYPE):
    subs = leer_suscriptores()
    if subs.pop(str(update.effective_chat.id), None) is None:
        await update.effective_message.reply_text("No tenías el aviso activado.")
        return
    guardar_suscriptores(subs)
    await update.effective_message.reply_text("Listo, ya no te escribo a las 6 p. m.")


async def enviar_avisos(context: ContextTypes.DEFAULT_TYPE):
    """Se corre todos los días a las 6 p. m."""
    p = pronostico()
    for chat_id, lugar in leer_suscriptores().items():
        texto = mensajes.respuesta(p, lugar["nombre"], lugar["lat"], lugar["lon"],
                                   titulo="Aviso de las 6 p. m.")
        try:
            await context.bot.send_message(int(chat_id), texto, parse_mode=ParseMode.HTML)
        except Exception as e:   # un chat bloqueado no debe frenar a los demás
            log.warning("No se pudo avisar a %s: %s", chat_id, e)


# --- Arranque --------------------------------------------------------------------
def leer_token() -> str:
    """TELEGRAM_BOT_TOKEN del entorno; si no está, de app/bot/.env."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    env = CARPETA / ".env"
    if not token and env.exists():
        for linea in env.read_text(encoding="utf-8").splitlines():
            clave, _, valor = linea.partition("=")
            if clave.strip() == "TELEGRAM_BOT_TOKEN":
                token = valor.strip().strip('"').strip("'")
    if not token:
        raise SystemExit("Falta el token. Copia app/bot/.env.example a app/bot/.env y pon ahí "
                         "el token que te dio @BotFather (ver app/bot/README.md).")
    return token


async def _al_iniciar(app: Application):
    await app.bot.set_my_commands([
        BotCommand("start", "Empezar"),
        BotCommand("aviso", "Recibir el aviso de las 6 p. m."),
        BotCommand("cancelar_aviso", "Dejar de recibir el aviso"),
        BotCommand("ayuda", "Qué significa cada color"),
    ])


def crear_app(token: str) -> Application:
    app = Application.builder().token(token).post_init(_al_iniciar).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ayuda", ayuda))
    app.add_handler(CommandHandler("aviso", aviso))
    app.add_handler(CommandHandler("cancelar_aviso", cancelar_aviso))
    app.add_handler(MessageHandler(filters.LOCATION, ubicacion))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, texto_libre))
    app.job_queue.run_daily(enviar_avisos, HORA_AVISO, name="aviso_6pm")
    return app


def main():
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)   # el token aparece en las URLs
    app = crear_app(leer_token())
    p = pronostico()
    log.info("Wayra listo. Fuente: %s%s", p.fuente, " (EJEMPLO)" if p.es_ejemplo else "")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
