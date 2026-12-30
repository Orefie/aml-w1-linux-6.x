#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Orefie
"""Patch the W1 Bluetooth firmware 5a.30 so that it sleeps while the host sleeps.

    w1_bt_fw.py w1_bt_fw_uart.bin w1_bt_fw_uart-sleep.bin

Read docs/W1_BT_FIRMWARE.md first. Only the exact firmware below is accepted,
and the result is checked before it is written.
"""
import hashlib
import struct
import sys

ORIGINAL = "07e04ab55eeacf841d8f82feff88f10e0ad6fc8f4fe4dc7234e2358f2e11b08e"
PATCHED = "1f5942d937f694ebf357bfea2c6f63aa93ff0696def059dd040c81545667adb3"

BASE = 0x100000         # 0x100000-0x13ffff is ROM: present in the file, never loaded
TABLE = 0x140E58        # pointer to the timer function, in RAM
TIMER = 0x11A272        # that function, in ROM
COPY = 0x14F000         # free RAM: our copy of it
PICK_TIMER = 0x14F100   # free RAM: original or copy
PICK_DIV = 0x14F200     # free RAM: original or fixed division
DIV = 0x1429DA          # div s0,s0,a1 in the sleep length computation


def pos(addr):
    return addr - BASE + 8


def jal(pc, to, rd=1):
    o = to - pc
    assert -(1 << 20) <= o < 1 << 20 and o % 2 == 0
    return struct.pack("<I", (o >> 20 & 1) << 31 | (o >> 1 & 0x3FF) << 21 | (o >> 11 & 1) << 20
                       | (o >> 12 & 0xFF) << 12 | rd << 7 | 0x6F)


def branch(kind, a, b, o):
    return struct.pack("<I", (o >> 12 & 1) << 31 | (o >> 5 & 0x3F) << 25 | b << 20 | a << 15
                       | kind << 12 | (o >> 1 & 0xF) << 8 | (o >> 11 & 1) << 7 | 0x63)


def c_beqz_a5(o):
    return struct.pack("<H", 6 << 13 | (o >> 8 & 1) << 12 | (o >> 3 & 3) << 10 | 7 << 7
                       | (o >> 6 & 3) << 5 | (o >> 1 & 3) << 3 | (o >> 5 & 1) << 2 | 1)


def host_asleep(reg):
    """lui reg,0xf00 ; lw reg,0x3c(reg): negative when bit 31 is set by sdio_bt."""
    return struct.pack("<II", 0xF00 << 12 | reg << 7 | 0x37,
                       0x3C << 20 | reg << 15 | 2 << 12 | reg << 7 | 0x03)


def timer_copy(fw):
    """The timer function with a period of 0x7ff (1.28 s) instead of 0x7fff (20.48 s)."""
    def rom(start, end):
        return bytes(fw[pos(start):pos(end)])
    c = rom(TIMER, 0x11A29C)
    c += c_beqz_a5(0x4A)                        # 0x11a29c, 2 bytes further
    c += jal(COPY + len(c), 0x11A8F0)           # 0x11a29e, was c.jal
    c += rom(0x11A2A0, 0x11A2A2)
    c += jal(COPY + len(c), 0x1291A6)           # 0x11a2a2
    c += rom(0x11A2A6, 0x11A2BC)
    c += bytes.fromhex("1309f07fca85")          # li s2,0x7ff ; c.mv a1,s2
    c += rom(0x11A2C2, 0x11A2E4)
    c += jal(COPY + len(c), 0x11B88A)           # 0x11a2e4
    c += rom(0x11A2E8, 0x11A2EA)
    c += branch(1, 10, 15, -0x4E)               # 0x11a2ea, 2 bytes further
    c += rom(0x11A2EE, 0x11A306)
    return c


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], "rb") as f:
        fw = bytearray(f.read())
    if hashlib.sha256(fw).hexdigest() != ORIGINAL:
        sys.exit("unknown firmware, nothing written")

    div, ret = bytes.fromhex("3344b402"), bytes.fromhex("67800000")
    divu = bytes([div[0], div[1] ^ 0x10]) + div[2:]
    new = {
        COPY: timer_copy(fw),
        # host asleep: our copy, awake: the original
        PICK_TIMER: host_asleep(15) + branch(4, 15, 0, 8)
        + jal(PICK_TIMER + 12, TIMER, 0) + jal(PICK_TIMER + 16, COPY, 0),
        # host asleep: unsigned division, awake: the original
        PICK_DIV: host_asleep(14) + branch(4, 14, 0, 12) + div + ret + divu + ret,
        TABLE: struct.pack("<I", PICK_TIMER),
        DIV: jal(DIV, PICK_DIV),
    }
    for addr, code in new.items():
        fw[pos(addr):pos(addr) + len(code)] = code

    if hashlib.sha256(fw).hexdigest() != PATCHED:
        sys.exit("unexpected result, nothing written")
    with open(sys.argv[2], "xb") as f:
        f.write(fw)
    print("written:", sys.argv[2])


if __name__ == "__main__":
    main()
