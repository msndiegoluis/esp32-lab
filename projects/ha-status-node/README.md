# ha-status-node

Nó de estado em MicroPython: servidor HTTP mínimo com uptime, heap livre,
IP/RSSI do WiFi, leitura ADC e LED de heartbeat em thread separada.

## Endpoints

| Rota | Retorna |
|------|---------|
| `/` | página HTML com o estado (auto-refresh 5 s) |
| `/status` | JSON `{uptime_s, heap_free, ip, rssi, led, adc_raw}` |
| `/led/on`, `/led/off`, `/led/toggle` | controla o LED de heartbeat |

## Deploy

```bash
cp config.example.py config.py   # preenche SSID/PSK e pinos
./tools/deploy-node.sh /dev/ttyACM0
./tools/deploy-node.sh /dev/ttyACM1
```

Depois do reset o nó arranca sozinho (o `main.py` corre no boot) e fica à
escuta na porta 80:

```bash
curl http://<ip-da-placa>/status
```

## Notas

- `config.py` está no `.gitignore` (guarda a palavra-passe do WiFi).
- O LED de heartbeat pisca `HEARTBEAT_S` segundos por estado: se parar,
  o nó morreu — é o primeiro sinal de vida.
- `SENSOR_PIN` flutua se não houver sensor ligado; serves só para ver o
  ADC a trabalhar.