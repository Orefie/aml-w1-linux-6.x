# Wake-on-WLAN firmware for the W1

The stock firmware does not wake the host on a magic packet: while asleep it only reacts to mDNS queries for Chromecast and AirPlay. `tools/w1_wowlan_fw.py` patches it. The patched file is not distributed here, you build it from `firmware/w1_wifi_fw.bin`.

**Tested on one model only**: Tanix W2 (S905W2, W155S1), Linux 6.18, with this driver. Other boxes may use another wake line or need another pulse length. You use it at your own risk.

## Firmware version

The script only accepts Amlogic's W1 Wi-Fi firmware **v1.8.0 of 2025-02-14**, the one in this repository. The `fw ver 0x1` printed by the driver is not this version number, so check the SHA-256:

| File | SHA-256 |
|---|---|
| original, `firmware/w1_wifi_fw.bin` (212992 bytes) | `e4b91282a4a72b47ddd7daa1cea6051e7ba4144dc97b38f874ded421ac8b3b4d` |
| patched, written by the script | `39cee31043bcfeeca6e113d90803da946e114cbe457bdddb7cdb959bb7d119ef` |

```sh
sha256sum /lib/firmware/aml/w1_wifi_fw.bin
```

The Bluetooth firmware is another file and is not touched: see [W1_BT_FIRMWARE.md](W1_BT_FIRMWARE.md).

## Build and install

```sh
python3 tools/w1_wowlan_fw.py firmware/w1_wifi_fw.bin w1_wifi_fw-wowlan.bin
cp -n /lib/firmware/aml/w1_wifi_fw.bin /root/w1_wifi_fw.bin.orig
cp w1_wifi_fw-wowlan.bin /lib/firmware/aml/w1_wifi_fw.bin
reboot
```

The script refuses any other input file. To go back, copy the `.orig` file over the new one and reboot.

Then, before each suspend:

```sh
iw phy phy0 wowlan enable magic-packet
```

## What changes

402 bytes out of 212992. The code replaces the mDNS filter, which no longer works.

| Change | Why |
|---|---|
| Magic packet filter, for our own MAC address | the stock filter ignores magic packets |
| Wake signal on gpioA18 instead of WIFI_INT | the power firmware (BL30) of this box watches GPIOX_18, the Bluetooth wake line, not GPIOX_7 |
| Pulse of about 500 ms instead of 0.2 ms | BL30 reads the line several times. With the short pulse it crashed and the box had to be unplugged. 166 ms worked, with little margin |
| Wake-up on EAPOL frames | the AP renews its group key during the night. The host must answer, then go back to sleep by itself |
| Beacon interval command at `0xd08870` instead of `0x1018dc` | Amlogic ships this DTIM aware version, but nothing calls it |

## What the host needs

- The `linux-6.18` branch of this driver: keys in the chip, real AID, beacon interval, keep-alive.
- A 32 kHz chip clock that keeps running in deep sleep. On this box Linux derived it from a PLL that seems to stop during suspend, and the chip froze. The optional module in [contrib/s4-wifi-clk32k](../contrib/s4-wifi-clk32k/README.md) drives that PWM (GPIOX_16) from the 24 MHz crystal.
- Bluetooth cannot use GPIOX_18 to wake the host while the Wi-Fi firmware holds it.
- Do not read the chip memory just before or during suspend: it can freeze the chip.

## Known limits

- Once, on 2026-12-28, the AP dropped the station after 40 minutes of suspend. A direct magic packet then failed, a broadcast one worked. Not seen since: a night of 8 h 33 had one short wake-up for the group key, then a direct magic packet woke the box in 1.4 s.
- Wake-up on 2.4 GHz has not been tested.
