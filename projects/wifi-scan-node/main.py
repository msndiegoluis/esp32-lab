"""wifi-scan-node — scanner de redes WiFi com API JSON.

Sobre um socket HTTP simples serve:
  /            página HTML com as redes detectadas (auto-refresh)
  /scan        força um novo scan e devolve JSON com as redes
  /status      JSON com uptime, heap, IP, RSSI e contagem de scans

Um thread em background repete o scan a cada SCAN_INTERVAL_S e mantém o
resultado mais recente (ordenado por sinal, com o SSID deduplicado pelo
BSSID mais forte). Sem dependências além do MicroPython base.
"""
import _thread
import gc
import json
import network
import socket
import time

from config import SSID, PSK, HTTP_PORT, SCAN_INTERVAL_S

wlan = network.WLAN(network.STA_IF)

# Mapa best-effort do código de segurança devolvido por wlan.scan().
SEC_MAP = {
    0: "open",
    1: "WEP",
    2: "WPA-PSK",
    3: "WPA2-PSK",
    4: "WPA/WPA2",
    5: "WPA2/WPA3",
    6: "WPA3",
}

_last = {"nets": [], "at_ms": 0, "count": 0}
_scan_lock = _thread.allocate_lock()   # wlan.scan() não é seguro em paralelo


def connect_wifi():
    wlan.active(True)
    if wlan.isconnected():
        return wlan.ifconfig()
    wlan.connect(SSID, PSK)
    deadline = time.ticks_ms() + 15000
    while not wlan.isconnected() and time.ticks_ms() < deadline:
        time.sleep_ms(250)
    return wlan.ifconfig() if wlan.isconnected() else None


def do_scan():
    with _scan_lock:
        raw = []
        for _ in range(3):            # scan a vazio costuma ser colisão/timing
            raw = wlan.scan()
            if raw:
                break
            time.sleep_ms(300)
        if not raw:
            return None               # mantém o resultado anterior
        best = {}
    for ssid, bssid, channel, rssi, security, hidden in raw:
        name = ssid.decode("utf-8", "replace")
        if not name:
            name = "<oculto:%s>" % bssid.hex()[-4:]
        key = name
        prev = best.get(key)
        if prev is None or rssi > prev["rssi"]:
            best[key] = {
                "ssid": name,
                "bssid": bssid.hex(),
                "channel": channel,
                "rssi": rssi,
                "security": SEC_MAP.get(security, "sec=%d" % security),
                "hidden": bool(hidden),
            }
    nets = sorted(best.values(), key=lambda n: -n["rssi"])
    _last["nets"] = nets
    _last["at_ms"] = time.ticks_ms()
    _last["count"] += 1
    return nets


def status():
    ifconfig = wlan.ifconfig() if wlan.isconnected() else ("-",) * 4
    age_s = None
    if _last["at_ms"]:
        age_s = time.ticks_diff(time.ticks_ms(), _last["at_ms"]) // 1000
    return {
        "uptime_s": time.ticks_ms() // 1000,
        "heap_free": gc.mem_free(),
        "ip": ifconfig[0],
        "rssi": wlan.status("rssi") if wlan.isconnected() else None,
        "scans": _last["count"],
        "last_scan_age_s": age_s,
        "networks": len(_last["nets"]),
    }


def scan_json():
    nets = do_scan()
    if nets is None:            # scan falhou 3x — devolve o cache
        nets = _last["nets"]
    return "application/json", json.dumps({
        "scanned_at": _last["at_ms"],
        "count": len(nets),
        "networks": nets,
    })


PAGE = """<!doctype html><meta charset=utf8><title>wifi-scan-node</title>
<meta http-equiv=refresh content=10>
<body style="font-family:monospace;padding:2em">
<h1>wifi-scan-node</h1>
<p>{status} · <a href=/scan>scan agora</a> · <a href=/status>JSON</a></p>
<table border=1 cellpadding=4>
<tr><th>SSID</th><th>RSSI</th><th>Canal</th><th>Segurança</th><th>BSSID</th></tr>
{rows}
</table>
</body>"""


def render(path):
    if path == "/status":
        return "application/json", json.dumps(status())
    if path == "/scan":
        return scan_json()
    rows = "\n".join(
        "<tr><td>%s</td><td>%d</td><td>%d</td><td>%s</td><td>%s</td></tr>"
        % (n["ssid"], n["rssi"], n["channel"], n["security"], n["bssid"])
        for n in _last["nets"]
    )
    return "text/html", PAGE.format(
        status=json.dumps(status()), rows=rows or "<tr><td colspan=5>sem dados ainda</td></tr>")


def serve(conn):
    conn.settimeout(0.5)
    try:
        req = conn.recv(512).decode()
    except OSError:
        req = ""
    path = "/"
    head = req.split("\r\n")
    if head and " " in head[0]:
        path = head[0].split(" ")[1]
    ctype, body = render(path)
    payload = body.encode()
    conn.send("HTTP/1.0 200 OK\r\nContent-Type: %s\r\n"
              "Content-Length: %d\r\n\r\n" % (ctype, len(payload)))
    conn.send(payload)
    conn.close()


def scanner():
    while True:
        try:
            do_scan()
        except OSError:
            pass
        time.sleep(SCAN_INTERVAL_S)


def main():
    ifconfig = connect_wifi()
    print("wifi:", ifconfig, "rssi:", wlan.status("rssi"))
    do_scan()  # primeiro scan antes de aceitar pedidos
    _thread.start_new_thread(scanner, ())
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", HTTP_PORT))
    srv.listen(4)
    print("a ouvir em", HTTP_PORT, "— Ctrl-C para sair")
    while True:
        conn, _ = srv.accept()
        serve(conn)


if __name__ == "__main__":
    main()