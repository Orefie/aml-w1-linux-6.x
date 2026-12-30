# SPDX-License-Identifier: GPL-2.0
# Amlogic W1 Bluetooth SDIO channel: powers the Bluetooth side of the chip.
# Build ../vmac first and pass its Module.symvers in KBUILD_EXTRA_SYMBOLS.

ifneq ($(KERNELRELEASE),)

obj-m += sdio_bt.o
sdio_bt-objs := bt_hal_plateform.o

ccflags-y += -I$(src) -I$(src)/../common

else

default modules:
	$(MAKE) -C $(KERNEL_SRC) M=$(CURDIR) modules

clean:
	$(MAKE) -C $(KERNEL_SRC) M=$(CURDIR) clean

endif
