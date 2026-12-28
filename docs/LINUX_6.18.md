# W1 Wi-Fi on Linux 6.18

This branch is the W1 Wi-Fi driver of `master` ported to Linux 6.18, plus fixes, one commit each. It no longer builds on 5.15.

## State

- Every commit builds against Linux 6.18 (arm64, GCC 14).
- First run of this version on hardware (2026-12-28, one box, WPA2; plus three read-only module parameters of ours). On 5 GHz: 4 short suspends out of 4 ended by a magic packet, 6 forced chip restarts out of 6, 29 disconnects under load without a kernel error. Bluetooth audio: no packet lost on 5 GHz in 45 s; on 2.4 GHz under full Wi-Fi load, one burst of 48 lost packets in 6 runs, not explained.
- Not tested yet with this version: WPA3, suspends of several hours.
- The figures in the commit messages come from our own 6.18 tree, which carries the same fixes plus debug code. One difference: there, the receive level (`follow the AP signal level on 2.4 GHz`) is polled instead of updated from beacons.
- Hardware used: Tanix TX3 (S905W2, W155S1), WPA2 and WPA3, 2.4 and 5 GHz.
- The wake-on-WLAN tests used a firmware we modified: a longer wake pulse on the host GPIO, a wake-up on group rekey, and DTIM listening. That firmware is not included, but [W1_WOWLAN_FIRMWARE.md](W1_WOWLAN_FIRMWARE.md) explains how to build it. The original firmware does not wake the host on a magic packet.

## Bluetooth

Bluetooth works on our box with Linux 6.18, together with this Wi-Fi driver, but **not with the Bluetooth modules of this repository**. We use:

- `hci_uart` with `hci_aml`, both part of the Linux kernel;
- `sdio_bt`, the small module of the vendor driver that powers the Bluetooth side of the chip.

Bluetooth firmware (`aml/w1_bt_fw_uart.bin`), unmodified. The version is the one the kernel prints as `fw_version: date =`:

| Version | Released | SHA-256 | Where |
|---|---|---|---|
| `5a.30` | 2025-11-19 | `07e04ab5…` | on the box used for the tests above. Not in this repository, published by [Khadas](https://github.com/khadas) |
| `52.26` | August 2025 | `21ceb1b3…` | `firmware/w1_bt_fw_uart.bin` of this repository, used before |

The Bluetooth modules of this repository (`core/`, `transport/`, `platform/`) are unchanged. They were written for Linux 5.15, and we have neither built nor tested them on 6.18.

## Known problems

- In one suspend of several hours the AP dropped the station for inactivity after 40 minutes, despite the keep-alive frames.
- The receive path was sometimes dead after resume. Not seen since the keep-alive commit, but the cause is not known.
- The chip sometimes stops answering when it is disconnected from a 5 GHz AP while sending at full speed: the next authentications time out. When left alone, the watchdog restarted the chip and the box reconnected by itself. Seen in 2 of 4 runs of a stress test (forced restarts and repeated disconnects under load), with and without the two last fixes. Cause not known.
- `aml_sdio` cannot be unloaded.

## Credits

- [sotux/aml_bt_modern](https://github.com/sotux/aml_bt_modern): the mac80211 driver this is based on
- [AmakerGame/w1-aml-6.18](https://github.com/AmakerGame/w1-aml-6.18): `wifi/w1/vmac/wifi_dt.c`
- [CoreELEC/w1-aml](https://github.com/CoreELEC/w1-aml): vendor driver used as reference
- [Khadas](https://github.com/khadas), who publish the Amlogic drivers and firmware with their history. We used them a lot:
  - [W1 Wi-Fi driver](https://github.com/khadas/android_common_driver_modules_wifi_bt_wifi_amlogic_w1_wifi): the power-off sequence before a chip restart, the order of the reads on resume, and the history of the Wi-Fi firmware
  - [Bluetooth SDIO driver](https://github.com/khadas/android_common_driver_modules_wifi_bt_bt_amlogic_sdio_driver_bt): how the Bluetooth side is told that the host is awake again
  - the `5a.30` Bluetooth firmware
