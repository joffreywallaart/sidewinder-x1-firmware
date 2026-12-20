#!/usr/bin/env python3
"""Talk to Marlin at 250000 baud over USB.

pyserial 3.5 on this Python/kernel cannot set 250000 baud itself, so the port
is opened at 115200 and switched to 250000 with the Linux TCSETS2 ioctl.

Usage:
  gcode.py PORT CMD [CMD ...]   send each command, wait for 'ok', print replies
  gcode.py PORT                 interactive: type G-code lines, Ctrl-C to quit

Opening the port resets the board; the script waits for Marlin to boot.
"""
import array
import fcntl
import sys
import termios
import threading
import time

import serial

TCGETS2, TCSETS2, BOTHER = 0x802C542A, 0x402C542B, 0o010000


def open_marlin(port, baud=250000):
    s = serial.Serial(port, 115200, timeout=0.5)
    buf = array.array('i', [0] * 64)
    fcntl.ioctl(s.fd, TCGETS2, buf)
    buf[2] &= ~termios.CBAUD
    buf[2] |= BOTHER
    buf[9] = buf[10] = baud
    fcntl.ioctl(s.fd, TCSETS2, buf)
    time.sleep(4)  # board resets on open; let Marlin boot
    return s


def batch(s, cmds):
    print(s.read(s.in_waiting or 1).decode(errors='replace'), end='')
    for c in cmds:
        s.write((c + '\n').encode())
        print(f'>>> {c}', flush=True)
        deadline = time.time() + 180
        while time.time() < deadline:
            line = s.readline().decode(errors='replace')
            if not line:
                continue
            print(line, end='', flush=True)
            if line.startswith('ok'):
                break
        else:
            print('!!! no ok within 180 s')


def interactive(s):
    def reader():
        while True:
            data = s.read(s.in_waiting or 1)
            if data:
                sys.stdout.write(data.decode(errors='replace'))
                sys.stdout.flush()
    threading.Thread(target=reader, daemon=True).start()
    print('Connected. Type G-code and press Enter. Ctrl-C to quit.')
    try:
        for line in sys.stdin:
            s.write((line.strip() + '\n').encode())
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    ser = open_marlin(sys.argv[1])
    if len(sys.argv) > 2:
        batch(ser, sys.argv[2:])
    else:
        interactive(ser)
    ser.close()
