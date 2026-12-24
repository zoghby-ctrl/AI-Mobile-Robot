// Original ESP32 only. Both driver wires must be OFF the pins, USB power only.
// No output drive. Compare HIGH counts in samples with one weak pull-up at a time.
#include <stdint.h>
extern void ets_delay_us(uint32_t);
extern int uart_tx_one_char(uint8_t);
extern int uart_rx_one_char(uint8_t *);
#define REG(a) (*(volatile uint32_t *)(a))
#define A REG(0x3ff49070u)
#define B REG(0x3ff4908cu)
#define BIT(n) (1u<<(n))
#define MASK (BIT(18)|BIT(23))
#define INPUT ((2u<<12)|BIT(9))
#define DOWN BIT(7)
#define UP BIT(8)
static void print(const char *p) { while (*p) uart_tx_one_char(*p++); }
static void number(unsigned n) {
    uart_tx_one_char('0'+n/100);
    uart_tx_one_char('0'+(n/10)%10);
    uart_tx_one_char('0'+n%10);
}
static int count(const char *label, unsigned a, unsigned b) {
    A=INPUT|a; B=INPUT|b;
    ets_delay_us(2000);
    unsigned ca=0, cb=0;
    for (unsigned i=0;i<128;i++) {
        unsigned val=REG(0x3ff4403cu);
        ca+=!!(val&BIT(18));
        cb+=!!(val&BIT(23));
        ets_delay_us(100);
    }
    A=INPUT|DOWN; B=INPUT|DOWN;
    print("PULL "); print(label); print(" G18="); number(ca);
    print(" G23="); number(cb); print(" of 128\r\n");
    return ca||cb;
}
void check_entry(void) {
    REG(0x3ff44028u)=MASK; // GPIO_ENABLE_W1TC
    A=INPUT|DOWN; B=INPUT|DOWN;
    if (!(REG(0x3ff44020u)&MASK)) {
        for(unsigned tick=0;tick<5000;tick++) {
            if (tick%400==0) print("PULL ready\r\n");
            uint8_t c;
            if (!uart_rx_one_char(&c) && c=='?') {
                for (int i=0;i<3;i++) {
                    if (count("down",DOWN,DOWN)) break;
                    count("no-bias",0,0);
                    count("weak-up-18",UP,DOWN);
                    count("weak-up-23",DOWN,UP);
                }
                break;
            }
            ets_delay_us(1000);
        }
    } else print("PULL output error\r\n");
    A=INPUT|DOWN; B=INPUT|DOWN;
    print("PULL done\r\n");
    for (;;) ets_delay_us(1000); // Host pulses reset to restore the flash program
}
