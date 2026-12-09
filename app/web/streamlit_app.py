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
import pandas as pd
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

# --- Lugar -----------------------------------------------------------------
cab = st.empty()
c_lugar, _ = st.columns([2, 3])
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
cab.markdown(estilo.cabecera(lugar, p.dem[fila, col] if p.dem_es_real else None), unsafe_allow_html=True)
if p.es_ejemplo:
    st.markdown(estilo.nota("Vista de ejemplo: el pronóstico de hoy aún no se ha cargado."),
                unsafe_allow_html=True)

# --- Día y hora: botones, sin deslizadores --------------------------------
# Solo las horas que no han pasado (igual que el bot): el forecast.npz puede haber empezado antes
vigente = (serie.hora_utc >= pd.Timestamp.now(tz="UTC").floor("h")).values
de_dia = np.flatnonzero((serie.semaforo != reglas.NOCHE).values & vigente)
if len(de_dia) == 0:                       # pronóstico viejo: se muestra lo que haya
    vigente = np.ones(p.H, dtype=bool)
    de_dia = np.flatnonzero((serie.semaforo != reglas.NOCHE).values)
if len(de_dia) == 0:                       # no debería pasar con 72 h, pero por si acaso
    de_dia = np.arange(p.H)
fechas = list(dict.fromkeys(loc[i].date() for i in de_dia))[:3]
horas_de = {d: [int(i) for i in de_dia if loc[i].date() == d] for d in fechas}

dia = st.segmented_control("¿Qué día?", fechas, format_func=lambda d: textos.texto_dia(d, hoy),
                           default=fechas[0], key="dia") or fechas[0]
idx = horas_de[dia]
estados_dia = [serie.semaforo.iloc[i] for i in idx]
verdes = [i for i, e in zip(idx, estados_dia) if e == reglas.VERDE]
clave = f"hora_{dia:%Y%m%d}"
h = st.pills("¿A qué hora?", idx, format_func=lambda i: textos.texto_hora(loc[i].hour),
             default=(verdes or idx)[0], key=clave)
if h is None:                               # si vuelve a tocar la hora elegida, no la soltamos
    h = (verdes or idx)[0]
st.markdown(estilo.leyenda_mini(), unsafe_allow_html=True)

t_sel = loc[h]
ahora = serie.iloc[h]

# --- Respuesta y mejores horas --------------------------------------------
c1, c2 = st.columns([3, 2], gap="large")
with c1:
    cuando = f"{textos.texto_dia(t_sel.date(), hoy)} · {textos.texto_fecha(t_sel)}"
    st.markdown(estilo.css_horas(clave, estados_dia, idx.index(h))
                + estilo.tarjeta(ahora.semaforo, cuando, reglas.ETIQUETAS[ahora.semaforo], ahora.motivo),
                unsafe_allow_html=True)
    st.markdown(estilo.datos_hora(ahora.delta_t, ahora.temperatura_c, ahora.humedad_pct,
                                  ahora.viento_boquilla_kmh), unsafe_allow_html=True)

with c2:
    st.markdown('<div class="w-titulo">Tus mejores horas</div>', unsafe_allow_html=True)
    mejores = textos.mejores_ventanas(serie[vigente], 3)
    if not mejores:
        st.markdown(estilo.ventana_html("Estos días conviene esperar.",
                                        "Wayra se actualiza cada 6 horas: vuelve a mirar mañana.",
                                        reglas.AMARILLO), unsafe_allow_html=True)
    for v in mejores:
        st.markdown(estilo.ventana_html(textos.frase_ventana(v, hoy), textos.detalle_ventana(v),
                                        v["estado"]), unsafe_allow_html=True)

# --- Franja de 72 horas (para la comparación) -----------------------------
dias, nuevo = [], set()
for i, t in enumerate(loc):
    if i == 0 or t.date() != loc[i - 1].date():
        if i:
            nuevo.add(i)
        dias.append([f"{textos.DIAS[t.weekday()][:3]} {t.day}", 0])
    dias[-1][1] += 1


def titulos(s):
    return [f"{textos.texto_fecha(t)}: {m}" for t, m in zip(loc, s.motivo)]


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
        hovertemplate=(("%{customdata[4]:,.0f} m.s.n.m.<br>" if p.dem_es_real else "") + "Delta T %{customdata[0]:.1f} °C · "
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


st.markdown(f'<div class="w-titulo" style="margin-top:40px">El valle el {textos.texto_fecha(t_sel).lower()}</div>',
            unsafe_allow_html=True)
tab_mapa, tab_cmp = st.tabs(["Mapa del valle", "Wayra frente al pronóstico global"])
with tab_mapa:
    a, b = st.columns([3, 2], gap="large")
    a.plotly_chart(mapa("wayra", "Cada cuadro es una zona de 3 km"), width="stretch", config=SIN_BARRA)
    with b:
        est = p.estado["wayra"][h]
        if (est == reglas.NOCHE).all():
            st.markdown(estilo.aviso("A esta hora es de noche en todo el valle. Elige una hora de la mañana "
                                     "o de la tarde."), unsafe_allow_html=True)
        else:
            orden = [reglas.VERDE, reglas.AMARILLO, reglas.ROJO]
            reales = [100 * (est == e).mean() for e in orden]
            enteros = textos.porcentajes_100(reales)
            for e, real, ent, txt in zip(orden, reales, enteros, ("del valle: buena hora",
                                                                  "del valle: con cuidado",
                                                                  "del valle: mejor no fumigar")):
                st.markdown(estilo.cifra(textos.texto_porcentaje(real, ent), txt, reglas.COLORES[e]),
                            unsafe_allow_html=True)
        st.caption("Toca el mapa para ver cada zona. El círculo marca tu chacra.")

with tab_cmp:
    st.markdown("El pronóstico global ve el valle en cuadros de 27 km. **Wayra lo afina a 3 km** con el relieve "
                "de cada quebrada: por eso distingue la chacra del fondo del valle de la que está en la ladera.")
    a, b = st.columns(2, gap="large")
    a.plotly_chart(mapa("gfs", "Pronóstico global · 27 km", 560), width="stretch", config=SIN_BARRA)
    b.plotly_chart(mapa("wayra", "Wayra · 3 km", 560), width="stretch", config=SIN_BARRA)

    dia = serie.semaforo != reglas.NOCHE
    k1, k2, k3 = st.columns(3)
    k1.markdown(estilo.cifra(str(int((serie_gfs.semaforo == reglas.VERDE).sum())),
                             "horas buenas según el pronóstico global"), unsafe_allow_html=True)
    k2.markdown(estilo.cifra(str(int((serie.semaforo == reglas.VERDE).sum())),
                             "horas buenas según Wayra"), unsafe_allow_html=True)
    k3.markdown(estilo.cifra(str(int((serie.semaforo != serie_gfs.semaforo)[dia].sum())),
                             "horas en que Wayra afina la recomendación"), unsafe_allow_html=True)

    st.markdown(estilo.franja([("Wayra<small> · 3 km</small>", list(serie.semaforo), titulos(serie)),
                               ("Global<small> · 27 km</small>", list(serie_gfs.semaforo), titulos(serie_gfs))],
                              [(d, n) for d, n in dias], h, nuevo), unsafe_allow_html=True)

    var = st.radio("Qué ver en tu chacra", ["Delta T", "Temperatura", "Humedad", "Viento"], horizontal=True)
    cv = {"Delta T": "delta_t", "Temperatura": "temperatura_c", "Humedad": "humedad_pct",
          "Viento": "viento_boquilla_kmh"}[var]
    unidad = {"delta_t": "°C", "temperatura_c": "°C", "humedad_pct": "%", "viento_boquilla_kmh": "km/h"}[cv]
    fl = go.Figure()
    if cv == "delta_t":
        fl.add_hrect(y0=2, y1=8, fillcolor=reglas.COLORES[reglas.VERDE], opacity=0.12, line_width=0)
    fl.add_trace(go.Scatter(x=loc, y=serie_gfs[cv], name="Pronóstico global · 27 km",
                            line=dict(color=estilo.TINTA_SUAVE, dash="dot", width=2)))
    fl.add_trace(go.Scatter(x=loc, y=serie[cv], name="Wayra · 3 km", line=dict(color=estilo.CIELO, width=3)))
    fl.add_vline(x=t_sel, line_color=estilo.TINTA, line_width=1.5)
    fl.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor=estilo.PAPEL,
                     plot_bgcolor=estilo.PAPEL, font=dict(family="Work Sans", color=estilo.TINTA),
                     legend=dict(orientation="h", y=1.15), hovermode="x unified",
                     xaxis=dict(showgrid=False, tickformat="%d/%m %Hh"),
                     yaxis=dict(gridcolor=estilo.LINEA, ticksuffix=f" {unidad}"))
    st.plotly_chart(fl, width="stretch", config=SIN_BARRA)

# --- Qué cuida Wayra --------------------------------------------------------
st.markdown('<div class="w-titulo" style="margin-top:40px">Lo que Wayra cuida por ti</div>', unsafe_allow_html=True)
st.markdown(estilo.cuida([
    ("gota", "Que la gota llegue a la hoja",
     "Wayra mira la temperatura y la humedad de tu zona y busca las horas en que el producto "
     "ni escurre ni se evapora."),
    ("viento", "Que el producto no se vaya con el viento",
     "Si sopla fuerte a la altura de la boquilla, Wayra te avisa y te propone otra hora."),
    ("cerro", "Tu chacra, no la ciudad",
     "Un pronóstico para cada zona de 3 km del Callejón de Huaylas, con el relieve de tu quebrada, "
     "hora por hora, para los próximos tres días."),
]), unsafe_allow_html=True)

st.markdown(
    '<div class="w-pie"><b>Wayra</b> · Callejón de Huaylas, Áncash · Hackathon IA PUCP 2026<br>'
    "Rangos de Delta T: GRDC, <i>Spray Application Manual</i>, módulo 10.3. Bulbo húmedo: Stull (2011), "
    "<i>J. Appl. Meteor. Climatol.</i> 50. Pronóstico base: GFS de NOAA vía Open-Meteo, afinado a 3 km por Wayra."
    f"<br>Actualizado: {textos.texto_generado(p.generated_at)}</div>", unsafe_allow_html=True)
if hay_real:
    with st.expander("Opciones de demostración"):
        st.toggle("Ver datos de ejemplo en lugar del pronóstico", key="forzar_ejemplo")
