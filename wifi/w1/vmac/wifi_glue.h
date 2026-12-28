/* SPDX-License-Identifier: GPL-2.0 */
#ifndef W1_WIFI_GLUE_H
#define W1_WIFI_GLUE_H

int wifi_dt_register(void);
void wifi_dt_unregister(void);
int wifi_irq_num(void);
int wifi_irq_trigger_level(void);

#endif
