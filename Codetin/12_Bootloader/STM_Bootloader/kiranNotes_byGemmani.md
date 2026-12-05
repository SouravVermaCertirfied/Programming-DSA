### 1. Memory Aliasing & Reset Sequence

* **Memory aliasing:** On STM32F4xx, `0x0000 0000` is aliased to whichever region is selected at boot (such as Main Flash at `0x0800 0000`, System Memory, or SRAM) so the Cortex-M4 core always fetches initial boot values from `0x0000 0000`.
* **First 4 bytes (Word 0):** Hold the initial **MSP** MSP value pointing to the top/end of your chosen RAM stack region.
* **Next 4 bytes (Word 1):** Hold the address of `Reset_Handler` (with the Thumb bit set), which becomes the **PC** PC and runs the first startup instructions.

---

### 2. ST's BootROM & Boot Pins

`BOOT0` and `BOOT1` pins sample state at reset to choose the boot source:

| BOOT1 | BOOT0 | Boot Source | Start Address |
| --- | --- | --- | --- |
| Don't care | `0` | Main Flash memory | `0x0800 0000` |
| `0` | `1` | System memory (ST factory bootloader / BootROM) | `0x1FFF 0000` |
| `1` | `0` | Embedded SRAM | `0x2000 0000` |

* **Why a custom bootloader helps:** ST's built-in bootloader uses fixed UART/USB/CAN interfaces and ST's protocol. Once you jump to your own application—or want custom commands, CRC checks, encryption, or rollbacks—your own bootloader gives you full control over transport and update flow.

---

### 3. Custom Bootloader Architecture & Bring-Up

* **UART assignment:** Use one UART (e.g., UART2) for host commands/responses and another UART (e.g., UART3) for debug logs (optionally wrapping `printf` to UART3).
* **Flash placement:** Place the custom bootloader in the lower flash sectors (e.g., Sector 0 / Sector 1, depending on your STM32F4 variant's sector map) and keep user application sectors separate so erasing/flashing the app does not wipe the bootloader.
* **Command set:** Commands like `bl_get_ver`, `bl_get_help`, `bl_get_cid`, `bl_get_status`, `bl_cmd_addr`, `bl_cmd_erase`, `bl_mem_erase`, `bl_mem_write`, and `bl_end` let a host tool query chip/bootloader info, erase target sectors, write chunks, and finish/verify.
* **Boot decision flow:**
1. Bring up clocks, GPIO button/pin, and UARTs; test TX/RX with PuTTY or Tera Term.
2. Check the boot-entry GPIO state in `main()`.
3. If triggered to stay in bootloader mode, enter the UART command-handling loop; otherwise call `jump_to_app()`.



#### `jump_to_app()` Skeleton

```c
void jump_to_app(void)
{
    uint32_t app_stack = *(volatile uint32_t *)APP_START_ADDR;
    uint32_t reset_handler_addr = *(volatile uint32_t *)(APP_START_ADDR + 4U);
    void (*app_reset_handler)(void) = (void (*)(void))reset_handler_addr;

    // 1. De-initialize peripherals / disable interrupts before handing over
    // 2. Set MSP to app_stack (__set_MSP(app_stack))
    // 3. Jump to app_reset_handler()
}

```

---

### 4. Sample Application, Linker Script & `VTOR` Relocation

When building the LED-on-IRQ test application:

* **Linker script (`FLASH` origin):** Shift the application's flash start address to the target sector (for example, Sector 3 on STM32F4, rather than `0x0800 0000`), ensuring its vector table and code sit cleanly at that offset.
* **Vector table relocation (`SCB->VTOR`):** By default, interrupts look up handlers starting at `0x0000 0000` / `0x0800 0000`. Setting `SCB->VTOR` to the application's vector table base address ensures IRQs (such as timer or EXTI for your LED) route to the application's handlers instead of the bootloader's.

---

Here is a clean, well-aligned ASCII memory map for the STM32F4xx bootloader and application layout. Exact sector sizes vary by part variant (for example, STM32F407/F411/F446), so verify your exact `.ld` file and reference manual addresses.

```text
  0x2002 0000 +---------------------------------------------------+
              |                                                   |
              |  SRAM (Stack, .data, .bss, Heap)                  |
              |  Initial MSP points here; grows downward          |
              |                                                   |
  0x2000 0000 +---------------------------------------------------+
              |                                                   |
              |  Reserved                                         |
              |                                                   |
  0x1FFF 7800 +---------------------------------------------------+
              |  System Memory (ST BootROM / UART / DFU)          |
              |  Active when BOOT1 = 0, BOOT0 = 1                 |
  0x1FFF 0000 +---------------------------------------------------+
              |                                                   |
              |  Reserved                                         |
              |                                                   |
  0x0804 0000 +---------------------------------------------------+
              |                                                   |
              |  Upper Flash Sectors (Extra App / Data / OTA)     |
              |                                                   |
  0x0800 C000 +---------------------------------------------------+
              |  Sector 3: User Application                       |
              |  - Vector Table [MSP (4B) | Reset_Handler (4B)]   |
              |  - App code & IRQ handlers (LED-on-IRQ test)      |
              |  - App linker ORIGIN; SCB->VTOR points here       |
  0x0800 8000 +---------------------------------------------------+
              |                                                   |
              |  Sectors 0 - 2: Custom Bootloader                 |
              |  - Vector Table [MSP (4B) | Reset_Handler (4B)]   |
              |  - UART2 command loop, UART3 debug, GPIO check    |
              |  - Active at reset when BOOT1 = x, BOOT0 = 0      |
  0x0800 0000 +---------------------------------------------------+
              |                                                   |
              |  Reserved                                         |
              |                                                   |
  0x0000 0004 +---------------------------------------------------+
              |  Aliased Boot Region (4B MSP + 4B PC)             |
              |  Mirrors Main Flash, System Memory, or SRAM       |
  0x0000 0000 +---------------------------------------------------+

```