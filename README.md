# esp32-lab

ESP32 / MicroPython firmware development, flashing tools and home automation experiments.

## Hardware

- 2× ESP32 boards (ESP32-D0WD-V3, 4 MB flash) connected over USB (`/dev/ttyACM0`, `/dev/ttyACM1`)
- Boards used for MicroPython experiments, sensors and home automation prototyping
- Nota: a segunda placa re-enumerou o USB como `/dev/ttyACM2` depois de um reset;
  confirma com `ls /dev/ttyACM*` antes de fazer deploy

## Firmware

| File | Description |
|------|-------------|
| `firmware/ESP32_GENERIC-20260824-v1.29.0.bin` | MicroPython v1.29.0 generic ESP32 image |

### Flashing

Full flash (bootloader at `0x1000` — **do not flash the MicroPython image at `0x0`**, that causes a boot loop):

```bash
cd tools
./flash.sh /dev/ttyACM0
```

Or manually:

```bash
esptool.py --port /dev/ttyACM0 --baud 460800 erase_flash
esptool.py --port /dev/ttyACM0 --baud 460800 write_flash 0x1000 ../firmware/ESP32_GENERIC-20260824-v1.29.0.bin
```

## Projects

| Projecto | Descrição |
|----------|-----------|
| `projects/ha-status-node/` | nó de estado em MicroPython: servidor HTTP com uptime, heap, IP/RSSI, ADC e LED de heartbeat |

Deploy do nó:

```bash
cp projects/ha-status-node/config.example.py projects/ha-status-node/config.py
./tools/deploy-node.sh /dev/ttyACM0    # e depois a outra placa
curl http://<ip-da-placa>/status
```

## Tools

- `tools/probe_serial.py` — opens the serial REPL and prints what the board is doing (boot-loop diagnosis)
- `tools/flash.sh` — flashes MicroPython at the correct address for a given port
- `tools/repl.py` — REPL em modo normal (linha a linha): `exec`, `cp`, `reset`.
  O `mpremote` usa o raw REPL, que numa das placas aceita o ctrl-A mas não
  avalia comandos — por isso existe este script
- `tools/deploy-node.sh` — copia `ha-status-node` para uma placa e arranca-a

## Roadmap

- [x] MicroPython REPL access on both boards (via `tools/repl.py`; raw REPL
      unreliable em `ttyACM1/2`)
- [x] ha-status-node a correr nas duas placas (HTTP `/status`, `/led/*`)
- [ ] Sensor experiments (temperature/humidity)
- [ ] Home automation integration (Home Assistant / MQTT)