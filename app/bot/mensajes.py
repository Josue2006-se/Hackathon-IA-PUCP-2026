"""
Textos que manda el bot. No dependen de Telegram, así se pueden probar solos.

La lógica del semáforo y las frases son las mismas de la web: se importan de
app/web (reglas.py, datos.py y textos.py), no se copian.
"""
from __future__ import annotations

import html
import math
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

WEB = Path(__file__).resolve().parents[1] / "web"
if str(WEB) not in sys.path:
    sys.path.insert(0, str(WEB))

import datos  # noqa: E402
import reglas  # noqa: E402
import textos  # noqa: E402
from ubicaciones import UBICACIONES  # noqa: E402

EMOJI = {reglas.VERDE: "🟢", reglas.AMARILLO: "🟡", reglas.ROJO: "🔴", reglas.NOCHE: "🌙"}

BIENVENIDA = (
    "Hola, soy Wayra. Te digo a qué hora conviene fumigar tu chacra en los próximos 3 días, "
    "según la humedad, la temperatura y el viento de tu zona.\n"
    "Elige tu pueblo en los botones o mándame tu ubicación."
)

AVISO_EJEMPLO = (
    "⚠️ <b>Datos de ejemplo.</b> Todavía no hay un pronóstico del modelo cargado, así que esto "
    "es una simulación para probar el bot. No lo uses para decidir."
)

FUERA_DEL_VALLE = (
    "Esa ubicación está fuera del Callejón de Huaylas. Por ahora Wayra solo cubre el valle, "
    "de Recuay a Caraz. Elige un pueblo en los botones."
)


def _simple(s: str) -> str:
    s = unicodedata.normalize("NFD", s.strip().lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def buscar_pueblo(texto: str) -> str | None:
    """'carhuaz', 'MARCARA', 'Marcará' o 'Estoy en Mancos' -> nombre del pueblo; None si no hay ninguno."""
    t = _simple(texto)
    for nombre in UBICACIONES:
        if _simple(nombre) == t:
            return nombre
    # 'Estoy en Mancos', 'hola, soy de marcara!': el nombre como palabra dentro de la frase
    palabras = set(re.findall(r"\w+", t))
    for nombre in UBICACIONES:
        if _simple(nombre) in palabras:
            return nombre
    return None


def distancia_km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371 * math.asin(math.sqrt(a))


def pueblo_cercano(lat: float, lon: float) -> tuple[str, float]:
    return min(((n, distancia_km(lat, lon, *ll)) for n, ll in UBICACIONES.items()), key=lambda x: x[1])


def dentro_del_valle(lat: float, lon: float) -> bool:
    return datos.LAT_MIN <= lat <= datos.LAT_MAX and datos.LON_MIN <= lon <= datos.LON_MAX


def nombre_ubicacion(lat: float, lon: float) -> str:
    """Nombre para una ubicación mandada desde Telegram."""
    pueblo, km = pueblo_cercano(lat, lon)
    if km < 1.5:
        return pueblo
    return f"Tu chacra (a {km:.0f} km de {pueblo})"


def hora_peru(ahora_utc: datetime | None = None) -> datetime:
    ahora_utc = ahora_utc or datetime.now(timezone.utc)
    return (ahora_utc + datos.UTC_A_PERU).replace(tzinfo=None)


def respuesta(p: datos.Pronostico, lugar: str, lat: float, lon: float,
              ahora_utc: datetime | None = None, titulo: str | None = None) -> str:
    """El mensaje completo para un lugar: la hora actual y las mejores horas que quedan."""
    ahora_utc = ahora_utc or datetime.now(timezone.utc)
    fila, col = p.celda(lat, lon)
    serie = p.serie(fila, col, "wayra")

    # Solo cuenta desde la hora en curso: un forecast.npz puede haber empezado antes
    desde = pd.Timestamp(ahora_utc).tz_convert("UTC").floor("h")
    serie = serie[serie.hora_utc >= desde].reset_index(drop=True)
    hoy = hora_peru(ahora_utc).date()

    partes = []
    if titulo:
        partes.append(f"<b>{html.escape(titulo)}</b>")
    cabecera = f"📍 <b>{html.escape(lugar)}</b>"
    if p.dem_es_real:   # sin data/static.npz el relieve es aproximado y la altitud no sirve
        cabecera += f" · {p.dem[fila, col]:,.0f} m".replace(",", " ")
    partes.append(cabecera)

    if serie.empty:
        partes.append("El pronóstico cargado ya pasó. Vuelve a consultar cuando se actualice.")
    else:
        h = serie.iloc[0]
        cuando = f"{textos.texto_dia(h.hora_local.date(), hoy)}, {textos.texto_hora(h.hora_local.hour)}"
        partes.append(
            f"<b>Ahora ({cuando.lower()}):</b> {EMOJI[h.semaforo]} {reglas.ETIQUETAS[h.semaforo]}\n"
            f"{html.escape(h.motivo)}"
        )

        mejores = textos.mejores_ventanas(serie, 3)
        if not mejores:
            partes.append("🔴 En estos 3 días no hay una buena hora en tu zona.\n"
                          "Vuelve a mirar mañana: el pronóstico se actualiza cada 6 horas.")
        else:
            lineas = ["<b>Tus mejores horas:</b>"]
            for v in mejores:
                lineas.append(f"{EMOJI[v['estado']]} {textos.frase_ventana(v, hoy)}\n"
                              f"      {v['horas']} {'hora' if v['horas'] == 1 else 'horas seguidas'}"
                              f" · {textos.texto_delta_t(v)}")
            partes.append("\n".join(lineas))

    if p.es_ejemplo:
        partes.append(AVISO_EJEMPLO)
    return "\n\n".join(partes)
