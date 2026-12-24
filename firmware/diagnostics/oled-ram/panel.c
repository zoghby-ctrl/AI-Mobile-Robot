// Temporary SSD1309 test for the classic ESP32 RD4 harness. No flash writes.
// Keep external and motion power disconnected through the reboot.
#include <stdint.h>
#include <stdbool.h>

// Linked from Espressif's esp32.rom.ld.
extern void ets_delay_us(uint32_t);
extern void gpio_pad_select_gpio(uint8_t);
extern void gpio_matrix_out(uint32_t, uint32_t, bool, bool);
extern int uart_tx_one_char(uint8_t);
extern int uart_rx_one_char(uint8_t *);
extern void software_reset(void);

#define REG32(addr) (*(volatile uint32_t *)(addr))
#define GPIO(offset) REG32(0x3ff44000u + (offset))
#define MUX(offset) REG32(0x3ff49000u + (offset))
#define BIT(n) (1u << (n))
enum { CLK = BIT(18), DIN = BIT(23), RES = BIT(25), DC = BIT(26), CS = BIT(27),
       PANEL = CLK | DIN | RES | DC | CS };
static void high(unsigned m) { GPIO(0x08) = m; }
static void low(unsigned m) { GPIO(0x0c) = m; }
static void enable(unsigned m) { GPIO(0x24) = m; }
static void release(unsigned m) { GPIO(0x28) = m; }
static unsigned levels(void) { return GPIO(0x3c) & PANEL; }
static void ms(unsigned n) { while (n--) ets_delay_us(1000); }
static void say(const char *s) {
    while (*s) uart_tx_one_char(*s++);
    uart_tx_one_char('\r');
    uart_tx_one_char('\n');
}
static void pad(unsigned pin, unsigned mux) {
    gpio_pad_select_gpio(pin);
    gpio_matrix_out(pin, 256, false, false);
    // Enable input and weak pullup. Never source a high level in I2C mode.
    MUX(mux) = (MUX(mux) & ~BIT(7)) | BIT(8) | BIT(9);
}
static void setup(void) {
    release(PANEL);
    pad(18,0x70); pad(23,0x8c); pad(25,0x24); pad(26,0x28); pad(27,0x2c);
    low(PANEL);
    enable(RES);
}

// Unlock before setup, long reset, slow rising-edge clock and continuous CS.
static const uint8_t init[] = {
    0xfd,0x12, 0xae, 0xd5,0x80, 0xa8,0x3f, 0xd3,0x00, 0x40,
    0x20,0x02, 0xa1, 0xc8, 0xda,0x12, 0x81,0x70, 0xd9,0x22,
    0xdb,0x20, 0x2e, 0xa6, 0xa5, 0xaf
};
static void shift(unsigned clk, unsigned din, unsigned v, unsigned bits) {
    for (unsigned b = 1u << (bits - 1); b; b >>= 1) {
        if (v & b) high(din); else low(din);
        ets_delay_us(8);
        high(clk);
        ets_delay_us(8);
        low(clk);
    }
}
static void spi(unsigned clk, unsigned din, unsigned reset, unsigned bits) {
    // Both command-select inputs low also covers interchanged CS and DC.
    low(PANEL);
    enable(PANEL);
    ms(200);
    high(reset);
    ms(250);
    for (unsigned i = 0; i < sizeof(init); ++i) shift(clk,din,init[i],bits);
    say("PANEL all-on sent");
    ms(5600);
    if (clk == CLK && reset == RES && bits == 8) {
        for (unsigned page = 0; page < 8; ++page) {
            shift(clk,din,0xb0 | page,8);
            shift(clk,din,0,8);
            shift(clk,din,0x10,8);
            high(DC);
            for (unsigned x = 0; x < 128; ++x)
                shift(clk,din,((x / 8) ^ page) & 1 ? 0xff : 0,8);
            low(DC);
        }
        shift(clk,din,0xa4,8);
        say("PANEL checkerboard sent");
        ms(6000);
    }
    shift(clk,din,0xae,bits);
    low(PANEL);
    ms(250);
}

// Open drain by switching between driven low and input. Slow bus for bench leads.
static void bus(unsigned pin, bool one) {
    if (one) release(pin); else enable(pin);
    ets_delay_us(50);
}
static bool write8(uint8_t data) {
    for (int bit = 7; bit >= 0; --bit) {
        bus(DIN, data & BIT(bit));
        bus(CLK, true);
        bus(CLK, false);
    }
    bus(DIN, true);
    bus(CLK, true);
    bool ack = (levels() & (DIN | CLK)) == CLK;
    bus(CLK, false);
    return ack;
}
static void stop_bus(void) {
    bus(DIN,false); bus(CLK,true); bus(DIN,true);
}
static void i2c(unsigned address) {
    low(PANEL);
    release(CLK | DIN);
    enable(CS | DC | RES);
    if (address == 0x3d) high(DC);
    ms(160);
    high(RES);
    ms(200);
    if ((levels() & (CLK | DIN)) != (CLK | DIN)) {
        say("PANEL bus not high at idle");
        return;
    }
    bus(DIN,false); bus(CLK,false);
    bool ack = write8(address << 1);
    stop_bus();
    say(ack ? "PANEL address ACK" : "PANEL no address ACK");
    if ((levels() & (CLK | DIN)) != (CLK | DIN)) {
        say("PANEL bus stuck after probe");
        return;
    }
    // SSD1309 section 8.1.5 allows D2 (SDAOUT) to be disconnected. The
    // isolated panel can then receive on D1 without returning an ACK.
    // Send just a short unlock/all-on sequence in that case, never a scan
    // of other devices. Check for the master actually releasing both lines.
    static const uint8_t light[] = {0xfd,0x12,0xa6,0xa5,0xaf};
    bus(DIN,false); bus(CLK,false);
    bool ok = write8(address << 1);
    ok &= write8(0);
    const uint8_t *commands = ack ? init : light;
    unsigned count = ack ? sizeof(init) : sizeof(light);
    for (unsigned i = 0; i < count; ++i) ok &= write8(commands[i]);
    stop_bus();
    say(ok ? "PANEL all-on acknowledged" : "PANEL all-on sent without confirmation");
    ms(7500);
    low(RES);
}

void oled_entry(void) {
    ms(100);
    setup();
    for (unsigned tick = 0; tick < 15000; ++tick) {
        if (tick % 100 == 0) say("PANEL ready");
        uint8_t ch;
        if (uart_rx_one_char(&ch) == 0) {
            if (ch == 'q') break;
            if (ch == 's') {
                say("PANEL SPI 4-wire");
                spi(CLK,DIN,RES,8);
                say("PANEL SPI reverse clock and data");
                spi(DIN,CLK,RES,8);
            } else if (ch == 'r') {
                say("PANEL reset on GPIO26");
                spi(CLK,DIN,DC,8);
                say("PANEL reset on GPIO27");
                spi(CLK,DIN,CS,8);
                say("PANEL SPI 3-wire");
                spi(CLK,DIN,RES,9);
            } else if (ch == 'i') {
                say("PANEL I2C address 0x3C");
                i2c(0x3c);
                say("PANEL I2C address 0x3D");
                i2c(0x3d);
            } else continue;
            low(RES);
            release(PANEL & ~RES);
            say("PANEL done");
        }
        ms(10);
    }
    say("PANEL restarting");
    ms(100);
    software_reset();
    for (;;) {}
}
