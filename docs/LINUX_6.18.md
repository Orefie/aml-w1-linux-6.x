# W1 Wi-Fi on Linux 6.18

This branch is the W1 Wi-Fi driver of `master` ported to Linux 6.18, plus fixes, one commit each. It no longer builds on 5.15. The Bluetooth modules are not ported here.

## State

- Every commit builds against Linux 6.18 (arm64, GCC 14).
- First run of this version on hardware (2026-12-28, one box, WPA2; plus three read-only module parameters of ours). On 5 GHz: 4 short suspends out of 4 ended by a magic packet, 6 forced chip restarts out of 6, 29 disconnects under load without a kernel error. Bluetooth audio: no packet lost on 5 GHz in 45 s; on 2.4 GHz under full Wi-Fi load, one burst of 48 lost packets in 6 runs, not explained.
- Not tested yet with this version: WPA3, suspends of several hours.
- The figures in the commit messages come from our own 6.18 tree, which carries the same fixes plus debug code. One difference: there, the receive level (`follow the AP signal level on 2.4 GHz`) is polled instead of updated from beacons.
- Hardware used: Tanix TX3 (S905W2, W155S1), WPA2 and WPA3, 2.4 and 5 GHz.
- The wake-on-WLAN tests used a firmware we modified: a longer wake pulse on the host GPIO, a wake-up on group rekey, and DTIM listening. That firmware is not included, but [W1_WOWLAN_FIRMWARE.md](W1_WOWLAN_FIRMWARE.md) explains how to build it. The original firmware does not wake the host on a magic packet.

## Known problems

- In one suspend of several hours the AP dropped the station for inactivity after 40 minutes, despite the keep-alive frames.
- The receive path was sometimes dead after resume. Not seen since the keep-alive commit, but the cause is not known.
- `aml_sdio` cannot be unloaded.

## Credits

- [sotux/aml_bt_modern](https://github.com/sotux/aml_bt_modern): the mac80211 driver this is based on
- [AmakerGame/w1-aml-6.18](https://github.com/AmakerGame/w1-aml-6.18): `wifi/w1/vmac/wifi_dt.c`
- [CoreELEC/w1-aml](https://github.com/CoreELEC/w1-aml): vendor driver used as reference
