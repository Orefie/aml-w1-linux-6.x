#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (C) 2026 Orefie
"""Patch the W1 Wi-Fi firmware so that a magic packet wakes the host.

    w1_wowlan_fw.py firmware/w1_wifi_fw.bin w1_wifi_fw-wowlan.bin

Read docs/W1_WOWLAN_FIRMWARE.md first. Only the exact firmware below is
accepted, and the result is checked before it is written.
"""
import hashlib
import struct
import sys

ORIGINAL = "e4b91282a4a72b47ddd7daa1cea6051e7ba4144dc97b38f874ded421ac8b3b4d"
PATCHED = "39cee31043bcfeeca6e113d90803da946e114cbe457bdddb7cdb959bb7d119ef"

# Function table entries: file offset, original address, new address
TABLE = [
    (0x18020, 0xD08A4C, 0xD08920),  # frame filter used while asleep
    (0x18278, 0x1018DC, 0xD08870),  # beacon interval command, DTIM aware version
]

# Room of two mDNS service names, now unused: our counters
CLEARED = (0x2E83C, 45)

# RISC-V code: file offset, instructions (chip address in the comments)
CODE = [
    # Drive the wake line gpioA18: low if a0 is 0, high otherwise
    (0x30800, """
        b7778000  # d08800: lui a5, 0x807
        03a7c784  # d08804: lw a4, -0x7b4(a5)
        0507      # d08808: c.addi a4, 1
        23a6e784  # d0880a: sw a4, -0x7b4(a5)
        b707f000  # d0880e: lui a5, 0xf00
        b7060400  # d08812: lui a3, 0x40
        9857      # d08816: c.lw a4, 0x28(a5)
        558f      # d08818: c.or a4, a3
        11e1      # d0881a: c.bnez a0, 4
        358f      # d0881c: c.xor a4, a3
        98d7      # d0881e: c.sw a4, 0x28(a5)
        8280      # d08820: c.jr ra
    """),
    # Make gpioA18 a GPIO output, high
    (0x30822, """
        b707f000  # d08822: lui a5, 0xf00
        b7060400  # d08826: lui a3, 0x40
        13c6f6ff  # d0882a: not a2, a3
        9857      # d0882e: c.lw a4, 0x28(a5)
        558f      # d08830: c.or a4, a3
        98d7      # d08832: c.sw a4, 0x28(a5)
        d857      # d08834: c.lw a4, 0x2c(a5)
        718f      # d08836: c.and a4, a2
        d8d7      # d08838: c.sw a4, 0x2c(a5)
        d84b      # d0883a: c.lw a4, 0x14(a5)
        558f      # d0883c: c.or a4, a3
        d8cb      # d0883e: c.sw a4, 0x14(a5)
        d843      # d08840: c.lw a4, 4(a5)
        718f      # d08842: c.and a4, a2
        d8c3      # d08844: c.sw a4, 4(a5)
        8280      # d08846: c.jr ra
    """),
    # Give gpioA18 back to its function, then enable the usual WIFI_INT signal
    (0x30848, """
        b707f000  # d08848: lui a5, 0xf00
        b7060400  # d0884c: lui a3, 0x40
        d843      # d08850: c.lw a4, 4(a5)
        558f      # d08852: c.or a4, a3
        d8c3      # d08854: c.sw a4, 4(a5)
        d84b      # d08856: c.lw a4, 0x14(a5)
        558f      # d08858: c.or a4, a3
        358f      # d0885a: c.xor a4, a3
        d8cb      # d0885c: c.sw a4, 0x14(a5)
        d857      # d0885e: c.lw a4, 0x2c(a5)
        558f      # d08860: c.or a4, a3
        d8d7      # d08862: c.sw a4, 0x2c(a5)
        b777a000  # d08864: lui a5, 0xa07
        37070080  # d08868: lui a4, 0x80000
        f8d3      # d0886c: c.sw a4, 0x64(a5)
        8280      # d0886e: c.jr ra
    """),
    # Frame filter: 0 (wake up) for a magic packet, else go on with the original filter
    (0x30920, """
        130101ff  # d08920: addi sp, sp, -0x10
        23261100  # d08924: sw ra, 0xc(sp)
        b7778000  # d08928: lui a5, 0x807
        03a70784  # d0892c: lw a4, -0x7c0(a5)
        13071700  # d08930: addi a4, a4, 1
        23a0e784  # d08934: sw a4, -0x7c0(a5)
        03270502  # d08938: lw a4, 0x20(a0)
        23a8e784  # d0893c: sw a4, -0x7b0(a5)
        ef00c010  # d08940: jal 0x10c
        631a0500  # d08944: bnez a0, 0x14
        b7778000  # d08948: lui a5, 0x807
        03a78784  # d0894c: lw a4, -0x7b8(a5)
        13071700  # d08950: addi a4, a4, 1
        23a4e784  # d08954: sw a4, -0x7b8(a5)
        8320c100  # d08958: lw ra, 0xc(sp)
        13010101  # d0895c: addi sp, sp, 0x10
        8280      # d08960: c.jr ra
    """),
    # Frame that is neither IPv4 nor IPv6: wake up on EAPOL (0x888e)
    (0x30962, """
        b7970000  # d08962: lui a5, 9
        9387e788  # d08966: addi a5, a5, -0x772
        13050000  # d0896a: mv a0, zero
        630ff714  # d0896e: beq a4, a5, 0x15e
        6f008015  # d08972: j 0x158
    """),
    # Look for a magic packet with our MAC address in the frame
    (0x3098e, """
        b7778000  # d0898e: lui a5, 0x807
        03a74784  # d08992: lw a4, -0x7bc(a5)
        13071700  # d08996: addi a4, a4, 1
        23a2e784  # d0899a: sw a4, -0x7bc(a5)
        130101ff  # d0899e: addi sp, sp, -0x10
        93026006  # d089a2: addi t0, zero, 0x66
        63665608  # d089a6: bltu a2, t0, 0x8c
        13050502  # d089aa: addi a0, a0, 0x20
        b305c500  # d089ae: add a1, a0, a2
        9385a5f9  # d089b2: addi a1, a1, -0x66
        b7278000  # d089b6: lui a5, 0x802
        03c7d73b  # d089ba: lbu a4, 0x3bd(a5)
        13173700  # d089be: slli a4, a4, 3
        b707a000  # d089c2: lui a5, 0xa00
        b387e700  # d089c6: add a5, a5, a4
        03a7c701  # d089ca: lw a4, 0x1c(a5)
        2320e100  # d089ce: sw a4, 0(sp)
        03a70702  # d089d2: lw a4, 0x20(a5)
        2322e100  # d089d6: sw a4, 4(sp)
        93060000  # d089da: mv a3, zero
        3307d500  # d089de: add a4, a0, a3
        03470700  # d089e2: lbu a4, 0(a4)
        9307f00f  # d089e6: addi a5, zero, 0xff
        6310f704  # d089ea: bne a4, a5, 0x40
        93861600  # d089ee: addi a3, a3, 1
        93076000  # d089f2: addi a5, zero, 6
        e394f6fe  # d089f6: bne a3, a5, -0x18
        13030000  # d089fa: mv t1, zero
        3307d500  # d089fe: add a4, a0, a3
        03470700  # d08a02: lbu a4, 0(a4)
        b3076100  # d08a06: add a5, sp, t1
        83c70700  # d08a0a: lbu a5, 0(a5)
        631ef700  # d08a0e: bne a4, a5, 0x1c
        93861600  # d08a12: addi a3, a3, 1
        63825602  # d08a16: beq a3, t0, 0x24
        13031300  # d08a1a: addi t1, t1, 1
        93076000  # d08a1e: addi a5, zero, 6
        e31ef3fc  # d08a22: bne t1, a5, -0x24
        6ff05ffd  # d08a26: j -0x2c
        13051500  # d08a2a: addi a0, a0, 1
        e3f6a5fa  # d08a2e: bgeu a1, a0, -0x54
        13050000  # d08a32: mv a0, zero
        6f008000  # d08a36: j 8
        13051000  # d08a3a: addi a0, zero, 1
        13010101  # d08a3e: addi sp, sp, 0x10
        8280      # d08a42: c.jr ra
    """),
    # Send the frames that are neither IPv4 nor IPv6 to the EAPOL test
    (0x30bd4, """
        e317f7d8  # d08bd4: bne a4, a5, -0x272
    """),
    # Wake pulse: about 500 ms instead of 0.2 ms
    (0x30c2c, """
        37b50400  # d08c2c: lui a0, 0x4b
    """),
]


def code_bytes(text):
    return bytes.fromhex("".join(l.split("#")[0] for l in text.splitlines()))


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], "rb") as f:
        fw = bytearray(f.read())
    if hashlib.sha256(fw).hexdigest() != ORIGINAL:
        sys.exit("unknown firmware, nothing written")
    for offset, old, new in TABLE:
        if struct.unpack_from("<I", fw, offset)[0] != old:
            sys.exit("unexpected table entry, nothing written")
        struct.pack_into("<I", fw, offset, new)
    offset, size = CLEARED
    fw[offset:offset + size] = bytes(size)
    for offset, text in CODE:
        code = code_bytes(text)
        fw[offset:offset + len(code)] = code
    if hashlib.sha256(fw).hexdigest() != PATCHED:
        sys.exit("unexpected result, nothing written")
    with open(sys.argv[2], "xb") as f:
        f.write(fw)
    print("written:", sys.argv[2])


if __name__ == "__main__":
    main()
