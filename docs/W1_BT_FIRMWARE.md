# Bluetooth firmware that sleeps during suspend (W1)

With the stock firmware, the Bluetooth processor of the chip keeps running while the host is suspended. `tools/w1_bt_fw.py` patches it so that it sleeps, but only while the host sleeps. The patched file is not distributed here, you build it from the original.

**Tested on one model only**: Tanix W2 (S905W2, W155S1), Linux 6.18. You use it at your own risk.

## What you need

- The Bluetooth firmware **`5a.30` of 2025-11-19**. It is not in this repository. Khadas publishes it: [`w1_bt_fw_uart.bin`](https://github.com/khadas/android_common_driver_modules_wifi_bt_bt_amlogic_sdio_driver_bt/blob/a8ee9c62ae2c7092b8f1be54becef89178b8443f/w1_bt_fw_uart.bin). The script refuses any other version, including `firmware/w1_bt_fw_uart.bin` of this repository.
- `sdio_bt` from `wifi/w1/bt`, with `hci_uart` and `hci_aml` of the kernel, patched for the W155S1: see [Bluetooth](LINUX_6.18.md#bluetooth). `sdio_bt` tells the firmware when the host sleeps and when it is awake again. Without it the patch does nothing.

| File | SHA-256 |
|---|---|
| original (393224 bytes) | `07e04ab55eeacf841d8f82feff88f10e0ad6fc8f4fe4dc7234e2358f2e11b08e` |
| patched, written by the script | `1f5942d937f694ebf357bfea2c6f63aa93ff0696def059dd040c81545667adb3` |

## Build and install

```sh
python3 tools/w1_bt_fw.py w1_bt_fw_uart.bin w1_bt_fw_uart-sleep.bin
cp -n /lib/firmware/aml/w1_bt_fw_uart.bin /root/w1_bt_fw_uart.bin.orig
cp w1_bt_fw_uart-sleep.bin /lib/firmware/aml/w1_bt_fw_uart.bin
reboot
```

To go back, copy the `.orig` file over the new one and reboot.

## What was wrong

Found by reading the decompiled firmware:

- The sleep length is computed with a signed division. Beyond 1.07 s it overflows and becomes negative, so the chip does not sleep. The patch uses an unsigned division.
- A timer sets a sleep of 20.48 s, during which the chip does not listen. The patch uses 1.28 s.

The code from `0x100000` to `0x13ffff` is in ROM: it is in the file, but it is not loaded, so changing it there does nothing. The patch goes through a function pointer in RAM (`0x140e58`) and unused RAM at `0x14f000`.

Both changes are active only when bit 31 of `0xf0003c` is set, which `sdio_bt` does on suspend. A first version that also slept with the host awake made phone connections fail at random. We do not know why.

## Results

- Host awake: the idle loop runs at the same rate as with the original firmware.
- Host suspended: asleep 98 % of the time, in 3 suspends of 22 s out of 3.
- Phone: 10 connections out of 10, including the first one after each resume. Audio played correctly.
- Not tested yet: a suspend of a whole night, and pairing a new phone. The power saved was not measured.
