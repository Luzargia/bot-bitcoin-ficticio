"""
Panel visual del bot de practica. Se abre en tu navegador.

Funciona solo en este ordenador (127.0.0.1): nadie de fuera puede verlo.
Precios REALES, dinero FICTICIO. No puede enviar ordenes a ningun sitio.
"""
import csv
import http.server
import json
import threading
import time
import webbrowser
from datetime import datetime

import bot_bitcoin as bot

PUERTO = 8765
DIRECCION = f"http://127.0.0.1:{PUERTO}/"
CADA = 300                  # segundos entre revisiones
PAGINA = bot.CARPETA / "panel.html"
HISTORIAL = bot.CARPETA / "historial_cartera.csv"

cerrojo = threading.Lock()
estado = {"datos": None, "error": None, "ultimo": 0.0}


def curva(velas):
    """La simulacion historica dia a dia, con la misma regla que el bot."""
    cierres = [v[2] for v in velas]
    n = bot.MEDIA_LARGA
    euros, btc = bot.DINERO_INICIAL, 0.0
    fijo = bot.comprar(bot.DINERO_INICIAL, velas[n][1])
    salida = []
    for i in range(n, len(velas)):
        fecha, apertura, cierre = velas[i]
        previos = cierres[i - n:i]
        dentro = bot.quiere_bitcoin(previos)
        if dentro and btc == 0:
            btc, euros = bot.comprar(euros, apertura), 0.0
        elif not dentro and btc > 0:
            euros, btc = bot.vender(btc, apertura), 0.0
        hasta = cierres[i - n + 1:i + 1]
        salida.append({"f": fecha.isoformat(), "p": cierre, "dentro": dentro,
                       "corta": round(bot.media(hasta, bot.MEDIA_CORTA), 2),
                       "larga": round(bot.media(hasta, n), 2),
                       "bot": round(euros + btc * cierre, 2),
                       "fijo": round(fijo * cierre, 2)})
    return salida


def leer_csv(ruta):
    if not ruta.exists():
        return []
    with ruta.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def guardar_historial(valor, fijo, forzar):
    """Un punto por hora como mucho, y siempre que haya una operacion."""
    filas = leer_csv(HISTORIAL)
    ahora = datetime.now()
    if filas and not forzar:
        pasado = (ahora - datetime.fromisoformat(filas[-1]["fecha"])).total_seconds()
        if 0 <= pasado < 3500:
            return
    nuevo = not HISTORIAL.exists()
    with HISTORIAL.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha", "bot", "fijo"])
        w.writerow([ahora.isoformat(timespec="seconds"), f"{valor:.2f}", f"{fijo:.2f}"])


def revisar():
    with cerrojo:
        if time.monotonic() - estado["ultimo"] < 10 and estado["datos"]:
            return
        estado["ultimo"] = time.monotonic()
        try:
            velas, precio = bot.descargar()
            antes = len(leer_csv(bot.REGISTRO))
            valor = bot.revisar(velas, precio)
            operaciones = leer_csv(bot.REGISTRO)
            cartera = bot.cargar(precio)
            fijo = cartera["btc_sin_tocar"] * precio
            guardar_historial(valor, fijo, len(operaciones) != antes)
            cierres = [v[2] for v in velas]
            estado["datos"] = {
                "hora": datetime.now().isoformat(timespec="seconds"),
                "precio": precio, "ayer": cierres[-1],
                "corta": bot.media(cierres, bot.MEDIA_CORTA),
                "larga": bot.media(cierres, bot.MEDIA_LARGA),
                "n_corta": bot.MEDIA_CORTA, "n_larga": bot.MEDIA_LARGA,
                "dentro": cartera["btc"] > 0, "euros": cartera["euros"],
                "btc": cartera["btc"], "inicial": cartera["dinero_inicial"],
                "inicio": cartera["inicio"], "valor": valor, "fijo": fijo,
                "coste": bot.COSTE, "simulado": bot.DINERO_INICIAL,
                "dias": curva(velas), "operaciones": operaciones[::-1],
                "historial": leer_csv(HISTORIAL)}
            estado["error"] = None
        except (OSError, ValueError, KeyError, StopIteration) as e:
            estado["error"] = f"{datetime.now():%H:%M}: {e}"
            print("No he podido revisar:", e)


def vigilar():
    while True:
        revisar()
        time.sleep(60 if estado["error"] else CADA)


class Panel(http.server.BaseHTTPRequestHandler):
    def responder(self, codigo, cuerpo, tipo="application/json; charset=utf-8"):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def permitido(self):
        # Solo este panel, no otras webs que tengas abiertas
        return self.headers.get("Host") in (f"127.0.0.1:{PUERTO}", f"localhost:{PUERTO}")

    def do_GET(self):
        if not self.permitido():
            return self.responder(403, b"{}")
        if self.path == "/":
            return self.responder(200, PAGINA.read_bytes(), "text/html; charset=utf-8")
        if self.path == "/datos":
            cuerpo = {"datos": estado["datos"], "error": estado["error"]}
            return self.responder(200, json.dumps(cuerpo).encode())
        self.responder(404, b"{}")

    def do_POST(self):
        if not self.permitido() or self.headers.get("X-Panel") != "si":
            return self.responder(403, b"{}")
        if self.path == "/revisar":
            revisar()
            return self.responder(200, b"{}")
        if self.path == "/parar":
            self.responder(200, b"{}")
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        self.responder(404, b"{}")

    def log_message(self, *a):
        pass


class Servidor(http.server.ThreadingHTTPServer):
    allow_reuse_address = False   # en Windows evita abrir dos bots a la vez
    daemon_threads = True


def main():
    try:
        servidor = Servidor(("127.0.0.1", PUERTO), Panel)
    except OSError:
        print("El panel ya estaba abierto. Te lo muestro en el navegador.")
        webbrowser.open(DIRECCION)
        return
    threading.Thread(target=vigilar, daemon=True).start()
    print(f"Panel abierto en {DIRECCION}\nDeja esta ventana minimizada: es el bot trabajando.")
    webbrowser.open(DIRECCION)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    with cerrojo:                 # no cortar a mitad de un guardado
        print("Bot parado.")


if __name__ == "__main__":
    main()
