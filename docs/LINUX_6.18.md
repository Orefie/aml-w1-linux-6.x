# W1 Wi-Fi on Linux 6.18

This branch is the W1 Wi-Fi driver of `master` ported to Linux 6.18, plus fixes, one commit each. It no longer builds on 5.15.

## State

State on 2026-12-31. Hardware: Tanix W2 (S905W2, W155S1), one model only.

- **Build**: Linux 6.18.71, arm64, GCC 14, no error.
- **In use** on two boxes, with Linux 6.18.71 and this exact code, plus three read-only module parameters of ours.

| Test | Result | Code |
|---|---|---|
| Bluetooth audio (aptX HD) with Wi-Fi sending, then receiving at full speed, 15 s each: 5 GHz, 2.4 GHz, 2.4 GHz with the phone 4 m away | no packet lost | this one |
| Night suspend of 8 h 33 on 5 GHz | woken by a direct magic packet in 1.4 s, no chip restart | same driver, Linux 6.18.67 |
| Long suspends on 5 GHz, on two boxes: 10 h 15, 6 h 50 and 1 h 22 | Wi-Fi connected after each one, no chip restart. The 1 h 22 one was ended by a broadcast magic packet in 1.9 s, the 10 h 15 one by the remote control | this one, Linux 6.18.71 |
| Short suspends on 5 GHz, with the last three fixes | 6 out of 6 | same, over two builds |
| Short suspends, 9 of them right after a forced chip restart, 2 after access point mode | 13 out of 13 | before the last three fixes |
| Throughput on 5 GHz, 80 MHz | 182 to 195 Mbit/s sent, 186 to 196 received | before the last three fixes |
| Access point, WPA2, 2.4 GHz, with a phone | works | before the last three fixes |
| WPA3 and PMF | works | earlier version |

The last three fixes are `c05b7e7`, `226f889` and `7d4494e`, on 2.4 GHz reception and power.

**Not tested**: WPA3 with this version, wake-up on 2.4 GHz, `restart a chip whose frames all fail` on a real failure (simulated only). Wi-Fi Direct, monitor mode, WEP and TKIP come from the original driver and were never tested by us.

**About the figures in the tables below**: those of the older fixes, up to `b96343f`, come from an earlier 6.18 tree of ours with debug code, where the receive level (`follow the AP signal level on 2.4 GHz`) was polled instead of updated from beacons. The later ones come from this driver, some with extra test parameters.

### Our kernel is not a plain 6.18

The tests above were run with these changes to the kernel, except the last one, which only the newest tests had. They are not in this repository, but in the one of our box image: the last column links to each patch. Each one applies on its own to the official Linux 6.18.71, but we only built and tested them together. `0011` and `0014` are based on the work of w2xg2022 in [unifreq/linux-6.18.y](https://github.com/unifreq/linux-6.18.y), with our changes; the other three are ours.

| Part | Change | Needed? | Patch |
|---|---|---|---|
| `hci_aml` | support of the W155S1 | yes, for Bluetooth: see [Bluetooth](#bluetooth) | [`0014`](https://github.com/Orefie/lossless-sound-box-tanix-w2/blob/main/noyau/correctifs/0014-Bluetooth-hci_aml-support-the-W155S1.patch) |
| `hci_aml` | channel assessment of the chip turned off: it squeezed Bluetooth onto Wi-Fi channel 1 | for Wi-Fi and Bluetooth together on 2.4 GHz | in `0014` |
| `pwm-meson` | 32 kHz clock of the chip taken from the crystal | for suspend on the S905W2. The module in [contrib/s4-wifi-clk32k](../contrib/s4-wifi-clk32k/README.md) does the same. The patch only acts if the PWM node of the device tree has `lsb,clk32k-xtal` | [`0010`](https://github.com/Orefie/lossless-sound-box-tanix-w2/blob/main/noyau/correctifs/0010-pwm-meson-32.768-kHz-Wi-Fi-clock-from-the-crystal.patch) |
| `meson-gx-mmc` | SDIO tuning in the middle of the good range, not at its edge, and SDIO requests completed in the interrupt | not known on other boxes. The bus runs at 200 MHz. The tuning also applies to the eMMC | [`0011`](https://github.com/Orefie/lossless-sound-box-tanix-w2/blob/main/noyau/correctifs/0011-mmc-meson-gx-centred-tuning-and-SDIO-completion-in-t.patch) |
| `mac80211` | software keys counted again after a chip restart | with WPA3: without it, a kernel warning, then connections that freeze | [`0012`](https://github.com/Orefie/lossless-sound-box-tanix-w2/blob/main/noyau/correctifs/0012-wifi-mac80211-count-software-keys-again-after-a-resu.patch) |
| `bluetooth` | a refused disconnection is reported | without it, the box can stay unreachable over Bluetooth after a disconnect | [`0013`](https://github.com/Orefie/lossless-sound-box-tanix-w2/blob/main/noyau/correctifs/0013-Bluetooth-report-the-disconnection-when-the-controll.patch) |

The wake-on-WLAN tests also used the patched firmware of [W1_WOWLAN_FIRMWARE.md](W1_WOWLAN_FIRMWARE.md). The original firmware does not wake the host on a magic packet.

## Fixes

What was wrong, what the commit does, and how we know. "Code reading" means that no failure was seen. "Upstream" is the pull request to [sotux/aml_bt_modern](https://github.com/sotux/aml_bt_modern/pulls?q=is%3Apr).

### Stability

| Problem | Fix | Evidence | Commit | Upstream |
|---|---|---|---|---|
| Kernel crash on a disconnect: frames freed while the TX worker or the chip still used them | lock, and keep the slots of frames the chip owns | 28 disconnects, no fault | [`7f7375a`](https://github.com/Orefie/aml-w1-linux-6.x/commit/7f7375a), [`4f0e672`](https://github.com/Orefie/aml-w1-linux-6.x/commit/4f0e672) | #4, merged |
| Kernel warning when an aggregation session is stopped with the chip stopped | report success | 60 disconnects, no warning | [`b96343f`](https://github.com/Orefie/aml-w1-linux-6.x/commit/b96343f) | #5, merged |
| Chip that stops answering: the interface stays up, nothing passes | detect it and restart the chip | forced and real cases | [`a80f203`](https://github.com/Orefie/aml-w1-linux-6.x/commit/a80f203) | #5, merged |
| A second chip restart in a row failed | power the Wi-Fi part off first | 16 restarts out of 16 | [`23822f1`](https://github.com/Orefie/aml-w1-linux-6.x/commit/23822f1) | #5, merged |
| Every frame fails and nothing happens | restart the chip if the AP is still heard | simulated failure only | [`ebc5cdd`](https://github.com/Orefie/aml-w1-linux-6.x/commit/ebc5cdd) | #5, merged |
| Chip left running after `rmmod`: the next load could fail | power it off | 1 failed load out of 11, then 0 out of 70 | [`553d1c8`](https://github.com/Orefie/aml-w1-linux-6.x/commit/553d1c8) | #5, merged |
| A mute chip blocks power-off and reboot | give up after 3 s | tested on hardware | [`a9bf501`](https://github.com/Orefie/aml-w1-linux-6.x/commit/a9bf501) | #5, merged |
| The driver still talks to the chip while it is powered off | stop the driver first | tested on hardware | [`f43d260`](https://github.com/Orefie/aml-w1-linux-6.x/commit/f43d260) | #5, merged |
| Data of a failed SDIO read used as if it were good | check, and retry up to 3 times | tested on hardware | [`e3c8f32`](https://github.com/Orefie/aml-w1-linux-6.x/commit/e3c8f32) | #5, merged |
| RX buffers may come from vmalloc, but are used for DMA | `kmalloc` | code reading | [`4e82fa8`](https://github.com/Orefie/aml-w1-linux-6.x/commit/4e82fa8) | #4, merged |
| Dropped frames are not reported to mac80211 | report them | code reading | [`c846365`](https://github.com/Orefie/aml-w1-linux-6.x/commit/c846365) | #5, merged |

### Sending and receiving

| Problem | Fix | Evidence | Commit | Upstream |
|---|---|---|---|---|
| Two calibrations in a row during a scan: most frames lost, then a mute chip | load the saved calibration | 192 Mbit/s with scans under load, no silence | [`c3b6da5`](https://github.com/Orefie/aml-w1-linux-6.x/commit/c3b6da5) | #5, merged |
| Aggregates longer than the 5.484 ms allowed: lost, and one chip hang | limit the air time, with the right bandwidth | 49 % and 69 % lost at MCS 1 and 0, then 0 %; 100 connections, no hang | [`7d213ca`](https://github.com/Orefie/aml-w1-linux-6.x/commit/7d213ca), [`0b5cd41`](https://github.com/Orefie/aml-w1-linux-6.x/commit/0b5cd41) | #5, merged |
| A single long A-MSDU is still too long at the slowest rates | use a faster rate for it | 6 to 42 per run, then 0 | [`6378c0b`](https://github.com/Orefie/aml-w1-linux-6.x/commit/6378c0b) | #5, merged |
| No slower rate to fall back on; tries counted on the wrong rate | add one, and report each rate used | 92 % and 96 % lost, then 0.2 % at most | [`4bd36fd`](https://github.com/Orefie/aml-w1-linux-6.x/commit/4bd36fd) | #5, merged |
| TX error event ignored, the transmitter stays locked | answer at once | 260 to 299 events per run, no silence | [`06a67f3`](https://github.com/Orefie/aml-w1-linux-6.x/commit/06a67f3) | #5, merged |
| Channel changed with frames still queued | wait for them in `flush` | 973 and 1313 failed frames, then 111 and 133 | [`99ef85f`](https://github.com/Orefie/aml-w1-linux-6.x/commit/99ef85f) | #4, merged |
| 2.4 GHz reception swamped by Bluetooth | follow the AP signal level | 0.1 to 5.6 MB/s | [`897ef0a`](https://github.com/Orefie/aml-w1-linux-6.x/commit/897ef0a) | #4, merged |
| Reception collapses during a scan, 2.4 GHz with Bluetooth audio | full sensitivity on the other channels only | 0 to 21 Mbit/s, then 29 to 38 | [`c05b7e7`](https://github.com/Orefie/aml-w1-linux-6.x/commit/c05b7e7) | #5, merged |
| Bluetooth audio broken up on 2.4 GHz while receiving: our own TX power, probably the block acks, covers the phone | power table values halved when the AP is near | 90 to 121 packets lost out of about 500, then 0 (channel 1); 195 to 229, then 0 (channel 6) | [`226f889`](https://github.com/Orefie/aml-w1-linux-6.x/commit/226f889), [`7d4494e`](https://github.com/Orefie/aml-w1-linux-6.x/commit/7d4494e) | #5, merged |
| Frames dropped after 0.3 s | 1 s, as the vendor driver | no measured gain, no loss | [`1b40431`](https://github.com/Orefie/aml-w1-linux-6.x/commit/1b40431) | #5, merged |

### Security and connection

| Problem | Fix | Evidence | Commit | Upstream |
|---|---|---|---|---|
| Link lost at the second group rekey | keep the active group key | 3 drops out of 3, then 4 rekeys without a drop | [`af510bb`](https://github.com/Orefie/aml-w1-linux-6.x/commit/af510bb) | #2, merged |
| WPA3/PMF: no key in the chip, so no wake-up | give it the data keys | tested on hardware | [`e7baee0`](https://github.com/Orefie/aml-w1-linux-6.x/commit/e7baee0) | #5, merged |
| Replayed frames are not checked | let mac80211 check the packet number | tested on hardware, except a real replay | [`e23ae94`](https://github.com/Orefie/aml-w1-linux-6.x/commit/e23ae94) | #5, merged |
| Packet number restarted from 0 with the same key during suspend | hand our number over | tested on hardware | [`1a6d043`](https://github.com/Orefie/aml-w1-linux-6.x/commit/1a6d043) | #5, merged |
| After access point mode, the key is refused by the chip | set the chip up again | 0 out of 2, then 5 out of 5 | [`eefa25e`](https://github.com/Orefie/aml-w1-linux-6.x/commit/eefa25e) | #5, merged |

### Suspend and wake-up

| Problem | Fix | Evidence | Commit | Upstream |
|---|---|---|---|---|
| No traffic after a real suspend | read the pointers from the right word | traffic resumes | [`b9ea454`](https://github.com/Orefie/aml-w1-linux-6.x/commit/b9ea454) | #4, merged |
| Unicast magic packet missed when the AID is not 1 | give the real AID | 0 out of 3, then 3 out of 3 | [`4694e1f`](https://github.com/Orefie/aml-w1-linux-6.x/commit/4694e1f) | #3, merged |
| Broadcast magic packet never received; Bluetooth audio cut by the first fix | keep-alive frames, and fixed radio sharing | 0 out of 34, then none missed; 46 % of audio lost, then 0 | [`e23d4a5`](https://github.com/Orefie/aml-w1-linux-6.x/commit/e23d4a5) | #5, merged |
| No wake-up after a chip restart | put the wake pin back | 0 out of 8, then 9 out of 9 | [`bcbb18b`](https://github.com/Orefie/aml-w1-linux-6.x/commit/bcbb18b) | #5, merged |
| Dead receive path after resume; host waking up by itself | send the beacon interval, alarm off | dead 12 times out of 60, then 1 out of 20; woke up 20 out of 20, then 0 out of 20 | [`dc30e38`](https://github.com/Orefie/aml-w1-linux-6.x/commit/dc30e38) | #5, merged |
| RX position read too late on resume | same order as the vendor driver | 4 out of 4, reason not understood | [`dce50a1`](https://github.com/Orefie/aml-w1-linux-6.x/commit/dce50a1) | #5, merged |
| Reading a sleeping chip freezes it | leave it alone | tested on hardware | [`bd4e0d2`](https://github.com/Orefie/aml-w1-linux-6.x/commit/bd4e0d2) | #5, merged |
| Suspend refused: the suspend settings stay | restore them | code reading | [`aea8ab5`](https://github.com/Orefie/aml-w1-linux-6.x/commit/aea8ab5) | #5, merged |

### Platform

| Problem | Fix | Evidence | Commit | Upstream |
|---|---|---|---|---|
| Written for Linux 5.15 | ported to 6.18 | builds, in use | [`c037017`](https://github.com/Orefie/aml-w1-linux-6.x/commit/c037017) | this branch only |
| Wi-Fi interrupt given by the vendor kernel only | read it from the device tree | in use | [`d1447c0`](https://github.com/Orefie/aml-w1-linux-6.x/commit/d1447c0) | this branch only |
| Chip frozen in deep sleep when its 32 kHz clock comes from a PLL | optional module: use the crystal | 32768.7 Hz, 4 wake-ups out of 4 | [`031a1d1`](https://github.com/Orefie/aml-w1-linux-6.x/commit/031a1d1) | this branch only |

## Bluetooth

Bluetooth works on our box with Linux 6.18, together with this Wi-Fi driver, but **not with the Bluetooth modules of this repository**. It needs:

1. **`hci_uart` with `hci_aml`**, from the kernel, **patched for the W155S1**. Linux 6.18 only knows the W155S2 and W265S2. The support was written by w2xg2022 for [unifreq/linux-6.18.y](https://github.com/unifreq/linux-6.18.y), commit [`879b591c19`](https://github.com/unifreq/linux-6.18.y/commit/879b591c19), which contains more than this driver. We added the change to the channel assessment listed above. Our version is a single patch: [`0014`](https://github.com/Orefie/lossless-sound-box-tanix-w2/blob/main/noyau/correctifs/0014-Bluetooth-hci_aml-support-the-W155S1.patch).
2. **A device tree node** under the UART of the chip, `compatible = "amlogic,w155s1-bt"`, with `firmware-name = "aml/w1_bt_fw_uart.bin"`, a 32 kHz clock and `vddio-supply`.
3. **`sdio_bt`**, from `wifi/w1/bt`. It powers the Bluetooth side of the chip: load it after `aml_w1_mac80211` and before `hci_uart`. We added one fix: it tells the firmware that the host is awake again after a suspend.
4. **The firmware**, in `/lib/firmware/aml/w1_bt_fw_uart.bin`. The kernel prints its version as `fw_version: date =`:

| Version | Released | SHA-256 | Where |
|---|---|---|---|
| `5a.30`, the one we use | 2025-11-19 | `07e04ab5…` | not in this repository, [published by Khadas](https://github.com/khadas/android_common_driver_modules_wifi_bt_bt_amlogic_sdio_driver_bt/blob/a8ee9c62ae2c7092b8f1be54becef89178b8443f/w1_bt_fw_uart.bin) |
| `52.26` | August 2025 | `21ceb1b3…` | `firmware/w1_bt_fw_uart.bin` of this repository, used before |

The original `5a.30` never sleeps, even when the box does. [W1_BT_FIRMWARE.md](W1_BT_FIRMWARE.md) explains the patch we use against that.

License of `sdio_bt`: the module declares itself GPL, but its files, by Amlogic, carry no license header. The Khadas copy of this driver refers to a `LICENSE` file that is not published with it. We added no header in Amlogic's place.

The Bluetooth modules of this repository (`core/`, `transport/`, `platform/`) are unchanged. They were written for Linux 5.15, and we have neither built nor tested them on 6.18.

## Known limits

- Bluetooth audio on 2.4 GHz while receiving at full speed: no loss any more in our tests, on channels 1 and 6, with a phone 4 m away and the AP at -46 and -58 dBm. The power goes down when the AP is received at -65 dBm or more, and back up at -72. With a weaker AP the chip keeps its full power, so the audio may still break up; not tested between -60 and -72 dBm. The module parameter `tx_power_near` scales the 2.4 GHz power table, in percent (default 50, 100 to turn this off); this may not be the exact radiated power. It costs some speed: 40 to 42 Mbit/s received instead of 45 to 46 on channel 1, 36 to 39 sent instead of 39 to 44 on channel 6.
- 5 GHz channels 100 to 144 are not declared by the driver, so an AP on these channels is not seen.
- `iw set txpower` has no effect: the driver does not implement it.
- `aml_sdio` cannot be unloaded.

## Problems no longer seen

These happened during development and have not come back since the morning of 2026-12-30. For the last three, we do not know which change made the difference.

- **Chip that stops answering under heavy sending**: three causes found and fixed, a calibration run twice during a scan, aggregates that last too long, and a TX error event that was ignored.
- **No TX completion just after loading the driver**: once in 97 loads, on 2026-12-29. The watchdog restarted the chip in 1 s.
- **Receive path dead after resume**: not seen since the keep-alive commit of 2026-12-28.
- **Station dropped by the AP for inactivity**: once after 40 minutes of suspend (2026-12-28), and 4 times about 20 s after a short suspend ended by a timer (night of 2026-12-29). Three long suspends since the first case, of 10 h 06, 16 h 53 and 8 h 33, went without a drop.

## Credits

- [sotux/aml_bt_modern](https://github.com/sotux/aml_bt_modern): the mac80211 driver this is based on
- [unifreq/linux-6.18.y](https://github.com/unifreq/linux-6.18.y): `wifi/w1/bt` and the W155S1 support in `hci_aml`, both added there by w2xg2022
- [AmakerGame/w1-aml-6.18](https://github.com/AmakerGame/w1-aml-6.18): `wifi/w1/vmac/wifi_dt.c`
- [CoreELEC/w1-aml](https://github.com/CoreELEC/w1-aml): vendor driver used as reference
- [Khadas](https://github.com/khadas), who publish the Amlogic drivers and firmware with their history. We used them a lot:
  - [W1 Wi-Fi driver](https://github.com/khadas/android_common_driver_modules_wifi_bt_wifi_amlogic_w1_wifi): the power-off sequence before a chip restart, the order of the reads on resume, and the history of the Wi-Fi firmware
  - [Bluetooth SDIO driver](https://github.com/khadas/android_common_driver_modules_wifi_bt_bt_amlogic_sdio_driver_bt): how the Bluetooth side is told that the host is awake again
  - the `5a.30` Bluetooth firmware
