"""Una revision del bot en la nube: opera con dinero ficticio y guarda datos.json."""
import json
import sys
import time

import bot_bitcoin as bot
import panel_bot as panel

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
