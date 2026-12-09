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
.block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1080px; }}
section[data-testid="stSidebar"] {{ background: {PAPEL_2}; border-right: 1px solid {LINEA}; }}
section[data-testid="stSidebar"] * {{ color: {TINTA}; }}

/* Encabezado */
.w-cab {{ display:flex; align-items:center; gap:14px; padding: 4px 0 22px; margin-bottom: 8px; }}
.w-cab .w-marca {{ font-family:{FUENTE_TITULOS}; font-size: 2.1rem; font-weight: 700; line-height:1; color:{TINTA}; }}
.w-cab .w-lema {{ color:{TINTA_SUAVE}; font-size: .98rem; margin-top: 4px; }}
.w-cab .w-donde {{ margin-left:auto; text-align:right; display:flex; flex-direction:column; align-items:flex-end; gap:3px; }}
.w-cab .w-lugar {{ font-family:{FUENTE_TITULOS}; font-size:1.15rem; font-weight:600; color:{TINTA}; }}
.w-cab .w-alt {{ display:inline-flex; align-items:center; gap:6px; color:{TIERRA}; font-size:.8rem;
  letter-spacing:.04em; font-variant-numeric: tabular-nums; }}

/* Avisos propios */
.w-aviso {{ background:#fbf3dc; border:1px solid #ecd9a2; border-left:5px solid #d7a23a; color:#5a4413;
  padding:12px 16px; border-radius:10px; margin: 4px 0 18px; font-size:.95rem; }}
.w-nota-linea {{ color:{TINTA_SUAVE}; font-size:.8rem; margin: -4px 0 10px; }}
.w-nota-linea::before {{ content:""; display:inline-block; width:7px; height:7px; border-radius:50%;
  background:#d7a23a; margin-right:7px; vertical-align:1px; }}

/* Elegir día y hora: botones grandes, fáciles de tocar */
.st-key-dia [role="radiogroup"], [class*="st-key-hora_"] [role="radiogroup"] {{ gap: 8px; flex-wrap: wrap; }}
.st-key-dia button, [class*="st-key-hora_"] button {{ min-height: 44px; border-radius: 999px !important;
  padding: 0 18px; font-weight: 600; border: 1px solid {LINEA} !important; background: #fffdf8; color:{TINTA}; }}
.st-key-dia button[aria-checked="true"] {{ background:{TINTA} !important; border-color:{TINTA} !important; }}
.st-key-dia button[aria-checked="true"] p {{ color:{PAPEL} !important; }}
[class*="st-key-hora_"] button {{ position:relative; min-width: 84px; }}
[class*="st-key-hora_"] button::before {{ content:""; position:absolute; left:12px; top:50%; width:7px; height:7px;
  margin-top:-3.5px; border-radius:50%; }}
[class*="st-key-hora_"] button p {{ padding-left: 8px; }}
[class*="st-key-hora_"] button[aria-checked="true"] p {{ padding-left: 0; font-weight:700; }}
.stApp [data-testid="stWidgetLabel"] p {{ color:{TINTA_SUAVE}; font-size:.9rem; }}

/* Tarjeta principal */
.w-tarjeta {{ border-radius: 20px; padding: 26px 28px 24px; position: relative; overflow:hidden;
  box-shadow: 0 1px 0 rgba(0,0,0,.04), 0 10px 30px -18px rgba(42,33,25,.55); }}
.w-tarjeta .w-cuando {{ font-size: .95rem; opacity:.92; letter-spacing:.01em; }}
.w-tarjeta .w-estado {{ font-family:{FUENTE_TITULOS}; font-size: 2.35rem; font-weight: 700; line-height:1.08;
  margin: 8px 0 10px; }}
.w-tarjeta .w-motivo {{ font-size: 1.04rem; opacity:.95; max-width: 34em; }}
.w-tarjeta svg.w-cerros {{ position:absolute; right:-6px; bottom:-4px; opacity:.16; }}

.w-datos {{ display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 6px; margin-top: 16px; }}
.w-dato {{ padding:2px 4px 2px 12px; border-left:2px solid {LINEA}; }}
.w-dato .w-et {{ font-size:.72rem; color:{TINTA_SUAVE}; text-transform: uppercase; letter-spacing:.07em; }}
.w-dato .w-val {{ font-family:{FUENTE_TITULOS}; font-size:1.3rem; font-weight:600; color:{TINTA}; white-space:nowrap; }}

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
.w-leyenda.w-leyenda-mini {{ margin: -6px 0 14px; font-size:.78rem; gap: 16px; }}
.w-leyenda.w-leyenda-mini i {{ border-radius:50%; width:8px; height:8px; }}
.w-leyenda i {{ display:inline-block; width:11px; height:11px; border-radius:3px; margin-right:5px; vertical-align:-1px; }}

/* Cifras del mapa */
.w-cifra {{ border-top:1px solid {LINEA}; padding:10px 0; }}
.w-cifra .w-num {{ font-family:{FUENTE_TITULOS}; font-size:1.9rem; font-weight:650; }}
.w-cifra .w-et {{ color:{TINTA_SUAVE}; font-size:.88rem; }}

.w-pie {{ color:{TINTA_SUAVE}; font-size:.78rem; line-height:1.55; border-top:1px solid {LINEA}; margin-top:36px;
  padding-top:14px; }}
.w-pie b {{ font-weight:600; color:{TINTA}; }}
.w-cuida {{ display:grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 28px; margin-top: 6px; }}
.w-cuida .w-ico {{ width:34px; height:34px; border-radius:50%; display:flex; align-items:center; justify-content:center;
  background:{PAPEL_2}; color:{TIERRA}; margin-bottom:10px; }}
.w-cuida h4 {{ font-size:1.05rem; margin:0 0 4px; color:{TINTA}; font-weight:600; }}
.w-cuida p {{ color:{TINTA_SUAVE}; font-size:.93rem; margin:0; line-height:1.5; }}

/* Controles de Streamlit con los colores de la marca */
div[data-baseweb="select"] > div {{ background:#fffdf8; border-color:{LINEA}; border-radius:12px; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; }}
.stTabs [data-baseweb="tab"] {{ font-weight:600; }}

@media (max-width: 640px) {{
  .block-container {{ padding-left: 1rem; padding-right: 1rem; }}
  .w-cab .w-marca {{ font-size: 1.7rem; }}
  .w-cab {{ flex-wrap: wrap; padding-bottom: 14px; }}
  .w-cab .w-donde {{ margin-left:0; width:100%; flex-direction:row; align-items:baseline; gap:10px;
    padding-top: 10px; border-top: 1px solid {LINEA}; }}
  .w-cab .w-lugar {{ font-size:1rem; }}
  .w-cuida {{ grid-template-columns: 1fr; gap: 18px; }}
  [class*="st-key-hora_"] button {{ min-width: 0; flex: 0 0 calc((100% - 16px) / 3); padding: 0 8px; }}
  .st-key-dia button {{ padding: 0 14px; }}
  .w-tarjeta {{ padding: 20px 18px; }}
  .w-tarjeta .w-estado {{ font-size: 1.8rem; }}
  .w-datos {{ grid-template-columns: repeat(2, minmax(0,1fr)); row-gap: 10px; }}
  .w-fila .w-nom {{ width:52px; font-size:.72rem; }}
  .w-fila .w-nom small {{ display:none; }}
  .w-dias {{ margin-left:62px; }}
  .w-celdas {{ gap:1px; }}
  .w-celdas span {{ height:22px; border-radius:2px; }}
  .w-celdas span.w-nuevo-dia {{ margin-left:3px; }}
}}
</style>
"""

CERRO_MINI = ('<svg viewBox="0 0 16 10" width="15" height="10" aria-hidden="true">'
              '<path d="M0 10 L5 3 L7.5 5.5 L10.5 0.8 L16 10 Z" fill="currentColor"/></svg>')

CERROS_SVG = """<svg class="w-cerros" width="230" height="110" viewBox="0 0 230 110" aria-hidden="true">
<path d="M0 110 L48 48 L70 70 L110 10 L150 62 L170 44 L230 110 Z" fill="currentColor"/></svg>"""


def altitud_msnm(metros: float) -> str:
    """3183.4 -> '3 183 m.s.n.m.' (espacio fino sin salto entre miles)."""
    return f"{metros:,.0f}".replace(",", "\u202f") + "\u00a0m.s.n.m."


def cabecera(lugar: str, altitud: float | None) -> str:
    """Sin altitud (relieve aproximado, falta data/static.npz) no se muestra la línea de m.s.n.m."""
    alt = "" if altitud is None else f'<span class="w-alt">{CERRO_MINI}{altitud_msnm(altitud)}</span>'
    return f"""
<div class="w-cab">
  {logo(46)}
  <div>
    <div class="w-marca">Wayra</div>
    <div class="w-lema">La hora justa para fumigar tu chacra</div>
  </div>
  <div class="w-donde">
    <span class="w-lugar">{escape(lugar)}</span>
    {alt}
  </div>
</div>"""


def aviso(texto: str) -> str:
    return f'<div class="w-aviso">{texto}</div>'


def nota(texto: str) -> str:
    """Una línea pequeña y discreta (por ejemplo, el aviso de datos de ejemplo)."""
    return f'<div class="w-nota-linea">{texto}</div>'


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
    items = (("Delta T", f"{dt:.1f} °C"), ("Temperatura", f"{t:.0f} °C"),
             ("Humedad", f"{rh:.0f} %"), ("Viento", f"{vb:.0f} km/h"))
    celdas = "".join(f'<div class="w-dato"><div class="w-et">{e}</div><div class="w-val">{v}</div></div>'
                     for e, v in items)
    return f'<div class="w-datos">{celdas}</div>'


def ventana_html(frase: str, detalle: str, estado: str) -> str:
    return f"""
<div class="w-ventana"><span class="w-punto" style="background:{reglas.COLORES[estado]}"></span>
  <div><div class="w-dia">{escape(frase)}</div>{f'<div class="w-det">{escape(detalle)}</div>' if detalle else ""}</div></div>"""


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
    html.append(f'<div class="w-leyenda">{ley}</div></div>')
    return "".join(html)


def cifra(numero: str, etiqueta: str, color: str | None = None) -> str:
    estilo = f' style="color:{color}"' if color else ""
    return f'<div class="w-cifra"><div class="w-num"{estilo}>{numero}</div><div class="w-et">{escape(etiqueta)}</div></div>'


def leyenda_mini() -> str:
    ley = "".join(f'<span><i style="background:{reglas.COLORES[e]}"></i>{t}</span>' for e, t in (
        (reglas.VERDE, "buena hora"), (reglas.AMARILLO, "con cuidado"), (reglas.ROJO, "mejor no")))
    return f'<div class="w-leyenda w-leyenda-mini">{ley}</div>'


def css_horas(clave: str, estados: list[str], sel: int | None) -> str:
    """Pinta cada botón de hora con su color de semáforo; el elegido va relleno y los demás suaves."""
    reglas_css = []
    base = f".st-key-{clave} button"
    for k, e in enumerate(estados, start=1):
        c = reglas.COLORES[e]
        if k - 1 == sel:
            reglas_css.append(f"{base}:nth-of-type({k}) {{ background:{c} !important; border-color:{c} !important;"
                              f" color:{TEXTO_SOBRE[e]} !important; box-shadow:0 0 0 3px {PAPEL}, 0 0 0 5px {c}; }}")
        else:
            reglas_css.append(f"{base}:nth-of-type({k}) {{ background:{c}1f !important; border-color:{c}80 !important; }}"
                              f"{base}:nth-of-type({k})::before {{ background:{c}; }}")
    return "<style>" + "".join(reglas_css) + "</style>"


ICONOS = {
    "gota": '<svg viewBox="0 0 24 24" width="18" height="18"><path d="M12 3 C9 8 6 11 6 15 a6 6 0 0 0 12 0 '
            'C18 11 15 8 12 3 Z" fill="currentColor"/></svg>',
    "viento": '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" '
              'stroke-linecap="round"><path d="M3 9 H14 a3 3 0 1 0 -3 -3"/><path d="M3 15 H18 a3 3 0 1 1 -3 3"/></svg>',
    "cerro": '<svg viewBox="0 0 24 24" width="18" height="18"><path d="M2 20 L9 9 L12.5 13.5 L16 7 L22 20 Z" '
             'fill="currentColor"/></svg>',
}


def cuida(items: list[tuple[str, str, str]]) -> str:
    """items: [(icono, título, texto)]"""
    bloques = "".join(f'<div><div class="w-ico">{ICONOS[i]}</div><h4>{escape(t)}</h4><p>{escape(x)}</p></div>'
                      for i, t, x in items)
    return f'<div class="w-cuida">{bloques}</div>'
