# Wayra en Telegram

El mismo semáforo de la web, por Telegram. El agricultor elige su pueblo (o manda su ubicación) y
el bot le contesta con:

- cómo está la hora actual en su zona (🟢 buena hora, 🟡 con cuidado, 🔴 mejor no, 🌙 de noche) y por qué;
- las tres mejores tandas de horas para fumigar en los próximos 3 días;
- un aviso claro cuando los datos son de ejemplo, mientras no exista `app/forecast.npz`.

Con `/aviso` le llega ese mismo resumen todos los días a las 6 p. m.; con `/cancelar_aviso` deja
de llegarle.

La lógica no está repetida: el bot usa `reglas.py`, `datos.py` y `textos.py` de `app/web/`. Si
cambia un umbral o una frase allá, cambia en los dos.

## Cómo correrlo en Windows

### 1. Crear el bot en Telegram (una sola vez)

1. En Telegram busca **@BotFather** (tiene el check azul) y escríbele `/newbot`.
2. Te pide un nombre visible, por ejemplo `Wayra`.
3. Luego un usuario que termine en `bot`, por ejemplo `wayra_huaylas_bot`. Si está ocupado, prueba otro.
4. BotFather te responde con un **token**, algo como `7012345678:AAH...`. Cópialo.
   Ese token es la clave del bot: no lo pegues en el código, en el chat del grupo ni en GitHub.

### 2. Poner el token

Abre una terminal (PowerShell) en la carpeta del repositorio y copia el archivo de ejemplo:

```powershell
copy app\bot\.env.example app\bot\.env
notepad app\bot\.env
```

En el Bloc de notas deja la línea así, con tu token, y guarda:

```
TELEGRAM_BOT_TOKEN=7012345678:AAH...
```

El archivo `.env` está en `.gitignore`, así que no se sube. Si prefieres no usar el archivo, también
sirve la variable de entorno: `$env:TELEGRAM_BOT_TOKEN="7012345678:AAH..."` en la misma terminal.

### 3. Instalar y arrancar

Desde la raíz del repositorio:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r app\bot\requirements.txt
python app\bot\bot.py
```

Si PowerShell no deja activar el entorno, corre antes
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` y vuelve a intentar.

Cuando aparezca `Wayra listo`, abre tu bot en Telegram (`t.me/<usuario_del_bot>`) y escribe `/start`.
El bot funciona mientras la terminal siga abierta; se detiene con `Ctrl + C`.
El aviso de las 6 p. m. también necesita que la terminal esté abierta a esa hora.

## De dónde salen los datos

Igual que la web: busca `WAYRA_FORECAST`, `app/forecast.npz` o `data/forecast.npz` (formato en
`app/web/CONTRATO_DATOS.md`). Si no hay ninguno, usa datos de ejemplo y lo dice en cada mensaje.
Cuando el backend deje el archivo, el bot lo toma en menos de una hora sin reiniciarlo.

La altitud solo se muestra si está `data/static.npz`; sin él el relieve es aproximado.

## Archivos

| Archivo | Qué hace |
|---|---|
| `bot.py` | Comandos, botones, aviso diario y arranque |
| `mensajes.py` | Arma los textos a partir del pronóstico; no depende de Telegram |
| `.env.example` | Plantilla para el token |
| `tests/` | Pruebas sin red ni token: `python -m pytest app/bot/tests -q` |

Las suscripciones al aviso se guardan en `app/bot/suscriptores.json` (no se sube).
