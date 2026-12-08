"""
Wayra · Web de demostración (Streamlit).

    streamlit run app/web/streamlit_app.py

Semáforo hora por hora (72 h) para saber cuándo fumigar en el Callejón de Huaylas,
a partir del pronóstico bajado de escala a 3 km. Lee el pronóstico ya calculado
(forecast.npz del backend); si no existe, muestra datos sintéticos de ejemplo.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import datos
import reglas
import textos
from ubicaciones import UBICACIONES

st.set_page_config(page_title="Wayra · ¿Cuándo fumigar?", page_icon="🌬️", layout="wide")

CODIGO = {reglas.VERDE: 0, reglas.AMARILLO: 1, reglas.ROJO: 2, reglas.NOCHE: 3}
ORDEN = [reglas.VERDE, reglas.AMARILLO, reglas.ROJO, reglas.NOCHE]
ESCALA = []
for k, e in enumerate(ORDEN):
    ESCALA += [[k / 4, reglas.COLORES[e]], [(k + 1) / 4, reglas.COLORES[e]]]
NOMBRE_ESTADO = {reglas.VERDE: "Verde", reglas.AMARILLO: "Amarillo", reglas.ROJO: "Rojo", reglas.NOCHE: "Noche"}


# ---------------------------------------------------------------------------
# Datos (en caché: la web no recalcula en cada clic)
# ---------------------------------------------------------------------------
@st.cache_resource(ttl=600, show_spinner="Cargando el pronóstico…")
def cargar(forzar_ejemplo: bool, _hora_clave: str) -> datos.Pronostico:
    return datos.cargar_auto(forzar_ejemplo=forzar_ejemplo)


def codigos(estados) -> np.ndarray:
    return np.vectorize(CODIGO.get)(estados)


# ---------------------------------------------------------------------------
# Barra lateral
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🌬️ Wayra")
    st.caption("«Viento» en quechua. El momento justo para fumigar tu chacra.")
    nombre = st.selectbox("📍 ¿Dónde está tu chacra?", list(UBICACIONES) + ["Otra ubicación…"])
    if nombre == "Otra ubicación…":
        lat = st.number_input("Latitud", -10.26, -8.41, -9.30, step=0.01, format="%.3f")
        lon = st.number_input("Longitud", -78.03, -77.11, -77.60, step=0.01, format="%.3f")
        nombre = f"({lat:.3f}, {lon:.3f})"
    else:
        lat, lon = UBICACIONES[nombre]

    hay_real = datos.ruta_forecast() is not None
    forzar = st.toggle("Usar datos de ejemplo", value=not hay_real, disabled=not hay_real,
                       help="Sin forecast.npz del backend, la web usa datos sintéticos.")
    st.divider()
    st.markdown(
        "**Cómo decide Wayra**\n\n"
        "1. **Delta T** (criterio principal): sale de la temperatura y la humedad, "
        "las variables que el modelo predice mejor.\n"
        "   - 🟢 2 a 8 °C · 🟡 menos de 2 o de 8 a 10 °C · 🔴 más de 10 °C\n"
        "2. **Viento** (criterio secundario): solo si pasa de "
        f"{reglas.UMBRALES['viento_fuerte_kmh']:.0f} km/h a la altura de la boquilla, "
        "la hora baja un nivel.\n"
        "3. Solo se recomiendan horas de luz (6 a. m. a 6 p. m.)."
    )

hora_clave = datetime.now(timezone.utc).strftime("%Y%m%d%H")
p = cargar(forzar, hora_clave)
fila, col = p.celda(lat, lon)
serie = p.serie(fila, col, "wayra")
serie_gfs = p.serie(fila, col, "gfs")
loc = p.horas_locales()
hoy_peru = (datetime.now(timezone.utc) - timedelta(hours=5)).date()

with st.sidebar:
    st.divider()
    st.caption(f"Fuente: {p.fuente}\n\nGenerado: {p.generated_at}\n\n"
               f"Relieve: {'static.npz oficial' if p.dem_es_real else 'aproximado (falta data/static.npz)'}")

# ---------------------------------------------------------------------------
# Encabezado
# ---------------------------------------------------------------------------
st.markdown("# ¿Cuándo fumigar mi chacra? 🌬️")
st.markdown(f"Semáforo hora por hora para las próximas **{p.H} horas** en **{nombre}** "
            f"· celda de 3 km a **{p.dem[fila, col]:,.0f} m** de altitud.".replace(",", " "))
if p.es_ejemplo:
    st.warning("**Datos de ejemplo.** Esta vista usa un pronóstico sintético para mostrar la "
               "interfaz. Cuando el backend genere `forecast.npz` con el modelo Wayra, la web lo "
               "usará solo.", icon="🧪")

# ---------------------------------------------------------------------------
# Deslizador de horas
# ---------------------------------------------------------------------------
dia_mask = serie.semaforo != reglas.NOCHE
inicio = int(np.argmax(dia_mask.values)) if dia_mask.any() else 0
h = st.slider("⏱️ Mueve la hora (0 = ahora)", 0, p.H - 1, inicio, format="+%d h")
t_sel = loc[h]
fila_sel = serie.iloc[h]
st.caption(f"Hora elegida: **{textos.texto_fecha(t_sel)}** (hora de Perú)")

# ---------------------------------------------------------------------------
# Tarjeta grande + mejores ventanas
# ---------------------------------------------------------------------------
c1, c2 = st.columns([3, 2], gap="large")
with c1:
    e = fila_sel.semaforo
    color = reglas.COLORES[e]
    texto_color = "#1d1d1d" if e == reglas.AMARILLO else "#ffffff"
    st.markdown(
        f"""
<div style="background:{color};color:{texto_color};border-radius:18px;padding:26px 30px;">
  <div style="font-size:1.05rem;opacity:.9">{textos.texto_dia(t_sel.date(), hoy_peru)} · {textos.texto_fecha(t_sel)} · {nombre}</div>
  <div style="font-size:2.4rem;font-weight:800;line-height:1.15;margin:6px 0 10px">{reglas.ETIQUETAS[e]}</div>
  <div style="font-size:1.1rem">{fila_sel.motivo}</div>
</div>""", unsafe_allow_html=True)
    m1, m2 = st.columns(2)
    m3, m4 = st.columns(2)
    m1.metric("Delta T", f"{fila_sel.delta_t:.1f} °C", help="Criterio principal. Ideal entre 2 y 8 °C.")
    m2.metric("Temperatura", f"{fila_sel.temperatura_c:.0f} °C")
    m3.metric("Humedad", f"{fila_sel.humedad_pct:.0f} %")
    m4.metric("Viento (boquilla)", f"{fila_sel.viento_boquilla_kmh:.0f} km/h",
              help="Criterio secundario: el viento es la variable menos precisa del modelo "
                   "(error ~6 km/h). Solo baja la hora un nivel si es fuerte.")

with c2:
    st.markdown("### ✅ Tus mejores horas")
    mejores = textos.mejores_ventanas(serie, 3)
    if not mejores:
        st.error("En las próximas 72 h no hay horas buenas para fumigar en tu zona.")
    for v in mejores:
        ic = "🟢" if v["estado"] == reglas.VERDE else "🟡"
        st.markdown(f"#### {ic} {textos.frase_ventana(v, hoy_peru)}")
        st.caption(f"{v['horas']} h seguidas · Delta T medio {v['delta_t']:.1f} °C")
    gfs_e, way_e = serie_gfs.semaforo.iloc[h], fila_sel.semaforo
    st.info(f"**Pronóstico global (GFS):** {NOMBRE_ESTADO[gfs_e]} · "
            f"**Wayra para tu chacra:** {NOMBRE_ESTADO[way_e]}", icon="🔎")

# ---------------------------------------------------------------------------
# Franja de 72 h (Wayra arriba, GFS abajo)
# ---------------------------------------------------------------------------
st.markdown("### 🗓️ Las próximas 72 horas")
z = np.vstack([codigos(serie_gfs.semaforo), codigos(serie.semaforo)])
hover = np.vstack([serie_gfs.motivo, serie.motivo])
fig = go.Figure(go.Heatmap(
    z=z, x=loc, y=["GFS (27 km)", "Wayra (3 km)"], colorscale=ESCALA, zmin=-0.5, zmax=3.5,
    showscale=False, xgap=1, ygap=6, text=hover,
    hovertemplate="%{x|%a %d, %H:00}<br>%{y}<br>%{text}<extra></extra>"))
for t in loc[loc.hour == 0]:
    fig.add_vline(x=t - pd.Timedelta(minutes=30), line_color="#333", line_width=1)
fig.add_vline(x=t_sel, line_color="#111", line_width=3)
marcas = loc[(loc.hour == 0) | (loc.hour == 12)]
fig.update_layout(height=170, margin=dict(l=0, r=0, t=10, b=0), xaxis=dict(
    tickvals=marcas, ticktext=[f"{textos.DIAS[t.weekday()][:3]} {t.day}<br>{textos.texto_hora(t.hour)}" for t in marcas]))
st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
st.caption("🟢 buena · 🟡 con precaución · 🔴 no fumigar · ⚪ noche. La línea negra es la hora elegida.")


# ---------------------------------------------------------------------------
# Mapas
# ---------------------------------------------------------------------------
def sombreado(dem):
    gy, gx = np.gradient(dem)
    return -(gx + gy)


def mapa(modelo: str, titulo: str) -> go.Figure:
    est = p.estado[modelo][h]
    c = p.wayra if modelo == "wayra" else p.gfs
    custom = np.stack([p.dt[modelo][h], c.T_C[h], c.RH[h], p.vb[modelo][h], p.dem], -1)
    f = go.Figure()
    f.add_trace(go.Heatmap(z=sombreado(p.dem), x=p.lons, y=p.lats, colorscale="Greys",
                           showscale=False, hoverinfo="skip"))
    f.add_trace(go.Heatmap(
        z=codigos(est), x=p.lons, y=p.lats, colorscale=ESCALA, zmin=-0.5, zmax=3.5,
        opacity=0.62, showscale=False, customdata=custom,
        hovertemplate=("lat %{y:.2f}, lon %{x:.2f} · %{customdata[4]:.0f} m<br>"
                       "Delta T %{customdata[0]:.1f} °C · T %{customdata[1]:.0f} °C · "
                       "HR %{customdata[2]:.0f} %<br>viento %{customdata[3]:.0f} km/h<extra></extra>")))
    f.add_trace(go.Scatter(
        x=[v[1] for v in UBICACIONES.values()], y=[v[0] for v in UBICACIONES.values()],
        mode="markers+text", text=list(UBICACIONES), textposition="middle right",
        marker=dict(size=7, color="#111"), textfont=dict(size=11, color="#111"), hoverinfo="skip"))
    f.add_trace(go.Scatter(x=[p.lons[col]], y=[p.lats[fila]], mode="markers",
                           marker=dict(size=18, symbol="star", color="white", line=dict(color="#111", width=2)),
                           hoverinfo="skip"))
    f.update_layout(title=titulo, height=620, margin=dict(l=0, r=0, t=40, b=0), showlegend=False,
                    xaxis=dict(title="Longitud", constrain="domain"),
                    yaxis=dict(title="Latitud", scaleanchor="x", scaleratio=1))
    return f


st.markdown(f"### 🗺️ Mapa del valle · {textos.texto_fecha(t_sel)}")
tab_mapa, tab_cmp = st.tabs(["Mapa Wayra (3 km)", "GFS vs. Wayra"])
with tab_mapa:
    a, b = st.columns([3, 2])
    with a:
        st.plotly_chart(mapa("wayra", "Semáforo para fumigar, celdas de 3 km"),
                        width="stretch", config={"displayModeBar": False})
    with b:
        est = p.estado["wayra"][h]
        if (est == reglas.NOCHE).all():
            st.info("Es de noche: Wayra no recomienda fumigar a esta hora. Mueve el deslizador a "
                    "una hora entre 6 a. m. y 6 p. m.")
        else:
            n = est.size
            for e in (reglas.VERDE, reglas.AMARILLO, reglas.ROJO):
                st.metric(f"Zonas en {NOMBRE_ESTADO[e].lower()}", f"{100 * (est == e).sum() / n:.0f} %")
        st.caption("Pasa el cursor por el mapa para ver Delta T, temperatura, humedad y viento de "
                   "cada celda. La estrella es tu chacra.")

with tab_cmp:
    st.markdown("El GFS ve el valle en celdas de **27 km**: un solo número para el fondo del valle y la "
                "ladera. Wayra baja ese pronóstico a **3 km** usando el relieve.")
    a, b = st.columns(2)
    a.plotly_chart(mapa("gfs", "Pronóstico global GFS (27 km)"), width="stretch",
                   config={"displayModeBar": False})
    b.plotly_chart(mapa("wayra", "Wayra (3 km)"), width="stretch",
                   config={"displayModeBar": False})

    dia = serie.semaforo != reglas.NOCHE
    k1, k2, k3 = st.columns(3)
    k1.metric("Horas verdes en 72 h · GFS", int((serie_gfs.semaforo == reglas.VERDE).sum()))
    k2.metric("Horas verdes en 72 h · Wayra", int((serie.semaforo == reglas.VERDE).sum()))
    k3.metric("Horas de luz en que no coinciden", int((serie.semaforo != serie_gfs.semaforo)[dia].sum()))

    var = st.radio("Variable en tu chacra", ["Delta T", "Temperatura", "Humedad", "Viento"], horizontal=True)
    col_var = {"Delta T": "delta_t", "Temperatura": "temperatura_c", "Humedad": "humedad_pct",
               "Viento": "viento_boquilla_kmh"}[var]
    fl = go.Figure()
    fl.add_trace(go.Scatter(x=loc, y=serie_gfs[col_var], name="GFS (27 km)", line=dict(color="#7a8793", dash="dash")))
    fl.add_trace(go.Scatter(x=loc, y=serie[col_var], name="Wayra (3 km)", line=dict(color="#1f6feb", width=3)))
    if col_var == "delta_t":
        fl.add_hrect(y0=2, y1=8, fillcolor=reglas.COLORES[reglas.VERDE], opacity=0.12, line_width=0,
                     annotation_text="rango ideal 2–8 °C", annotation_position="top left")
    fl.add_vline(x=t_sel, line_color="#111", line_width=2)
    fl.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fl, width="stretch", config={"displayModeBar": False})

# ---------------------------------------------------------------------------
# Pie
# ---------------------------------------------------------------------------
with st.expander("ℹ️ Cómo funciona y qué tan confiable es"):
    st.markdown(
        "- **Flujo:** pronóstico GFS de Open-Meteo → modelo de downscaling Wayra (el mismo de Kaggle) "
        "→ mapas de 3 km de humedad, temperatura y viento → reglas del semáforo.\n"
        "- **Delta T** = temperatura del aire − temperatura de bulbo húmedo (fórmula de Stull, 2011). "
        "Con Delta T bajo la gota no se seca y escurre; con Delta T alto se evapora antes de llegar a la hoja. "
        "Rangos de la guía de aplicación de GRDC (Spray Application Manual, módulo 10.3).\n"
        "- **Viento:** es la variable menos precisa del modelo (error ~6 km/h), por eso solo funciona "
        "como filtro: si pasa de 15 km/h a la altura de la boquilla, la hora baja un nivel.\n"
        "- Los valores son el promedio de una celda de 3 km, no de un punto exacto de la chacra. "
        "Revisa también si va a llover: la lluvia lava el producto.")
