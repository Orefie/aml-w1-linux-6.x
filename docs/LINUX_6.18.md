# W1 Wi-Fi on Linux 6.18

This branch is the W1 Wi-Fi driver of `master` ported to Linux 6.18, plus fixes, one commit each. It no longer builds on 5.15. The Bluetooth modules are not ported here.

## State

- Every commit builds against Linux 6.18 (arm64, GCC 14).
- **This exact version has not run on hardware yet.** The figures in the commit messages come from our own 6.18 tree, which carries the same fixes plus debug code. One difference: there, the receive level (`follow the AP signal level on 2.4 GHz`) is polled instead of updated from beacons.
- Hardware used: Tanix TX3 (S905W2, W155S1), WPA2 and WPA3, 2.4 and 5 GHz.
- The wake-on-WLAN tests used a firmware we modified: a longer wake pulse on the host GPIO, a wake-up on group rekey, and DTIM listening. That firmware is not included. With the original firmware, wake-up may not work.

## Known problems

- In one suspend of several hours the AP dropped the station for inactivity after 40 minutes, despite the keep-alive frames.
- The receive path was sometimes dead after resume. Not seen since the keep-alive commit, but the cause is not known.
- `aml_sdio` cannot be unloaded.

## Credits

- [sotux/aml_bt_modern](https://github.com/sotux/aml_bt_modern): the mac80211 driver this is based on
- [AmakerGame/w1-aml-6.18](https://github.com/AmakerGame/w1-aml-6.18): `wifi/w1/vmac/wifi_dt.c`
- [CoreELEC/w1-aml](https://github.com/CoreELEC/w1-aml): vendor driver used as reference
