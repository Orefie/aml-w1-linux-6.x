# Amlogic W1 (W155S1) Wi-Fi and Bluetooth on Linux 6.18

The Amlogic W1 is the Wi-Fi 5 and Bluetooth chip of many Amlogic TV boxes. Linux has no driver for its Wi-Fi. This repository provides one, based on `mac80211`, that runs on Linux 6.18 with suspend, wake-on-WLAN and Bluetooth audio at the same time.

It is a fork of [sotux/aml_bt_modern](https://github.com/sotux/aml_bt_modern), who wrote the `mac80211` driver for Linux 5.15. This branch, `linux-6.18`, adds:

- the port to Linux 6.18, with the Wi-Fi interrupt read from the device tree;
- 37 commits of fixes, each with what was wrong and how it was checked: [list of the fixes](docs/LINUX_6.18.md#fixes);
- wake-up of the box by a magic packet over Wi-Fi, with a script that patches the firmware;
- `sdio_bt`, the module that Bluetooth needs, and a script that lets the Bluetooth firmware sleep during suspend.

Eight of the 37 commits are merged in sotux's repository. The other 29 are proposed in [pull request 5](https://github.com/sotux/aml_bt_modern/pull/5).

## What the fixes change

Measured on our boxes, before and after the fix:

| Problem | Before | After |
|---|---|---|
| Kernel crash on a disconnect | reproduced | 28 disconnects, no fault |
| Link lost at the second group key renewal | 3 times out of 3 | 4 renewals, no drop |
| Bluetooth audio lost while Wi-Fi keep-alive is on | 46 % | 0 |
| 2.4 GHz reception during Bluetooth audio | 0.1 MB/s | 5.6 MB/s |
| Bluetooth audio packets lost, 2.4 GHz at full speed, channel 1, phone 4 m away | 90 to 121 out of about 500 | 0 |
| Frames lost at the two slowest rates (MCS 1 and 0) | 49 % and 69 % | 0 |
| Wake-up by a direct magic packet, when the AP gives an AID other than 1 | 0 out of 3 | 3 out of 3 |

Throughput on 5 GHz, 80 MHz: 182 to 195 Mbit/s sent, 186 to 196 received.

## What works

| Function | State |
|---|---|
| Client, WPA2, 2.4 and 5 GHz, up to 80 MHz | in use |
| Bluetooth audio with Wi-Fi at full speed | tested on both bands, no packet lost |
| Suspend and wake-up by magic packet | tested on 5 GHz, up to 8 h 33. Needs the [patched firmware](docs/W1_WOWLAN_FIRMWARE.md) |
| Access point, WPA2, 2.4 GHz | tested with a phone, before the last three fixes |
| WPA3 and PMF | tested with an earlier version, not with this one |
| Wi-Fi Direct, monitor mode, WEP, TKIP | from the original driver, not tested by us |
| 5 GHz channels 100 to 144 | not available: the driver does not declare them |
| `iw set txpower` | no effect |

Details, test conditions and open problems: [docs/LINUX_6.18.md](docs/LINUX_6.18.md).

## Will it run on my box?

**Tested on one model only: Tanix W2** (S905W2, W155S1), arm64.

- **Chip**: the driver looks for the SDIO identifiers `8888:8888`. Read yours with `cat /sys/bus/sdio/devices/*/{vendor,device}`.
- **Kernel**: Linux 6.18. This branch does not build on 5.15: use [sotux's repository](https://github.com/sotux/aml_bt_modern) there.
- **Device tree**: the SDIO bus of the chip must be enabled, and a node must give the Wi-Fi interrupt. On our box:

  ```dts
  aml_wifi {
          compatible = "amlogic,aml-wifi";
          irq_trigger_type = "GPIO_IRQ_LOW";
          interrupt-parent = <&gpio_intc>;
          interrupts = <55 IRQ_TYPE_LEVEL_LOW>;   /* depends on the board */
  };
  ```

- Do not load the vendor driver (`vlsicomm`) at the same time.

## Build

`KDIR` is the tree of your kernel, already built. Build `vmac` first: the two others use its symbols.

```sh
export ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu-   # not needed on the box itself
KDIR=/path/to/linux
W1=$PWD/wifi/w1

make -C $KDIR M=$W1/vmac modules
make -C $KDIR M=$W1/mac80211 KBUILD_EXTRA_SYMBOLS=$W1/vmac/Module.symvers modules
make -C $KDIR M=$W1/bt KBUILD_EXTRA_SYMBOLS=$W1/vmac/Module.symvers modules
```

| Module | Role |
|---|---|
| `aml_sdio` | SDIO bus and power of the chip, shared by Wi-Fi and Bluetooth |
| `aml_w1_mac80211` | Wi-Fi |
| `sdio_bt` | powers the Bluetooth side, tells it when the box sleeps |

Do not run `make` at the root: it builds the original Bluetooth modules, which are not used here.

## Install

On the box, as root:

```sh
for d in vmac mac80211 bt; do make -C $KDIR M=$W1/$d modules_install; done
depmod -a

mkdir -p /lib/firmware/aml
cp firmware/w1_wifi_fw.bin wifi/w1/vmac/aml_wifi_rf*.txt /lib/firmware/aml/

modprobe aml_w1_mac80211
dmesg | grep aml_w1
```

You should see `registered mac80211 device phy0`. The `aml_wifi_rf*.txt` files hold the radio settings; the driver picks the one that matches the module.

| Parameter of `aml_w1_mac80211` | Effect |
|---|---|
| `mac_addr` | sets the MAC address |
| `tx_power_near` | 2.4 GHz power when the AP is near, in percent. Default 50, protects Bluetooth audio; 100 turns it off |
| `restarts` | read only: restarts of the chip since the driver was loaded |
| `w1_health`, `w1_debug` | more messages in `dmesg` |

## Bluetooth

Bluetooth uses `hci_uart` and `hci_aml` from the kernel, plus `sdio_bt`. **`hci_aml` of Linux 6.18 does not know the W155S1: it needs a patch.** What to add, and which firmware to use: [Bluetooth](docs/LINUX_6.18.md#bluetooth).

## Wake-up over Wi-Fi

The original firmware does not wake the box on a magic packet. The script and the conditions are in [docs/W1_WOWLAN_FIRMWARE.md](docs/W1_WOWLAN_FIRMWARE.md). Read them first: they depend on the box.

## What is in this repository

| Folder | Content |
|---|---|
| `wifi/w1/` | the three modules above |
| `tools/` | the two scripts that patch the firmware |
| `contrib/s4-wifi-clk32k/` | optional module for S905W2 boxes whose chip freezes in deep sleep |
| `firmware/` | Amlogic firmware |
| `docs/` | [state and fixes](docs/LINUX_6.18.md), [wake-on-WLAN](docs/W1_WOWLAN_FIRMWARE.md), [Bluetooth firmware](docs/W1_BT_FIRMWARE.md) |
| `core/`, `transport/`, `platform/`, `firmware/*.c`, `docs/en/`, `docs/zh_CN/` | sotux's Bluetooth modules and documentation, for Linux 5.15. Unchanged, not tested here. See the [original README](https://github.com/sotux/aml_bt_modern/blob/master/README.md) |

## Credits

Thanks to sotux for the `mac80211` driver, to AmakerGame, CoreELEC, Khadas, unifreq and w2xg2022. Who did what: [credits](docs/LINUX_6.18.md#credits).

## License

GPL-2.0 or later, as the original repository, except where a file says otherwise. `sdio_bt` comes from Amlogic: its files carry no license header, only `MODULE_LICENSE("GPL")`. The firmware files are Amlogic's and come without a license.
