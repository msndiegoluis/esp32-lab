#!/usr/bin/env python3
"""repl.py — fala com o REPL MicroPython em modo normal (linha a linha).

O mpremote usa o raw REPL, que numa das placas (ttyACM1) aceita o ctrl-A
mas não avalia comandos. Este script usa o REPL normal, que funciona nas
duas placas, e serve para:

  repl.py /dev/ttyACM0 exec 'print(1+1)'
  repl.py /dev/ttyACM0 cp main.py :main.py     # grava ficheiro em base64
  repl.py /dev/ttyACM0 run :main.py            # executa o que está gravado
"""
import base64
import sys
import time

import serial

BAUD = 115200
CHUNK = 400          # bytes por linha base64 (linha de REPL até ~600 chars)


def open_repl(port, interrupt=False):
    s = serial.Serial(port, BAUD, timeout=0.3)
    s.dtr, s.rts = False, True     # pulso de reset como no probe_serial
    time.sleep(0.1)
    s.rts = False
    time.sleep(1.5)
    s.read(4096)                   # limpa o banner de boot
    if interrupt:
        s.write(b"\x03")           # corta um main() que já corre (boot)
        time.sleep(0.3)
        s.read(4096)
    return s


def send(s, line, wait=0.35):
    s.write(line.encode() + b"\r")
    time.sleep(wait)
    out = b""
    end = time.time() + 1.0
    while time.time() < end:
        out += s.read(4096)
        if out.count(b">>> ") and time.time() > end - 0.9:
            break
    return out.decode(errors="replace")


def cp(s, local, remote):
    data = open(local, "rb").read()
    remote = remote.lstrip(":")   # o ":" é convenção do mpremote; open() não o quer
    send(s, "import ubinascii")
    send(s, "f = open(%r, 'w')" % remote)
    for i in range(0, len(data), CHUNK):
        b64 = base64.b64encode(data[i:i + CHUNK]).decode()
        send(s, "f.write(ubinascii.a2b_base64(%r))" % b64, wait=0.12)
    send(s, "f.close()")
    send(s, "print('gravado', len(open(%r).read()))" % remote, wait=0.6)


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        print(__doc__)
        return
    port, cmd = args[0], args[1]
    s = open_repl(port, interrupt=(cmd != "reset"))
    try:
        if cmd == "exec":
            print(send(s, args[2]).strip())
        elif cmd == "reset":
            pass          # open_repl() já fez o pulso de reset acima
        elif cmd == "cp":
            cp(s, args[2], args[3])
        elif cmd == "run":
            # o REPL corre em __main__, por isso exec() arranca o node
            print(send(s, "exec(open(%r).read())" % args[2], wait=3).strip())
    finally:
        s.close()


if __name__ == "__main__":
    main()