# esp32-lab

ESP32 / MicroPython firmware development, flashing tools and home automation experiments.

## Hardware

- 2× ESP32 boards (ESP32-D0WD-V3, 4 MB flash) connected over USB (`/dev/ttyACM0`, `/dev/ttyACM1`)
- Boards used for MicroPython experiments, sensors and home automation prototyping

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

## Tools

- `tools/probe_serial.py` — opens the serial REPL and prints what the board is doing (boot-loop diagnosis)
- `tools/flash.sh` — flashes MicroPython at the correct address for a given port

## Roadmap

- [ ] MicroPython REPL access on both boards
- [ ] Sensor experiments (temperature/humidity)
- [ ] Home automation integration (Home Assistant / MQTT)