"""Identidad visual de Wayra: colores, tipografía, marca y piezas HTML de la página."""
from __future__ import annotations

from html import escape

import reglas

# Colores de la marca (papel, tinta, tierra, cielo de altura)
PAPEL = "#f6f1e7"
PAPEL_2 = "#efe7d8"
TINTA = "#2a2119"
TINTA_SUAVE = "#6f6255"
TIERRA = "#8a5a35"
CIELO = "#2f5d86"
LINEA = "#ded3c1"

FUENTE_TITULOS = "'Fraunces', Georgia, 'Times New Roman', serif"
FUENTE_TEXTO = "'Work Sans', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"

TEXTO_SOBRE = {reglas.VERDE: "#ffffff", reglas.AMARILLO: TINTA, reglas.ROJO: "#ffffff", reglas.NOCHE: TINTA}


LOGO_SVG = """
<svg viewBox="0 0 64 64" width="{s}" height="{s}" aria-hidden="true">
  <circle cx="32" cy="32" r="31" fill="{cielo}"/>
  <path d="M4 46 L19 27 L25 34 L35 17 L46 31 L51 25 L60 46 Z" fill="{papel}"/>
  <path d="M31 22 L35 17 L39 23 L36 21 L34 24 Z" fill="{cielo}" opacity=".35"/>
  <path d="M4 46 L60 46 L60 52 Q32 60 4 52 Z" fill="{verde}"/>
  <path d="M9 39 Q21 33 32 38 T55 36" stroke="{quinua}" stroke-width="3" fill="none" stroke-linecap="round"/>
  <path d="M17 44 Q27 40 36 43" stroke="{quinua}" stroke-width="2.2" fill="none" stroke-linecap="round"/>
</svg>
"""


def logo(s: int = 44) -> str:
    return LOGO_SVG.format(s=s, cielo=CIELO, papel=PAPEL, verde=reglas.COLORES[reglas.VERDE],
                           quinua=reglas.COLORES[reglas.AMARILLO])


CSS = f"""
<style>
@font-face {{ font-family: 'Fraunces'; src: url('app/static/fonts/Fraunces.woff2') format('woff2');
  font-weight: 400 800; font-display: swap; }}
@font-face {{ font-family: 'Work Sans'; src: url('app/static/fonts/WorkSans.woff2') format('woff2');
  font-weight: 400 700; font-display: swap; }}

.stApp, .stApp p, .stApp label, .stApp input, .stApp button, .stApp li {{ font-family: {FUENTE_TEXTO}; }}
[data-testid="stIconMaterial"], .material-symbols-rounded {{ font-family: 'Material Symbols Rounded' !important; }}
h1, h2, h3, h4, .w-serif {{ font-family: {FUENTE_TITULOS} !important; letter-spacing: -0.01em; }}
.stApp {{ background: {PAPEL}; color: {TINTA}; }}
header[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stToolbar"], [data-testid="stDecoration"], footer, #MainMenu {{ display: none !important; }}
.block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1180px; }}
section[data-testid="stSidebar"] {{ background: {PAPEL_2}; border-right: 1px solid {LINEA}; }}
section[data-testid="stSidebar"] * {{ color: {TINTA}; }}

/* Encabezado */
.w-cab {{ display:flex; align-items:center; gap:14px; padding: 4px 0 18px; border-bottom: 1px solid {LINEA};
  margin-bottom: 18px; }}
.w-cab .w-marca {{ font-family:{FUENTE_TITULOS}; font-size: 2.1rem; font-weight: 700; line-height:1; color:{TINTA}; }}
.w-cab .w-lema {{ color:{TINTA_SUAVE}; font-size: .98rem; margin-top: 4px; }}
.w-cab .w-quechua {{ font-style: italic; }}

/* Avisos propios */
.w-aviso {{ background:#fbf3dc; border:1px solid #ecd9a2; border-left:5px solid #d7a23a; color:#5a4413;
  padding:12px 16px; border-radius:10px; margin: 4px 0 18px; font-size:.95rem; }}

/* Tarjeta principal */
.w-tarjeta {{ border-radius: 20px; padding: 26px 28px 24px; position: relative; overflow:hidden;
  box-shadow: 0 1px 0 rgba(0,0,0,.04), 0 10px 30px -18px rgba(42,33,25,.55); }}
.w-tarjeta .w-cuando {{ font-size: .95rem; opacity:.92; letter-spacing:.01em; }}
.w-tarjeta .w-estado {{ font-family:{FUENTE_TITULOS}; font-size: 2.35rem; font-weight: 700; line-height:1.08;
  margin: 8px 0 10px; }}
.w-tarjeta .w-motivo {{ font-size: 1.04rem; opacity:.95; max-width: 34em; }}
.w-tarjeta svg.w-cerros {{ position:absolute; right:-6px; bottom:-4px; opacity:.16; }}

.w-datos {{ display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 10px; margin-top: 14px; }}
.w-dato {{ background:#fffdf8; border:1px solid {LINEA}; border-radius:14px; padding:10px 12px; }}
.w-dato .w-et {{ font-size:.78rem; color:{TINTA_SUAVE}; text-transform: uppercase; letter-spacing:.06em; }}
.w-dato .w-val {{ font-family:{FUENTE_TITULOS}; font-size:1.55rem; font-weight:600; color:{TINTA}; }}
.w-dato .w-nota {{ font-size:.75rem; color:{TINTA_SUAVE}; }}
.w-dato.w-principal {{ border-color:{TINTA}; border-width:1.5px; }}
.w-dato.w-secundario .w-val {{ color:{TINTA_SUAVE}; }}

/* Mejores horas */
.w-titulo {{ font-family:{FUENTE_TITULOS}; font-size:1.35rem; font-weight:650; margin: 2px 0 10px; color:{TINTA}; }}
.w-sub {{ color:{TINTA_SUAVE}; font-size:.92rem; margin:-6px 0 12px; }}
.w-ventana {{ display:flex; gap:12px; align-items:flex-start; padding:12px 0; border-bottom:1px dashed {LINEA}; }}
.w-ventana:last-child {{ border-bottom:none; }}
.w-punto {{ width:12px; height:12px; border-radius:50%; margin-top:7px; flex:none; }}
.w-ventana .w-dia {{ font-weight:600; font-size:1.06rem; }}
.w-ventana .w-det {{ color:{TINTA_SUAVE}; font-size:.86rem; }}
.w-compara {{ margin-top:12px; background:#fffdf8; border:1px solid {LINEA}; border-radius:14px; padding:12px 14px;
  font-size:.93rem; }}
.w-chip {{ display:inline-block; padding:1px 10px; border-radius:999px; font-size:.82rem; font-weight:600; }}
.w-compara .w-par {{ display:flex; justify-content:space-between; align-items:center; padding:3px 0; }}
.w-compara .w-cab-par {{ color:{TINTA_SUAVE}; font-size:.82rem; margin-bottom:4px; }}

/* Franja de 72 horas */
.w-franja {{ background:#fffdf8; border:1px solid {LINEA}; border-radius:16px; padding:14px 16px 10px; }}
.w-fila {{ display:flex; align-items:center; gap:10px; margin:6px 0; }}
.w-fila .w-nom {{ width:92px; flex:none; font-size:.82rem; color:{TINTA_SUAVE}; text-align:right; }}
.w-celdas {{ display:flex; gap:2px; flex:1; min-width:0; }}
.w-celdas span {{ flex:1; min-width:0; height:26px; border-radius:3px; }}
.w-celdas span.w-sel {{ outline: 2.5px solid {TINTA}; outline-offset:1px; }}
.w-celdas span.w-nuevo-dia {{ margin-left:6px; }}
.w-dias {{ display:flex; gap:2px; margin-left:102px; font-size:.75rem; color:{TINTA_SUAVE}; }}
.w-dias span {{ min-width:0; overflow:hidden; white-space:nowrap; }}
.w-leyenda {{ display:flex; flex-wrap:wrap; gap:14px; font-size:.82rem; color:{TINTA_SUAVE}; margin-top:8px; }}
.w-leyenda i {{ display:inline-block; width:11px; height:11px; border-radius:3px; margin-right:5px; vertical-align:-1px; }}

/* Cifras del mapa */
.w-cifra {{ border-top:1px solid {LINEA}; padding:10px 0; }}
.w-cifra .w-num {{ font-family:{FUENTE_TITULOS}; font-size:1.9rem; font-weight:650; }}
.w-cifra .w-et {{ color:{TINTA_SUAVE}; font-size:.88rem; }}

.w-pie {{ color:{TINTA_SUAVE}; font-size:.86rem; border-top:1px solid {LINEA}; margin-top:28px; padding-top:14px; }}

/* Controles de Streamlit con los colores de la marca */
div[data-baseweb="select"] > div {{ background:#fffdf8; border-color:{LINEA}; border-radius:12px; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; }}
.stTabs [data-baseweb="tab"] {{ font-weight:600; }}

@media (max-width: 640px) {{
  .block-container {{ padding-left: 1rem; padding-right: 1rem; }}
  .w-cab .w-marca {{ font-size: 1.7rem; }}
  .w-cab .w-donde {{ display:none; }}
  .w-tarjeta {{ padding: 20px 18px; }}
  .w-tarjeta .w-estado {{ font-size: 1.8rem; }}
  .w-datos {{ grid-template-columns: repeat(2, minmax(0,1fr)); }}
  .w-fila .w-nom {{ width:52px; font-size:.72rem; }}
  .w-fila .w-nom small {{ display:none; }}
  .w-dias {{ margin-left:62px; }}
  .w-celdas {{ gap:1px; }}
  .w-celdas span {{ height:22px; border-radius:2px; }}
  .w-celdas span.w-nuevo-dia {{ margin-left:3px; }}
}}
</style>
"""

CERROS_SVG = """<svg class="w-cerros" width="230" height="110" viewBox="0 0 230 110" aria-hidden="true">
<path d="M0 110 L48 48 L70 70 L110 10 L150 62 L170 44 L230 110 Z" fill="currentColor"/></svg>"""


def cabecera(lugar: str, altitud: float) -> str:
    return f"""
<div class="w-cab">
  {logo(48)}
  <div>
    <div class="w-marca">Wayra</div>
    <div class="w-lema">La hora justa para fumigar tu chacra · <span class="w-quechua">wayra</span> es «viento» en quechua</div>
  </div>
  <div style="margin-left:auto;text-align:right" class="w-lema w-donde">
    <b style="color:{TINTA}">{escape(lugar)}</b><br>{altitud:,.0f} m s. n. m.
  </div>
</div>""".replace(",", " ")


def aviso(texto: str) -> str:
    return f'<div class="w-aviso">{texto}</div>'


def tarjeta(estado: str, cuando: str, titulo: str, motivo: str) -> str:
    fondo, letra = reglas.COLORES[estado], TEXTO_SOBRE[estado]
    return f"""
<div class="w-tarjeta" style="background:{fondo};color:{letra}">
  <div class="w-cuando">{escape(cuando)}</div>
  <div class="w-estado">{escape(titulo)}</div>
  <div class="w-motivo">{escape(motivo)}</div>
  {CERROS_SVG}
</div>"""


def datos_hora(dt: float, t: float, rh: float, vb: float) -> str:
    return f"""
<div class="w-datos">
  <div class="w-dato w-principal"><div class="w-et">Delta T</div><div class="w-val">{dt:.1f} °C</div>
    <div class="w-nota">decide el color · ideal 2 a 8</div></div>
  <div class="w-dato"><div class="w-et">Temperatura</div><div class="w-val">{t:.0f} °C</div></div>
  <div class="w-dato"><div class="w-et">Humedad</div><div class="w-val">{rh:.0f} %</div></div>
  <div class="w-dato w-secundario"><div class="w-et">Viento</div><div class="w-val">{vb:.0f} km/h</div>
    <div class="w-nota">criterio secundario</div></div>
</div>"""


def ventana_html(frase: str, detalle: str, estado: str) -> str:
    return f"""
<div class="w-ventana"><span class="w-punto" style="background:{reglas.COLORES[estado]}"></span>
  <div><div class="w-dia">{escape(frase)}</div><div class="w-det">{escape(detalle)}</div></div></div>"""


def comparacion(hora: str, gfs: str, wayra: str, nombres: dict) -> str:
    return (f'<div class="w-compara"><div class="w-cab-par">{escape(hora)}, según cada pronóstico</div>'
            f'<div class="w-par"><span>Pronóstico global (27 km)</span>{chip(gfs, nombres[gfs])}</div>'
            f'<div class="w-par"><span><b>Wayra, tu chacra (3 km)</b></span>{chip(wayra, nombres[wayra])}</div></div>')


def chip(estado: str, texto: str) -> str:
    return (f'<span class="w-chip" style="background:{reglas.COLORES[estado]};'
            f'color:{TEXTO_SOBRE[estado]}">{escape(texto)}</span>')


def franja(filas: list[tuple[str, list[str], list[str]]], etiquetas_dia: list[tuple[str, int]],
           sel: int, nuevo_dia: set[int]) -> str:
    """filas: [(nombre, estados, títulos)]; etiquetas_dia: [(texto, n_horas)]."""
    dias = "".join(f'<span style="flex:{n}">{escape(t)}</span>' for t, n in etiquetas_dia)
    html = [f'<div class="w-franja"><div class="w-dias">{dias}</div>']
    for nombre, estados, titulos in filas:
        celdas = []
        for i, (e, tt) in enumerate(zip(estados, titulos)):
            cls = " ".join(c for c in ("w-sel" if i == sel else "", "w-nuevo-dia" if i in nuevo_dia else "") if c)
            celdas.append(f'<span class="{cls}" style="background:{reglas.COLORES[e]}" title="{escape(tt)}"></span>')
        html.append(f'<div class="w-fila"><div class="w-nom">{nombre}</div>'
                    f'<div class="w-celdas">{"".join(celdas)}</div></div>')
    ley = "".join(f'<span><i style="background:{reglas.COLORES[e]}"></i>{t}</span>' for e, t in (
        (reglas.VERDE, "buena hora"), (reglas.AMARILLO, "con cuidado"), (reglas.ROJO, "mejor no"),
        (reglas.NOCHE, "noche")))
    html.append(f'<div class="w-leyenda">{ley}<span>El recuadro oscuro es la hora que elegiste.</span></div></div>')
    return "".join(html)


def cifra(numero: str, etiqueta: str, color: str | None = None) -> str:
    estilo = f' style="color:{color}"' if color else ""
    return f'<div class="w-cifra"><div class="w-num"{estilo}>{numero}</div><div class="w-et">{escape(etiqueta)}</div></div>'
