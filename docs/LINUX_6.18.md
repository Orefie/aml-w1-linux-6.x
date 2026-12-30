# W1 Wi-Fi on Linux 6.18

This branch is the W1 Wi-Fi driver of `master` ported to Linux 6.18, plus fixes, one commit each. It no longer builds on 5.15.

## State

- Every commit builds against Linux 6.18 (arm64, GCC 14).
- On one box since 2026-12-29 (WPA2, plus three read-only module parameters of ours):
  - Suspend: all of 13 short suspends, over three close builds, ended by a magic packet, 9 of them right after a forced chip restart, 2 after a switch from AP to client mode. An earlier build of the same day: 30 out of 30.
  - Throughput on 5 GHz, 80 MHz: 182 to 195 Mbit/s sent, 186 to 196 received.
  - Access point: used with a phone on 2.4 GHz, WPA2.
  - Bluetooth audio on 5 GHz: no packet lost in 3 runs of 15 s, Wi-Fi idle, sending and receiving at full speed; then 2 packets in 8 minutes of normal use. On 2.4 GHz, channel 1, AP at -46 dBm, phone 4 m away: no packet lost while receiving at full speed, during a scan, after a chip restart or after a reconnection.
- The last fixes (scan, TX power) came after these tests. With them: 6 short suspends on 5 GHz, over two builds, all ended by a magic packet, and the 2.4 GHz figures above. Not tested again with them: access point mode, full throughput on 5 GHz.
- Not tested yet with this version: WPA3, suspends of several hours, `restart a chip whose frames all fail` on a real failure (simulated only).
- Figures: those of the older fixes, up to `b96343f`, come from an earlier 6.18 tree of ours with debug code, where the receive level (`follow the AP signal level on 2.4 GHz`) was polled instead of updated from beacons. The later ones come from this driver, some with extra test parameters.
- Hardware used: Tanix W2 (S905W2, W155S1), WPA2 and WPA3, 2.4 and 5 GHz.
- The wake-on-WLAN tests used a firmware we modified: a longer wake pulse on the host GPIO, a wake-up on group rekey, and DTIM listening. That firmware is not included, but [W1_WOWLAN_FIRMWARE.md](W1_WOWLAN_FIRMWARE.md) explains how to build it. The original firmware does not wake the host on a magic packet.

## Fixes

What was wrong, what the commit does, and how we know. "Code reading" means that no failure was seen. "Upstream" is the pull request to [sotux/aml_bt_modern](https://github.com/sotux/aml_bt_modern/pulls?q=is%3Apr).

### Stability

| Problem | Fix | Evidence | Commit | Upstream |
|---|---|---|---|---|
| Kernel crash on a disconnect: frames freed while the TX worker or the chip still used them | lock, and keep the slots of frames the chip owns | 28 disconnects, no fault | [`7f7375a`](https://github.com/Orefie/aml-w1-linux-6.x/commit/7f7375a), [`4f0e672`](https://github.com/Orefie/aml-w1-linux-6.x/commit/4f0e672) | #4 |
| Kernel warning when an aggregation session is stopped with the chip stopped | report success | 60 disconnects, no warning | [`b96343f`](https://github.com/Orefie/aml-w1-linux-6.x/commit/b96343f) |  |
| Chip that stops answering: the interface stays up, nothing passes | detect it and restart the chip | forced and real cases | [`a80f203`](https://github.com/Orefie/aml-w1-linux-6.x/commit/a80f203) |  |
| A second chip restart in a row failed | power the Wi-Fi part off first | 16 restarts out of 16 | [`23822f1`](https://github.com/Orefie/aml-w1-linux-6.x/commit/23822f1) |  |
| Every frame fails and nothing happens | restart the chip if the AP is still heard | simulated failure only | [`ebc5cdd`](https://github.com/Orefie/aml-w1-linux-6.x/commit/ebc5cdd) |  |
| Chip left running after `rmmod`: the next load could fail | power it off | 1 failed load out of 11, then 0 out of 70 | [`553d1c8`](https://github.com/Orefie/aml-w1-linux-6.x/commit/553d1c8) |  |
| A mute chip blocks power-off and reboot | give up after 3 s | tested on hardware | [`a9bf501`](https://github.com/Orefie/aml-w1-linux-6.x/commit/a9bf501) |  |
| The driver still talks to the chip while it is powered off | stop the driver first | tested on hardware | [`f43d260`](https://github.com/Orefie/aml-w1-linux-6.x/commit/f43d260) |  |
| Data of a failed SDIO read used as if it were good | check, and retry up to 3 times | tested on hardware | [`e3c8f32`](https://github.com/Orefie/aml-w1-linux-6.x/commit/e3c8f32) |  |
| RX buffers may come from vmalloc, but are used for DMA | `kmalloc` | code reading | [`4e82fa8`](https://github.com/Orefie/aml-w1-linux-6.x/commit/4e82fa8) | #4 |
| Dropped frames are not reported to mac80211 | report them | code reading | [`c846365`](https://github.com/Orefie/aml-w1-linux-6.x/commit/c846365) |  |

### Sending and receiving

| Problem | Fix | Evidence | Commit | Upstream |
|---|---|---|---|---|
| Two calibrations in a row during a scan: most frames lost, then a mute chip | load the saved calibration | 192 Mbit/s with scans under load, no silence | [`c3b6da5`](https://github.com/Orefie/aml-w1-linux-6.x/commit/c3b6da5) |  |
| Aggregates longer than the 5.484 ms allowed: lost, and one chip hang | limit the air time, with the right bandwidth | 49 % and 69 % lost at MCS 1 and 0, then 0 %; 100 connections, no hang | [`7d213ca`](https://github.com/Orefie/aml-w1-linux-6.x/commit/7d213ca), [`0b5cd41`](https://github.com/Orefie/aml-w1-linux-6.x/commit/0b5cd41) |  |
| A single long A-MSDU is still too long at the slowest rates | use a faster rate for it | 6 to 42 per run, then 0 | [`6378c0b`](https://github.com/Orefie/aml-w1-linux-6.x/commit/6378c0b) |  |
| No slower rate to fall back on; tries counted on the wrong rate | add one, and report each rate used | 92 % and 96 % lost, then 0.2 % at most | [`4bd36fd`](https://github.com/Orefie/aml-w1-linux-6.x/commit/4bd36fd) |  |
| TX error event ignored, the transmitter stays locked | answer at once | 260 to 299 events per run, no silence | [`06a67f3`](https://github.com/Orefie/aml-w1-linux-6.x/commit/06a67f3) |  |
| Channel changed with frames still queued | wait for them in `flush` | 973 and 1313 failed frames, then 111 and 133 | [`99ef85f`](https://github.com/Orefie/aml-w1-linux-6.x/commit/99ef85f) | #4 |
| 2.4 GHz reception swamped by Bluetooth | follow the AP signal level | 0.1 to 5.6 MB/s | [`897ef0a`](https://github.com/Orefie/aml-w1-linux-6.x/commit/897ef0a) | #4 |
| Reception collapses during a scan, 2.4 GHz with Bluetooth audio | full sensitivity on the other channels only | 0 to 21 Mbit/s, then 29 to 38 | [`c05b7e7`](https://github.com/Orefie/aml-w1-linux-6.x/commit/c05b7e7) |  |
| Bluetooth audio broken up on 2.4 GHz while receiving: our own TX power, probably the block acks, covers the phone | power table values halved when the AP is near | 90 to 121 packets lost out of about 500, then 0 (channel 1); 195 to 229, then 0 (channel 6) | [`226f889`](https://github.com/Orefie/aml-w1-linux-6.x/commit/226f889), [`7d4494e`](https://github.com/Orefie/aml-w1-linux-6.x/commit/7d4494e) |  |
| Frames dropped after 0.3 s | 1 s, as the vendor driver | no measured gain, no loss | [`1b40431`](https://github.com/Orefie/aml-w1-linux-6.x/commit/1b40431) |  |

### Security and connection

| Problem | Fix | Evidence | Commit | Upstream |
|---|---|---|---|---|
| Link lost at the second group rekey | keep the active group key | 3 drops out of 3, then 4 rekeys without a drop | [`af510bb`](https://github.com/Orefie/aml-w1-linux-6.x/commit/af510bb) | #2, merged |
| WPA3/PMF: no key in the chip, so no wake-up | give it the data keys | tested on hardware | [`e7baee0`](https://github.com/Orefie/aml-w1-linux-6.x/commit/e7baee0) |  |
| Replayed frames are not checked | let mac80211 check the packet number | tested on hardware, except a real replay | [`e23ae94`](https://github.com/Orefie/aml-w1-linux-6.x/commit/e23ae94) |  |
| Packet number restarted from 0 with the same key during suspend | hand our number over | tested on hardware | [`1a6d043`](https://github.com/Orefie/aml-w1-linux-6.x/commit/1a6d043) |  |
| After access point mode, the key is refused by the chip | set the chip up again | 0 out of 2, then 5 out of 5 | [`eefa25e`](https://github.com/Orefie/aml-w1-linux-6.x/commit/eefa25e) |  |

### Suspend and wake-up

| Problem | Fix | Evidence | Commit | Upstream |
|---|---|---|---|---|
| No traffic after a real suspend | read the pointers from the right word | traffic resumes | [`b9ea454`](https://github.com/Orefie/aml-w1-linux-6.x/commit/b9ea454) | #4 |
| Unicast magic packet missed when the AID is not 1 | give the real AID | 0 out of 3, then 3 out of 3 | [`4694e1f`](https://github.com/Orefie/aml-w1-linux-6.x/commit/4694e1f) | #3, merged |
| Broadcast magic packet never received; Bluetooth audio cut by the first fix | keep-alive frames, and fixed radio sharing | 0 out of 34, then none missed; 46 % of audio lost, then 0 | [`e23d4a5`](https://github.com/Orefie/aml-w1-linux-6.x/commit/e23d4a5) |  |
| No wake-up after a chip restart | put the wake pin back | 0 out of 8, then 9 out of 9 | [`bcbb18b`](https://github.com/Orefie/aml-w1-linux-6.x/commit/bcbb18b) |  |
| Dead receive path after resume; host waking up by itself | send the beacon interval, alarm off | dead 12 times out of 60, then 1 out of 20; woke up 20 out of 20, then 0 out of 20 | [`dc30e38`](https://github.com/Orefie/aml-w1-linux-6.x/commit/dc30e38) |  |
| RX position read too late on resume | same order as the vendor driver | 4 out of 4, reason not understood | [`dce50a1`](https://github.com/Orefie/aml-w1-linux-6.x/commit/dce50a1) |  |
| Reading a sleeping chip freezes it | leave it alone | tested on hardware | [`bd4e0d2`](https://github.com/Orefie/aml-w1-linux-6.x/commit/bd4e0d2) |  |
| Suspend refused: the suspend settings stay | restore them | code reading | [`aea8ab5`](https://github.com/Orefie/aml-w1-linux-6.x/commit/aea8ab5) |  |

### Platform

| Problem | Fix | Evidence | Commit | Upstream |
|---|---|---|---|---|
| Written for Linux 5.15 | ported to 6.18 | builds, in use | [`c037017`](https://github.com/Orefie/aml-w1-linux-6.x/commit/c037017) |  |
| Wi-Fi interrupt given by the vendor kernel only | read it from the device tree | in use | [`d1447c0`](https://github.com/Orefie/aml-w1-linux-6.x/commit/d1447c0) |  |
| Chip frozen in deep sleep when its 32 kHz clock comes from a PLL | optional module: use the crystal | 32768.7 Hz, 4 wake-ups out of 4 | [`031a1d1`](https://github.com/Orefie/aml-w1-linux-6.x/commit/031a1d1) |  |

## Bluetooth

Bluetooth works on our box with Linux 6.18, together with this Wi-Fi driver, but **not with the Bluetooth modules of this repository**. We use:

- `hci_uart` with `hci_aml`, both part of the Linux kernel;
- `sdio_bt`, the small module of the vendor driver that powers the Bluetooth side of the chip. It is in `wifi/w1/bt`, with one fix of ours: it tells the firmware that the host is awake again after a suspend. License: the module declares itself GPL, but its files, by Amlogic, carry no license header. The Khadas copy of this driver refers to a `LICENSE` file that is not published with it. We added no header in Amlogic's place.

Bluetooth firmware (`aml/w1_bt_fw_uart.bin`), unmodified for the tests above. Since 2026-12-30 we also try a patched `5a.30` that sleeps while the host is suspended: see [W1_BT_FIRMWARE.md](W1_BT_FIRMWARE.md). The version is the one the kernel prints as `fw_version: date =`:

| Version | Released | SHA-256 | Where |
|---|---|---|---|
| `5a.30` | 2025-11-19 | `07e04ab5…` | on the box used for the tests above. Not in this repository, published by [Khadas](https://github.com/khadas) |
| `52.26` | August 2025 | `21ceb1b3…` | `firmware/w1_bt_fw_uart.bin` of this repository, used before |

The Bluetooth modules of this repository (`core/`, `transport/`, `platform/`) are unchanged. They were written for Linux 5.15, and we have neither built nor tested them on 6.18.

## Known problems

- In one suspend of several hours the AP dropped the station for inactivity after 40 minutes, despite the keep-alive frames.
- The receive path was sometimes dead after resume. Not seen since the keep-alive commit, but the cause is not known.
- The chip used to stop answering under heavy sending. Three causes were found and fixed: a calibration run twice during a scan, aggregates that last too long, and a TX error event that was ignored. One more case was seen since, in 97 loads of the driver: no TX completion 7 s after a load, while connecting. The watchdog restarted the chip in 1 s. Cause not known.
- Bluetooth audio on 2.4 GHz while receiving at full speed: no loss any more in our tests, on channels 1 and 6, with a phone 4 m away and the AP at -46 and -58 dBm. The power goes down when the AP is received at -65 dBm or more, and back up at -72. With a weaker AP the chip keeps its full power, so the audio may still break up; not tested between -60 and -72 dBm. The module parameter `tx_power_near` scales the 2.4 GHz power table, in percent (default 50, 100 to turn this off); this may not be the exact radiated power. It costs some speed: 40 to 42 Mbit/s received instead of 45 to 46 on channel 1, 36 to 39 sent instead of 39 to 44 on channel 6.
- `aml_sdio` cannot be unloaded.

## Credits

- [sotux/aml_bt_modern](https://github.com/sotux/aml_bt_modern): the mac80211 driver this is based on
- [unifreq/linux-6.18.y](https://github.com/unifreq/linux-6.18.y): `wifi/w1/bt`, added there by w2xg2022
- [AmakerGame/w1-aml-6.18](https://github.com/AmakerGame/w1-aml-6.18): `wifi/w1/vmac/wifi_dt.c`
- [CoreELEC/w1-aml](https://github.com/CoreELEC/w1-aml): vendor driver used as reference
- [Khadas](https://github.com/khadas), who publish the Amlogic drivers and firmware with their history. We used them a lot:
  - [W1 Wi-Fi driver](https://github.com/khadas/android_common_driver_modules_wifi_bt_wifi_amlogic_w1_wifi): the power-off sequence before a chip restart, the order of the reads on resume, and the history of the Wi-Fi firmware
  - [Bluetooth SDIO driver](https://github.com/khadas/android_common_driver_modules_wifi_bt_bt_amlogic_sdio_driver_bt): how the Bluetooth side is told that the host is awake again
  - the `5a.30` Bluetooth firmware
