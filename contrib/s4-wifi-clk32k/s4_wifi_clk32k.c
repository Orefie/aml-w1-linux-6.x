// SPDX-License-Identifier: GPL-2.0
// Copyright (C) 2026 Orefie
/*
 * Run the 32.768 kHz Wi-Fi clock of the Amlogic S905W2 from the 24 MHz crystal
 *
 * Linux derives this clock (PWM E, GPIOX_16) from a PLL that seems to stop in
 * deep sleep, and the Wi-Fi chip freezes.  The crystal keeps running.
 *
 * 24 MHz / 32768 is not an integer, so the PWM alternates two periods as the
 * vendor kernel does: 7 x 733 ticks, then 10 x 732 ticks (32768.45 Hz).
 *
 * Stopgap: the right place for this is the PWM driver or the device tree.
 */
#define pr_fmt(fmt) KBUILD_MODNAME ": " fmt

#include <linux/bits.h>
#include <linux/clk.h>
#include <linux/io.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_address.h>

#define PWM_EF_BASE	0xfe05c000
#define PWM_EF_SIZE	0x20

#define PWM_E_DUTY	0x00	/* high ticks - 1, low ticks - 1 */
#define PWM_EF_MISC	0x08
#define PWM_E2_EN	BIT(25)
#define PWM_EF_TIME	0x10	/* repeat counts - 1, PWM E in bits 31:16 */
#define PWM_E2_DUTY	0x14

#define PWM_DUTY(hi, lo)	((((hi) - 1) << 16) | ((lo) - 1))
#define PWM_E_TIME(n1, n2)	((((n1) - 1) << 24) | (((n2) - 1) << 16))

#define XTAL_RATE	24000000

static bool enable;
module_param(enable, bool, 0444);
MODULE_PARM_DESC(enable, "Switch the clock to the crystal (default: only print its state)");

static bool active;
module_param(active, bool, 0444);
MODULE_PARM_DESC(active, "The clock runs from the crystal (read only)");

static void __iomem *base;
static struct clk *clk;
static unsigned long old_rate;
static u32 old_duty, old_misc, old_time, old_duty2;

static void clk32k_print(const char *when)
{
	pr_info("%s: parent %lu Hz, duty %08x misc %08x time %08x duty2 %08x\n",
		when, clk_get_rate(clk), readl(base + PWM_E_DUTY),
		readl(base + PWM_EF_MISC), readl(base + PWM_EF_TIME),
		readl(base + PWM_E2_DUTY));
}

static struct device_node *clk32k_find_pwm(void)
{
	struct device_node *np;
	struct resource res;

	for_each_compatible_node(np, NULL, "amlogic,meson-s4-pwm")
		if (!of_address_to_resource(np, 0, &res) &&
		    res.start == PWM_EF_BASE)
			return np;
	return NULL;
}

/* Only touch a clock that already runs at 32 kHz from the PLL */
static bool clk32k_state_expected(void)
{
	unsigned long ticks = (old_duty >> 16) + (old_duty & 0xffff) + 2;
	unsigned long rate = old_rate / ticks;

	return (old_misc & BIT(0)) && !(old_misc & PWM_E2_EN) &&
	       old_rate > XTAL_RATE && rate > 32700 && rate < 32840;
}

static int __init clk32k_init(void)
{
	struct device_node *np;
	int ret;

	if (!of_machine_is_compatible("amlogic,s905w2"))
		return -ENODEV;

	np = clk32k_find_pwm();
	if (!np)
		return -ENODEV;
	clk = of_clk_get(np, 0);
	of_node_put(np);
	if (IS_ERR(clk))
		return PTR_ERR(clk);
	base = ioremap(PWM_EF_BASE, PWM_EF_SIZE);
	if (!base) {
		ret = -ENOMEM;
		goto err_clk;
	}

	old_rate = clk_get_rate(clk);
	old_duty = readl(base + PWM_E_DUTY);
	old_misc = readl(base + PWM_EF_MISC);
	old_time = readl(base + PWM_EF_TIME);
	old_duty2 = readl(base + PWM_E2_DUTY);
	clk32k_print("found");
	active = false;
	if (!enable)
		return 0;

	if (!clk32k_state_expected()) {
		pr_err("unexpected clock state, nothing changed\n");
		ret = -EINVAL;
		goto err_map;
	}
	ret = clk_set_rate(clk, XTAL_RATE);
	if (!ret && clk_get_rate(clk) != XTAL_RATE)
		ret = -ERANGE;
	if (ret) {
		pr_err("cannot use the crystal: %d\n", ret);
		clk_set_rate(clk, old_rate);
		goto err_map;
	}
	writel(PWM_DUTY(367, 366), base + PWM_E_DUTY);
	writel(PWM_DUTY(366, 366), base + PWM_E2_DUTY);
	writel((old_time & 0xffff) | PWM_E_TIME(7, 10), base + PWM_EF_TIME);
	writel(old_misc | PWM_E2_EN, base + PWM_EF_MISC);
	active = true;
	clk32k_print("changed");
	return 0;

err_map:
	iounmap(base);
err_clk:
	clk_put(clk);
	return ret;
}

static void __exit clk32k_exit(void)
{
	if (active) {
		writel(old_misc, base + PWM_EF_MISC);
		writel(old_time, base + PWM_EF_TIME);
		writel(old_duty2, base + PWM_E2_DUTY);
		clk_set_rate(clk, old_rate);
		writel(old_duty, base + PWM_E_DUTY);
		clk32k_print("restored");
	}
	iounmap(base);
	clk_put(clk);
}

module_init(clk32k_init);
module_exit(clk32k_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("S905W2: 32.768 kHz Wi-Fi clock from the 24 MHz crystal");
