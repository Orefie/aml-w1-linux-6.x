# 32 kHz Wi-Fi clock from the crystal (S905W2)

Small module for boxes whose W1 chip freezes in deep sleep. Linux derives the 32.768 kHz clock of the chip (PWM E, GPIOX_16) from a PLL that seems to stop during suspend. The module switches it to the 24 MHz crystal, with the same two alternating periods as the vendor kernel.

**Tested on one model only**: Tanix TX3 (S905W2, W155S1), Linux 6.18. It writes to clock registers, so use it at your own risk.

## Use

```sh
make KDIR=/path/to/linux
insmod s4_wifi_clk32k.ko
dmesg | grep s4_wifi_clk32k
```

By default it only prints the state of the clock. With `enable=1` it makes the change. It refuses to load on anything but an S905W2, and changes nothing unless the clock already runs at 32 kHz from the PLL.

Load it **before** the Wi-Fi driver, for example in `/etc/modprobe.d/`:

```
options s4_wifi_clk32k enable=1
softdep aml_w1_mac80211 pre: s4_wifi_clk32k
```

To go back, remove these lines and reboot. Do not unload the module while the Wi-Fi driver is in use.

## Better solution

This is a stopgap. The right place is the PWM driver of the kernel, or the clock parent in the device tree.
