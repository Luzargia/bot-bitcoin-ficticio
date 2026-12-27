"""Una revision del bot en la nube: opera con dinero ficticio y guarda datos.json.

Una vez por semana guarda tambien velas.json, los precios reales que usan
el simulador de apalancamiento y la pagina de practica.
"""
import json
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone

import bot_bitcoin as bot
import panel_bot as panel

VELAS = bot.CARPETA / "velas.json"
MONEDAS = {"Bitcoin": "XBTEUR", "Ethereum": "ETHEUR", "Solana": "SOLEUR"}


def bajar(par, minutos):
    url = f"https://api.kraken.com/0/public/OHLC?pair={par}&interval={minutos}"
    peticion = urllib.request.Request(url, headers={"User-Agent": "bot-practica/1.0"})
    with urllib.request.urlopen(peticion, timeout=20) as r:
        datos = json.load(r)
    if datos.get("error"):
        raise ValueError(datos["error"])
    filas = next(v for k, v in datos["result"].items() if k != "last")[:-1]
    return [[int(f[0])] + [float(x) for x in f[1:5]] for f in filas]


def guardar_velas():
    ahora = datetime.now(timezone.utc).timestamp()
    if VELAS.exists() and ahora - json.loads(VELAS.read_text())["creado"] < 7 * 86400:
        return
    series = []
    for nombre, par in MONEDAS.items():
        for minutos in (1440, 240):
            series.append({"moneda": nombre, "minutos": minutos, "velas": bajar(par, minutos)})
            time.sleep(1.5)
    VELAS.write_text(json.dumps({"creado": int(ahora), "series": series}, separators=(",", ":")))
    subprocess.run(["git", "add", VELAS.name], cwd=bot.CARPETA, check=False)


def main():
    for intento in range(3):
        panel.estado["ultimo"] = 0.0
        panel.revisar()
        if not panel.estado["error"]:
            break
        if intento < 2:
            time.sleep(30)
    if panel.estado["error"]:
        sys.exit(f"No se ha podido revisar: {panel.estado['error']}")
    (bot.CARPETA / "datos.json").write_text(json.dumps(panel.estado["datos"]), encoding="utf-8")
    try:
        guardar_velas()
    except Exception as e:  # el bot nunca debe fallar por la zona de practica
        print("No se han actualizado las velas de practica:", e)


if __name__ == "__main__":
    main()
