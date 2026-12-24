"""ha-status-node — nó de estado para home automation.

Sobre um socket HTTP simples serve:
  /            página HTML com o estado (auto-refresh)
  /status      JSON com uptime, heap, IP, RSSI, LED e leitura ADC
  /led/on|off  controla o LED de heartbeat

O LED de heartbeat pisca num thread para mostrar que o nó está vivo.
Sem dependências além do MicroPython base.
"""
import _thread
import gc
import json
import machine
import network
import socket
import time

from config import SSID, PSK, LED_PIN, SENSOR_PIN, HTTP_PORT, HEARTBEAT_S

led = machine.Pin(LED_PIN, machine.Pin.OUT)
adc_pin = machine.ADC(machine.Pin(SENSOR_PIN))
wlan = network.WLAN(network.STA_IF)


def connect_wifi():
    wlan.active(True)
    if wlan.isconnected():
        return wlan.ifconfig()
    wlan.connect(SSID, PSK)
    deadline = time.ticks_ms() + 15000
    while not wlan.isconnected() and time.ticks_ms() < deadline:
        time.sleep_ms(250)
    return wlan.ifconfig() if wlan.isconnected() else None


def status():
    ifinfo = wlan.ifconfig() if wlan.isconnected() else ("-",) * 4
    rssi = wlan.status("rssi") if wlan.isconnected() else None
    return {
        "uptime_s": time.ticks_ms() // 1000,
        "heap_free": gc.mem_free(),
        "ip": ifinfo[0],
        "rssi": rssi,
        "led": led.value(),
        "adc_raw": adc_pin.read(),
    }


PAGE = """<!doctype html><meta charset=utf8><title>ha-status-node</title>
<meta http-equiv=refresh content=5>
<body style="font-family:monospace;padding:2em">
<h1>ha-status-node</h1>
<pre>{body}</pre>
<p><a href=/led/toggle>toggle LED</a> · <a href=/status>JSON</a></p>
</body>"""


def render(path):
    if path == "/status":
        return "application/json", json.dumps(status())
    if path.startswith("/led/"):
        state = path[5:]
        if state == "on":
            led.on()
        elif state == "off":
            led.off()
        else:
            led.value(not led.value())
        return "text/plain", "led=%d" % led.value()
    return "text/html", PAGE.format(body=json.dumps(status(), indent=1))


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


def heartbeat():
    while True:
        led.value(not led.value())
        time.sleep(HEARTBEAT_S)


def main():
    ifconfig = connect_wifi()
    print("wifi:", ifconfig, "rssi:", wlan.status("rssi"))
    _thread.start_new_thread(heartbeat, ())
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