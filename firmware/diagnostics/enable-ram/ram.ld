/* ROM UART loader on the original ESP32. No flash-mapped segments. */
ENTRY(check_entry)
MEMORY {
  iram (rx) : ORIGIN = 0x40090000, LENGTH = 32K
  dram (rw) : ORIGIN = 0x3ffb8000, LENGTH = 16K
}
SECTIONS {
  .text : { *(.literal .literal.*) *(.text .text.*) . = ALIGN(4); } > iram
  .data : { *(.rodata .rodata.*) *(.data .data.*) . = ALIGN(4); } > dram
  .bss (NOLOAD) : { *(.bss .bss.* COMMON) } > dram
  ASSERT(SIZEOF(.bss) == 0, "No C startup code to zero BSS")
}
