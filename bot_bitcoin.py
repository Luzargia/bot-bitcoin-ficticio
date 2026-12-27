"""
Bot de practica: precios REALES de Bitcoin, dinero FICTICIO.

No necesita cuenta, claves ni wallet, y no puede enviar ordenes a ningun sitio:
solo lee precios publicos de Kraken y apunta compras y ventas simuladas aqui.

Regla: si la media de los ultimos 20 dias supera a la de los ultimos 50,
tiene Bitcoin; si no, lo vende y espera.

Uso:  python bot_bitcoin.py          Revisa cada hora hasta que cierres la ventana
      python bot_bitcoin.py una      Revisa una sola vez
"""
import csv
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# ---------------- LO QUE PUEDES CAMBIAR ----------------
PAR = "XBTEUR"          # Bitcoin en euros
MEDIA_CORTA = 20        # dias
MEDIA_LARGA = 50        # dias
DINERO_INICIAL = 1000.0 # euros FICTICIOS (solo cuenta al empezar de cero)
COSTE = 0.0045          # 0,45 % por operacion: comision y deslizamiento supuestos
ESPERA = 3600           # segundos entre revisiones
# -------------------------------------------------------

URL = f"https://api.kraken.com/0/public/OHLC?pair={PAR}&interval=1440"
CARPETA = Path(__file__).resolve().parent
CARTERA = CARPETA / "cartera_ficticia.json"
REGISTRO = CARPETA / "operaciones_ficticias.csv"


def leer_velas(datos):
    """Devuelve (dias cerrados [(fecha, apertura, cierre)], precio actual)."""
    if datos.get("error"):
        raise ValueError(f"Kraken responde: {datos['error']}")
    filas = next(v for k, v in datos["result"].items() if k != "last")
    velas = [(datetime.fromtimestamp(int(f[0]), timezone.utc).date(),
              float(f[1]), float(f[4])) for f in filas]
    if len(velas) < MEDIA_LARGA + 2:
        raise ValueError("Kraken ha dado muy pocos dias de precios.")
    return velas[:-1], velas[-1][2]   # la ultima vela es la de hoy, sin cerrar


def descargar():
    peticion = urllib.request.Request(URL, headers={"User-Agent": "bot-practica/1.0"})
    with urllib.request.urlopen(peticion, timeout=20) as r:
        return leer_velas(json.load(r))


def media(valores, n):
    return sum(valores[-n:]) / n


def quiere_bitcoin(cierres):
    return media(cierres, MEDIA_CORTA) > media(cierres, MEDIA_LARGA)


def comprar(euros, precio):
    return euros * (1 - COSTE) / precio


def vender(btc, precio):
    return btc * precio * (1 - COSTE)


# ---------- Que habria pasado antes ----------
def simular(velas):
    """Decide con el cierre de un dia y opera en la apertura del siguiente."""
    cierres = [v[2] for v in velas]
    euros, btc, ordenes = DINERO_INICIAL, 0.0, 0
    maximo, caida = DINERO_INICIAL, 0.0
    fijo = comprar(DINERO_INICIAL, velas[MEDIA_LARGA][1])
    maximo_fijo, caida_fijo = DINERO_INICIAL, 0.0
    for i in range(MEDIA_LARGA, len(velas)):
        _, apertura, cierre = velas[i]
        dentro = quiere_bitcoin(cierres[i - MEDIA_LARGA:i])
        if dentro and btc == 0:
            btc, euros, ordenes = comprar(euros, apertura), 0.0, ordenes + 1
        elif not dentro and btc > 0:
            euros, btc, ordenes = vender(btc, apertura), 0.0, ordenes + 1
        valor, valor_fijo = euros + btc * cierre, fijo * cierre
        maximo, maximo_fijo = max(maximo, valor), max(maximo_fijo, valor_fijo)
        caida = min(caida, valor / maximo - 1)
        caida_fijo = min(caida_fijo, valor_fijo / maximo_fijo - 1)
    return {"bot": valor, "fijo": valor_fijo, "ordenes": ordenes,
            "caida": caida, "caida_fijo": caida_fijo}


def informe(velas):
    r = simular(velas)
    print("\n=== QUE HABRIA PASADO (precios reales) ===")
    print(f"Del {velas[MEDIA_LARGA][0]} al {velas[-1][0]}, "
          f"empezando con {DINERO_INICIAL:.0f} EUR ficticios")
    print(f"  Bot:                 {r['bot']:9.2f} EUR ({r['bot'] / DINERO_INICIAL - 1:+.1%}), "
          f"peor caida {r['caida']:.1%}, {r['ordenes']} ordenes")
    print(f"  Comprar y no tocar:  {r['fijo']:9.2f} EUR ({r['fijo'] / DINERO_INICIAL - 1:+.1%}), "
          f"peor caida {r['caida_fijo']:.1%}")
    print("  El pasado no garantiza nada sobre el futuro.")


# ---------- Cartera ficticia ----------
def cargar(precio):
    if CARTERA.exists():
        return json.loads(CARTERA.read_text(encoding="utf-8"))
    return {"inicio": datetime.now().isoformat(timespec="minutes"),
            "dinero_inicial": DINERO_INICIAL, "euros": DINERO_INICIAL, "btc": 0.0,
            "btc_sin_tocar": comprar(DINERO_INICIAL, precio)}


def guardar(cartera):
    temporal = CARTERA.with_suffix(".tmp")
    temporal.write_text(json.dumps(cartera, indent=2), encoding="utf-8")
    os.replace(temporal, CARTERA)


def apuntar(accion, btc, precio, euros):
    nuevo = not REGISTRO.exists()
    with REGISTRO.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha", "accion", "btc", "precio_eur", "euros"])
        w.writerow([datetime.now().isoformat(timespec="seconds"), accion,
                    f"{btc:.8f}", f"{precio:.2f}", f"{euros:.2f}"])


def revisar(velas, precio):
    cierres = [v[2] for v in velas]
    cartera = cargar(precio)
    dentro = quiere_bitcoin(cierres)
    accion = "nada, sigue igual"
    operacion = None
    if dentro and cartera["btc"] == 0 and cartera["euros"] > 0:
        gastado = cartera["euros"]
        cartera["btc"], cartera["euros"] = comprar(gastado, precio), 0.0
        operacion = ("COMPRA", cartera["btc"], precio, gastado)
        accion = f"COMPRA ficticia por {gastado:.2f} EUR"
    elif not dentro and cartera["btc"] > 0:
        vendido = cartera["btc"]
        cartera["euros"], cartera["btc"] = vender(vendido, precio), 0.0
        operacion = ("VENTA", vendido, precio, cartera["euros"])
        accion = f"VENTA ficticia por {cartera['euros']:.2f} EUR"
    guardar(cartera)
    if operacion:
        apuntar(*operacion)

    inicial = cartera["dinero_inicial"]
    valor = cartera["euros"] + cartera["btc"] * precio
    fijo = cartera["btc_sin_tocar"] * precio
    print(f"\n[{datetime.now():%d/%m/%Y %H:%M}] Bitcoin: {precio:.2f} EUR")
    print(f"  Media {MEDIA_CORTA} dias: {media(cierres, MEDIA_CORTA):.2f} | "
          f"Media {MEDIA_LARGA} dias: {media(cierres, MEDIA_LARGA):.2f}")
    print(f"  La regla dice: {'TENER Bitcoin' if dentro else 'ESPERAR en euros'}")
    print(f"  El bot hace:   {accion}")
    print(f"  Cartera ficticia: {valor:.2f} EUR ({valor / inicial - 1:+.2%}) | "
          f"Comprar y no tocar: {fijo:.2f} EUR ({fijo / inicial - 1:+.2%})")
    return valor


def main():
    una = sys.argv[1:] == ["una"]
    if sys.argv[1:] and not una:
        print(__doc__)
        return
    print("BOT DE PRACTICA: precios reales, dinero ficticio.")
    primera = True
    while True:
        try:
            velas, precio = descargar()
        except (OSError, ValueError, KeyError, StopIteration) as e:
            print(f"\n[{datetime.now():%H:%M}] No he podido leer el precio: {e}")
            if una:
                sys.exit(1)
            print("  Lo intento otra vez en 1 minuto.")
            time.sleep(60)
            continue
        if primera:
            informe(velas)
            primera = False
        revisar(velas, precio)
        if una:
            return
        print(f"  Proxima revision en {ESPERA // 60} minutos. Cierra la ventana para parar.")
        time.sleep(ESPERA)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nBot parado.")
