"""Fechas, horas y frases que ve el agricultor."""
from __future__ import annotations

from datetime import date

import pandas as pd

import reglas

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"]


def hora_12(h: int) -> tuple[int, str]:
    h = h % 24
    if h == 12:
        return 12, "m."                     # mediodía, como se escribe en Perú
    return (12 if h % 12 == 0 else h % 12), ("a. m." if h < 12 else "p. m.")


def texto_hora(h: int) -> str:
    n, s = hora_12(h)
    return f"{n} {s}"


def texto_rango(h_ini: int, h_fin: int) -> str:
    """6, 9 -> '6–9 a. m.'; 11, 14 -> '11 a. m.–2 p. m.' (h_fin = hora en que termina)."""
    a, sa = hora_12(h_ini)
    b, sb = hora_12(h_fin)
    return f"{a}–{b} {sb}" if sa == sb else f"{a} {sa}–{b} {sb}"


def texto_dia(d: date, hoy: date) -> str:
    delta = (d - hoy).days
    if delta == 0:
        return "Hoy"
    if delta == 1:
        return "Mañana"
    if delta == 2:
        return "Pasado mañana"
    return f"{DIAS[d.weekday()].capitalize()} {d.day}"


def texto_fecha(ts: pd.Timestamp) -> str:
    return f"{DIAS[ts.weekday()].capitalize()} {ts.day} {MESES[ts.month - 1]}, {texto_hora(ts.hour)}"


def ventanas(serie: pd.DataFrame, estado: str = reglas.VERDE) -> list[dict]:
    """Tramos de horas seguidas con el mismo estado, sin pasar de un día a otro."""
    out, actual = [], None
    for i, fila in serie.reset_index(drop=True).iterrows():
        t = fila.hora_local
        ok = fila.semaforo == estado
        if ok and actual and actual["fin"] == t and t.date() == actual["inicio"].date():
            actual["fin"] = t + pd.Timedelta(hours=1)
            actual["idx"].append(i)
        elif ok:
            actual = {"estado": estado, "inicio": t, "fin": t + pd.Timedelta(hours=1), "idx": [i]}
            out.append(actual)
        else:
            actual = None
    for v in out:
        v["horas"] = len(v["idx"])
        dt = serie.iloc[v["idx"]].delta_t
        v["delta_t"] = float(dt.mean())
        v["delta_t_min"], v["delta_t_max"] = float(dt.min()), float(dt.max())
    return out


def mejores_ventanas(serie: pd.DataFrame, n: int = 3) -> list[dict]:
    """Las n mejores: los tramos verdes más largos; si no hay verdes, los amarillos."""
    v = ventanas(serie, reglas.VERDE)
    if not v:
        v = ventanas(serie, reglas.AMARILLO)
    v = sorted(v, key=lambda w: (-w["horas"], abs(w["delta_t"] - 5), w["inicio"]))[:n]
    return sorted(v, key=lambda w: w["inicio"])


def frase_ventana(v: dict, hoy: date) -> str:
    """'Hoy, 6–9 a. m.' / 'Viernes 11, 7 a. m.–12 p. m.'"""
    return f"{texto_dia(v['inicio'].date(), hoy)}, {texto_rango(v['inicio'].hour, v['fin'].hour)}"


def detalle_ventana(v: dict) -> str:
    accion = "Buena hora" if v["estado"] == reglas.VERDE else "Se puede, con cuidado"
    return f"{accion} · {v['horas']} {'hora' if v['horas'] == 1 else 'horas seguidas'}"


def texto_delta_t(v: dict) -> str:
    """'Delta T de 2.2 a 5.0 °C' (o 'Delta T 3.6 °C' si el tramo es de una hora)."""
    a, b = v["delta_t_min"], v["delta_t_max"]
    return f"Delta T {a:.1f} °C" if round(a, 1) == round(b, 1) else f"Delta T de {a:.1f} a {b:.1f} °C"


def porcentajes_100(valores: list[float]) -> list[int]:
    """Redondea porcentajes para que sumen 100 (método del mayor resto)."""
    base = [int(v // 1) for v in valores]
    falta = round(sum(valores)) - sum(base)
    orden = sorted(range(len(valores)), key=lambda i: valores[i] - base[i], reverse=True)
    for i in orden[:max(falta, 0)]:
        base[i] += 1
    return base


def texto_porcentaje(real: float, redondeado: int) -> str:
    """'<1 %' cuando hay algo pero el redondeo da 0, para que no diga 0 % con cuadros en el mapa."""
    return "<1 %" if real > 0 and redondeado == 0 else f"{redondeado} %"


def texto_generado(generado_utc: str) -> str:
    """'2026-12-08 19:33 UTC' -> 'Martes 8 dic, 2 p. m.' en hora de Perú; si no se entiende, lo deja igual."""
    try:
        t = pd.Timestamp(str(generado_utc).replace("UTC", "").strip()) - pd.Timedelta(hours=5)
    except (ValueError, TypeError):
        return str(generado_utc)
    return texto_fecha(t)
