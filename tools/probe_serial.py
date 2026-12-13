#!/usr/bin/env python3
"""Probe a serial port: toggle DTR/RTS reset lines, read boot output, try raw REPL."""
import sys, time
import serial

port = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyACM0"

ser = serial.Serial(port, 115200, timeout=0.2)

def read_for(seconds):
    end = time.time() + seconds
    buf = b""
    while time.time() < end:
        buf += ser.read(4096)
    return buf

# 1) Just read what's on the line (idle)
print("--- idle read (2s) ---")
print(read_for(2)[:800])

# 2) Pulse reset: EN via DTR, boot mode via RTS (typical CH340 wiring)
print("--- pulse reset via DTR/RTS ---")
ser.dtr = False; ser.rts = False
time.sleep(0.1)
# toggle EN (many adapters: DTR->EN through caps; try RTS reset pulse)
ser.rts = True; time.sleep(0.2); ser.rts = False
time.sleep(0.1)
ser.dtr = True; time.sleep(0.2); ser.dtr = False
out = read_for(3)
print(out[:800])

# 3) Try raw repl sequence: Ctrl-C, Ctrl-A
ser.reset_input_buffer()
ser.write(b"\x03\x02"[:1])  # Ctrl-C
ser.write(b"\x01")           # Ctrl-A
time.sleep(0.5)
out = ser.read(4096)
print("--- after Ctrl-C/Ctrl-A ---")
print(out[:400])
ser.write(b"print('HELLO_FROM_ESP32')\r\n")
time.sleep(0.5)
print(ser.read(4096)[:400])
ser.close()
