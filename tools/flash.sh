#!/usr/bin/env bash
# Flash MicroPython to an ESP32 board.
# Usage: ./flash.sh /dev/ttyACM0
#
# IMPORTANT: the MicroPython image must go at 0x1000.
# Flashing it at 0x0 puts the chip in a boot loop.
set -euo pipefail

PORT="${1:-/dev/ttyACM0}"
FIRMWARE="$(dirname "$0")/../firmware/ESP32_GENERIC-20260824-v1.29.0.bin"

echo ">> Erasing flash on $PORT"
esptool.py --port "$PORT" --baud 460800 erase_flash

echo ">> Writing MicroPython at 0x1000"
esptool.py --port "$PORT" --baud 460800 write_flash 0x1000 "$FIRMWARE"

echo ">> Done. Reset the board and check the REPL:"
echo "   python3 -m serial.tools.miniterm $PORT 115200"