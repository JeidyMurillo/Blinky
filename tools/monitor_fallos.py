"""Monitor para SCRUM-48: registra MQTT del nodo y filas de blinky.db con hora.

Uso (con la app abierta, mientras se provocan los fallos):
    python tools/monitor_fallos.py app/blinky.db docs/evidencias/scrum48/monitor_fallos.txt

Un hueco de más de 2 s entre lecturas fatiga/ambient marca el inicio y fin
del fallo; las líneas DB muestran que no se pierden filas ya guardadas.
"""
import sqlite3, sys, time
from datetime import datetime
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

DB = sys.argv[1]
OUT = open(sys.argv[2], "a", encoding="utf-8", buffering=1)


def log(msg):
    OUT.write(f"{datetime.now():%H:%M:%S} {msg}\n")


def counts():
    try:
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=1)
        r = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
             for t in ("ambient_samples", "blink_samples", "sessions")}
        con.close()
        return r
    except Exception as exc:
        return f"db-error {exc}"


c = mqtt.Client(CallbackAPIVersion.VERSION2, client_id="blinky-monitor-48")
c.on_connect = lambda cl, u, f, rc, p=None: (log(f"MONITOR conectado al broker rc={rc}"), cl.subscribe("fatiga/ambient/#"))
c.on_disconnect = lambda cl, u, *a: log("MONITOR desconectado del broker")
c.on_message = lambda cl, u, m: log(f"MQTT {m.topic} {m.payload.decode(errors='replace')}{' (retain)' if m.retain else ''}")
c.reconnect_delay_set(1, 2)
c.connect_async("127.0.0.1", 1883, 10)
c.loop_start()
last = None
while True:
    now = counts()
    if now != last:
        log(f"DB {now}")
        last = now
    time.sleep(1)
