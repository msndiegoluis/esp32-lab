# wifi-scan-node

Nó ESP32 em MicroPython que varre as redes WiFi do ambiente e as publica
por HTTP em JSON — útil para surveys de cobertura, deteção de redes novas
e como fonte de dados para Home Assistant.

## Endpoints

| Caminho | Conteúdo |
|---|---|
| `/` | Página HTML com as redes detectadas (auto-refresh a cada 10 s) |
| `/scan` | Força um scan novo e devolve JSON `{"count": N, "networks": [...]}` |
| `/status` | JSON com uptime, heap livre, IP, RSSI, nº de scans e nº de redes |

Cada rede tem `ssid`, `bssid`, `channel`, `rssi`, `security` e `hidden`.
O scan em background corre a cada `SCAN_INTERVAL_S` segundos e mantém o
resultado mais recente; o endpoint `/scan` força uma varredura imediata.

## Deploy

```bash
cp config.example.py config.py    # preenche SSID e PSK
../../tools/deploy-wifi-scan.sh /dev/ttyACM0
```

Depois disso o nó fica acessível no IP que o DHCP atribuiu (impresso no
log serial no boot, junto com o RSSI da ligação).

## Integração com Home Assistant

O `/scan` devolve JSON puro e pode ser usado num REST sensor:

```yaml
rest:
  - scan_interval: 300
    resource: http://192.168.3.x/scan
    value_template: "{{ value_json.count }}"
```

## Testado

Testado ao vivo numa placa ESP32 (MicroPython v1.29) em 25/12/2026:

```
$ curl -s http://192.168.3.32/status
{"ip": "192.168.3.32", "uptime_s": 30, "heap_free": 114464, "scans": 2,
 "rssi": -44, "networks": 9, "last_scan_age_s": 17}

$ curl -s http://192.168.3.32/scan
{"count": 10, "networks": [{"ssid": "Starlink Diego", "rssi": -43,
 "channel": 11, "security": "WPA2-PSK", ...}, ...]}
```

Saída completa em `docs/sample-output.json`. Dois `/scan` em paralelo
também devolveram redes (7 e 8) sem resultados vazios.

Bug encontrado e corrigido no teste: `wlan.scan()` chamado em paralelo
(pelo thread de background e pelo endpoint `/scan`) devolvia lista
vazia. Solução: lock `_thread.allocate_lock()` + até 3 tentativas, e
fallback para o último resultado em cache.