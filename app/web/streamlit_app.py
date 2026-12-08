"""
Wayra: semáforo de 72 horas para saber cuándo fumigar en el Callejón de Huaylas.

    streamlit run app/web/streamlit_app.py

Lee el pronóstico que deja el backend (forecast.npz). Mientras no exista,
muestra datos de ejemplo y lo dice en pantalla.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import plotly.graph_objects as go
import streamlit as st

import datos
import estilo
import reglas
import textos
from ubicaciones import UBICACIONES

st.set_page_config(page_title="Wayra · cuándo fumigar", page_icon=str(Path(__file__).parent / "static" / "icono.png"),
                   layout="wide", initial_sidebar_state="collapsed")
st.markdown(estilo.CSS, unsafe_allow_html=True)

CODIGO = {reglas.VERDE: 0, reglas.AMARILLO: 1, reglas.ROJO: 2, reglas.NOCHE: 3}
ESCALA = []
for k, e in enumerate([reglas.VERDE, reglas.AMARILLO, reglas.ROJO, reglas.NOCHE]):
    ESCALA += [[k / 4, reglas.COLORES[e]], [(k + 1) / 4, reglas.COLORES[e]]]
NOMBRE = {reglas.VERDE: "verde", reglas.AMARILLO: "amarillo", reglas.ROJO: "rojo", reglas.NOCHE: "noche"}
SIN_BARRA = {"displayModeBar": False}
OTRA = "Otro lugar (coordenadas)"


@st.cache_resource(ttl=600, show_spinner="Leyendo el pronóstico...")
def cargar(forzar_ejemplo: bool, _hora: str) -> datos.Pronostico:
    return datos.cargar_auto(forzar_ejemplo=forzar_ejemplo)


def codigos(estados) -> np.ndarray:
    return np.vectorize(CODIGO.get)(estados)


# --- Datos -----------------------------------------------------------------
hay_real = datos.ruta_forecast() is not None
forzar = st.session_state.get("forzar_ejemplo", False) if hay_real else True
p = cargar(forzar, datetime.now(timezone.utc).strftime("%Y%m%d%H"))
loc = p.horas_locales()
hoy = (datetime.now(timezone.utc) - timedelta(hours=5)).date()

# --- Controles -------------------------------------------------------------
cab = st.empty()
c_lugar, c_hora = st.columns([2, 3], gap="large")
with c_lugar:
    lugar = st.selectbox("¿Dónde está tu chacra?", list(UBICACIONES) + [OTRA])
    if lugar == OTRA:
        a, b = st.columns(2)
        lat = a.number_input("Latitud", -10.26, -8.41, -9.30, step=0.01, format="%.3f")
        lon = b.number_input("Longitud", -78.03, -77.11, -77.60, step=0.01, format="%.3f")
        lugar = f"{lat:.3f}, {lon:.3f}"
    else:
        lat, lon = UBICACIONES[lugar]

fila, col = p.celda(lat, lon)
serie = p.serie(fila, col, "wayra")
serie_gfs = p.serie(fila, col, "gfs")

with c_hora:
    de_dia = np.flatnonzero((serie.semaforo != reglas.NOCHE).values)
    h = st.select_slider(
        "¿A qué hora piensas fumigar?", options=list(range(p.H)),
        value=int(de_dia[0]) if len(de_dia) else 0,
        format_func=lambda i: f"{textos.texto_dia(loc[i].date(), hoy)}, {textos.texto_hora(loc[i].hour)}")

cab.markdown(estilo.cabecera(lugar, p.dem[fila, col]), unsafe_allow_html=True)
if p.es_ejemplo:
    st.markdown(estilo.aviso(
        "<b>Datos de ejemplo.</b> Todavía no hay un pronóstico del modelo cargado, así que lo que ves "
        "es una simulación para probar la página. Cuando el backend deje <code>forecast.npz</code>, "
        "Wayra lo usa sin cambiar nada más."), unsafe_allow_html=True)

t_sel = loc[h]
ahora = serie.iloc[h]

# --- Tarjeta y mejores horas ---------------------------------------------
c1, c2 = st.columns([3, 2], gap="large")
with c1:
    cuando = f"{textos.texto_dia(t_sel.date(), hoy)} · {textos.texto_fecha(t_sel)}"
    st.markdown(estilo.tarjeta(ahora.semaforo, cuando, reglas.ETIQUETAS[ahora.semaforo], ahora.motivo),
                unsafe_allow_html=True)
    st.markdown(estilo.datos_hora(ahora.delta_t, ahora.temperatura_c, ahora.humedad_pct,
                                  ahora.viento_boquilla_kmh), unsafe_allow_html=True)

with c2:
    st.markdown('<div class="w-titulo">Tus mejores horas</div>'
                '<div class="w-sub">Los tramos más largos con buen tiempo en los próximos 3 días.</div>',
                unsafe_allow_html=True)
    mejores = textos.mejores_ventanas(serie, 3)
    if not mejores:
        st.markdown(estilo.ventana_html("En estos 3 días no hay una buena hora en tu zona.",
                                        "Vuelve a mirar mañana: el pronóstico se actualiza cada 6 horas.",
                                        reglas.ROJO), unsafe_allow_html=True)
    for v in mejores:
        st.markdown(estilo.ventana_html(textos.frase_ventana(v, hoy),
                                        f"{v['horas']} horas seguidas · Delta T promedio {v['delta_t']:.1f} °C",
                                        v["estado"]), unsafe_allow_html=True)
    ge, we = serie_gfs.semaforo.iloc[h], ahora.semaforo
    st.markdown(estilo.comparacion(f"{textos.texto_dia(t_sel.date(), hoy)}, {textos.texto_hora(t_sel.hour)}",
                                   ge, we, NOMBRE), unsafe_allow_html=True)

# --- Franja de 72 horas ----------------------------------------------------
st.markdown('<div class="w-titulo" style="margin-top:30px">Los próximos 3 días, hora por hora</div>',
            unsafe_allow_html=True)
dias, nuevo = [], set()
for i, t in enumerate(loc):
    if i == 0 or t.date() != loc[i - 1].date():
        if i:
            nuevo.add(i)
        dias.append([f"{textos.DIAS[t.weekday()][:3]} {t.day}", 0])
    dias[-1][1] += 1


def titulos(s):
    return [f"{textos.texto_fecha(t)}: {m}" for t, m in zip(loc, s.motivo)]


st.markdown(estilo.franja([("Wayra<small> · 3 km</small>", list(serie.semaforo), titulos(serie)),
                           ("GFS<small> · 27 km</small>", list(serie_gfs.semaforo), titulos(serie_gfs))],
                          [(d, n) for d, n in dias], h, nuevo), unsafe_allow_html=True)


# --- Mapas -----------------------------------------------------------------
def sombreado(dem):
    gy, gx = np.gradient(dem)
    return -(gx + gy)


def mapa(modelo: str, titulo: str, alto: int = 600) -> go.Figure:
    est = p.estado[modelo][h]
    c = p.wayra if modelo == "wayra" else p.gfs
    extra = np.stack([p.dt[modelo][h], c.T_C[h], c.RH[h], p.vb[modelo][h], p.dem], -1)
    f = go.Figure()
    f.add_trace(go.Heatmap(z=sombreado(p.dem), x=p.lons, y=p.lats, showscale=False, hoverinfo="skip",
                           colorscale=[[0, "#4e4236"], [0.5, "#a8977f"], [1, "#f4eee3"]]))
    f.add_trace(go.Heatmap(
        z=codigos(est), x=p.lons, y=p.lats, colorscale=ESCALA, zmin=-0.5, zmax=3.5,
        opacity=0.6, showscale=False, customdata=extra,
        hovertemplate=("%{customdata[4]:.0f} m s. n. m.<br>Delta T %{customdata[0]:.1f} °C · "
                       "%{customdata[1]:.0f} °C · HR %{customdata[2]:.0f} %<br>"
                       "viento %{customdata[3]:.0f} km/h<extra></extra>")))
    f.add_trace(go.Scatter(
        x=[v[1] for v in UBICACIONES.values()], y=[v[0] for v in UBICACIONES.values()],
        mode="markers+text", text=list(UBICACIONES), textposition="middle right",
        marker=dict(size=6, color=estilo.TINTA), hoverinfo="skip",
        textfont=dict(size=11, color=estilo.TINTA, family="Work Sans")))
    f.add_trace(go.Scatter(x=[p.lons[col]], y=[p.lats[fila]], mode="markers", hoverinfo="skip",
                           marker=dict(size=16, symbol="circle-open", color=estilo.TINTA, line=dict(width=3))))
    eje = dict(showgrid=False, zeroline=False, ticks="", tickfont=dict(size=10, color=estilo.TINTA_SUAVE))
    f.update_layout(
        title=dict(text=titulo, font=dict(family="Fraunces, Georgia, serif", size=17, color=estilo.TINTA), x=0),
        height=alto, margin=dict(l=0, r=0, t=40, b=0), showlegend=False,
        paper_bgcolor=estilo.PAPEL, plot_bgcolor=estilo.PAPEL, font=dict(family="Work Sans"),
        xaxis=dict(**eje, constrain="domain", ticksuffix="°"),
        yaxis=dict(**eje, scaleanchor="x", scaleratio=1, ticksuffix="°"))
    return f


st.markdown(f'<div class="w-titulo" style="margin-top:30px">El valle el {textos.texto_fecha(t_sel).lower()}</div>',
            unsafe_allow_html=True)
tab_mapa, tab_cmp = st.tabs(["Mapa de Wayra", "GFS frente a Wayra"])
with tab_mapa:
    a, b = st.columns([3, 2], gap="large")
    a.plotly_chart(mapa("wayra", "Cada cuadradito es una zona de 3 km"), width="stretch", config=SIN_BARRA)
    with b:
        est = p.estado["wayra"][h]
        if (est == reglas.NOCHE).all():
            st.markdown(estilo.aviso("A esta hora es de noche en todo el valle. Mueve la hora a la mañana o "
                                     "a la tarde para ver dónde conviene fumigar."), unsafe_allow_html=True)
        else:
            for e, txt in ((reglas.VERDE, "del valle tiene buena hora"), (reglas.AMARILLO, "puede, con cuidado"),
                           (reglas.ROJO, "mejor no fumiga")):
                st.markdown(estilo.cifra(f"{100 * (est == e).mean():.0f} %", txt, reglas.COLORES[e]),
                            unsafe_allow_html=True)
        st.caption("Pasa el dedo o el cursor sobre el mapa para ver los datos de cada zona. "
                   "El círculo marca tu chacra.")

with tab_cmp:
    st.markdown("El GFS mira el valle en cuadros de 27 km: el fondo del valle y la ladera le salen casi iguales. "
                "Wayra baja ese pronóstico a 3 km usando el relieve, y por eso a la misma hora una chacra "
                "puede fumigar y otra a pocos kilómetros no.")
    a, b = st.columns(2, gap="large")
    a.plotly_chart(mapa("gfs", "Pronóstico global (27 km)", 560), width="stretch", config=SIN_BARRA)
    b.plotly_chart(mapa("wayra", "Wayra (3 km)", 560), width="stretch", config=SIN_BARRA)

    dia = serie.semaforo != reglas.NOCHE
    k1, k2, k3 = st.columns(3)
    k1.markdown(estilo.cifra(str(int((serie_gfs.semaforo == reglas.VERDE).sum())),
                             "horas buenas según el GFS"), unsafe_allow_html=True)
    k2.markdown(estilo.cifra(str(int((serie.semaforo == reglas.VERDE).sum())),
                             "horas buenas según Wayra"), unsafe_allow_html=True)
    k3.markdown(estilo.cifra(str(int((serie.semaforo != serie_gfs.semaforo)[dia].sum())),
                             "horas de día en que no coinciden"), unsafe_allow_html=True)

    var = st.radio("Qué ver en tu chacra", ["Delta T", "Temperatura", "Humedad", "Viento"], horizontal=True)
    cv = {"Delta T": "delta_t", "Temperatura": "temperatura_c", "Humedad": "humedad_pct",
          "Viento": "viento_boquilla_kmh"}[var]
    unidad = {"delta_t": "°C", "temperatura_c": "°C", "humedad_pct": "%", "viento_boquilla_kmh": "km/h"}[cv]
    fl = go.Figure()
    if cv == "delta_t":
        fl.add_hrect(y0=2, y1=8, fillcolor=reglas.COLORES[reglas.VERDE], opacity=0.12, line_width=0)
    fl.add_trace(go.Scatter(x=loc, y=serie_gfs[cv], name="GFS 27 km",
                            line=dict(color=estilo.TINTA_SUAVE, dash="dot", width=2)))
    fl.add_trace(go.Scatter(x=loc, y=serie[cv], name="Wayra 3 km", line=dict(color=estilo.CIELO, width=3)))
    fl.add_vline(x=t_sel, line_color=estilo.TINTA, line_width=1.5)
    fl.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor=estilo.PAPEL,
                     plot_bgcolor=estilo.PAPEL, font=dict(family="Work Sans", color=estilo.TINTA),
                     legend=dict(orientation="h", y=1.15), hovermode="x unified",
                     xaxis=dict(showgrid=False, tickformat="%d/%m %Hh"),
                     yaxis=dict(gridcolor=estilo.LINEA, ticksuffix=f" {unidad}"))
    st.plotly_chart(fl, width="stretch", config=SIN_BARRA)

# --- Cómo decide -----------------------------------------------------------
st.markdown('<div class="w-titulo" style="margin-top:34px">Cómo decide Wayra</div>', unsafe_allow_html=True)
a, b, c = st.columns(3, gap="large")
a.markdown("**Delta T manda.** Es la diferencia entre la temperatura del aire y la de bulbo húmedo. "
           "Entre 2 y 8 °C la gota llega bien a la hoja; con menos, escurre; con más de 10, se evapora. "
           "Sale de la temperatura y la humedad, que es lo que el modelo pronostica mejor.")
b.markdown("**El viento solo ajusta.** Es lo que el modelo pronostica con más error (unos 6 km/h), "
           "así que no decide el color: si en la boquilla pasa de 15 km/h, la hora baja un nivel, "
           "de verde a amarillo o de amarillo a rojo.")
c.markdown("**Solo con luz.** Se recomiendan horas entre 6 a. m. y 6 p. m. Los valores son el promedio "
           "de una zona de 3 km, no de un punto exacto. Si va a llover, espera: la lluvia lava el producto.")

with st.expander("Fuentes y datos"):
    st.markdown(
        "- Rangos de Delta T: GRDC, *Spray Application Manual*, módulo 10.3, «Temperature and humidity».\n"
        "- Temperatura de bulbo húmedo: Stull, R. (2011), *Journal of Applied Meteorology and Climatology* 50.\n"
        "- Pronóstico de entrada: GFS de NOAA vía Open-Meteo, bajado a 3 km con el modelo del equipo, "
        "el mismo que se presentó en Kaggle.")
    st.caption(f"Pronóstico: {p.fuente} · generado {p.generated_at} · relieve "
               f"{'oficial (static.npz)' if p.dem_es_real else 'aproximado, falta data/static.npz'}")
    if hay_real:
        st.toggle("Ver datos de ejemplo en lugar del pronóstico", key="forzar_ejemplo")

st.markdown('<div class="w-pie">Wayra · Hackathon IA PUCP 2026 · Callejón de Huaylas, Áncash</div>',
            unsafe_allow_html=True)
