## Overview of a Bootloader-to-Application Jump

When an STM32 bootloader (typically starting at `0x0800_0000`) decides to hand off execution to a firmware application located at `APP_ADDR` (for example, `0x0802_0000`), it is essentially **simulating a hardware reset for the application image**:

1. Quiesce active hardware, interrupts, and DMA used by the bootloader.
2. Point the **Vector Table Offset Register (`SCB->VTOR`)** to the application's vector table (`APP_ADDR`).
3. Set the **Main Stack Pointer (`MSP`)** to the application's initial stack value (`*(uint32_t *)APP_ADDR`).
4. Branch (`PC`) to the application's `Reset_Handler` (`*(uint32_t *)(APP_ADDR + 4)`).

*(Note: The application's own `Reset_Handler` will then run its startup sequence—copying `.data`, zeroing `.bss`, configuring clocks/FPU, and calling `main()`.)*

---

## Step-by-Step Jump Sequence (with Example)

Suppose `APP_ADDR` is `0x08020000` (a 128 KB offset into Flash).

```c
#include "stm32f4xx.h"
#include <stdint.h>

#define APP_ADDR 0x08020000UL

typedef void (*pFunction)(void);

static int is_valid_app_stack(uint32_t msp)
{
    /* Example check for STM32F407 SRAM1: 0x2000_0000 .. 0x2002_0000 */
    return (msp >= 0x20000000UL) && (msp <= 0x20020000UL) && ((msp & 0x7U) == 0U);
}

void jump_to_application(uint32_t app_base)
{
    uint32_t app_msp = *(volatile uint32_t *)(app_base);
    uint32_t reset_addr = *(volatile uint32_t *)(app_base + 4U);
    pFunction app_reset_handler = (pFunction)reset_addr;

    /* 0. Validate image integrity (CRC/signature) and sanity-check MSP + Thumb bit */
    if (!is_valid_app_stack(app_msp) || ((reset_addr & 0x1U) == 0U)) {
        return; /* Stay in bootloader or enter recovery */
    }

    /* 1. Disable global interrupts and stop SysTick / active peripherals & DMA */
    __disable_irq();

    SysTick->CTRL = 0;
    SysTick->LOAD = 0;
    SysTick->VAL  = 0;

    /* Disable & clear pending NVIC interrupts (example for first 8 IRQ registers) */
    for (uint32_t i = 0; i < 8U; i++) {
        NVIC->ICER[i] = 0xFFFFFFFFUL;
        NVIC->ICPR[i] = 0xFFFFFFFFUL;
    }

    /* De-initialize peripherals/clocks or reset them cleanly so they don't hold state */
    /* e.g., stop DMA streams, UART/SPI/CAN, or reset RCC peripheral clocks */

    /* 2. Relocate vector table to the application image */
    __DSB();
    __ISB();
    SCB->VTOR = app_base;
    __DSB();
    __ISB();

    /* 3. Switch MSP to the application's initial stack pointer */
    __set_MSP(app_msp);

    /* 4. Jump to the application's Reset_Handler */
    app_reset_handler();
}

```

> **Why set `SCB->VTOR` and `MSP` *before* calling `app_reset_handler()`?**
> Once `app_reset_handler()` starts, if any fault or NMI happens early—or as soon as interrupts are re-enabled—the CPU expects `SCB->VTOR` and `MSP` to already match the application. Also, once `__set_MSP(app_msp)` executes, local variables on the bootloader's old stack may no longer be safe to rely on, so avoid touching stack locals from the bootloader afterward.

---

## High-Yield Interview Gotchas

### 1. Forgetting to Disable Interrupts, `SysTick`, or Active DMA

* **What goes wrong:** If `SysTick` or a UART/SPI/DMA transfer was enabled in the bootloader, an interrupt or DMA write can fire right in the middle of the jump or before the application configures its own ISRs/buffers—causing a jump to a stale address, a corrupt memory write, or an immediate `HardFault`.
* **Fix:** Call `__disable_irq()`, stop `SysTick`, clear `NVIC->ICER` and `NVIC->ICPR`, stop active DMA transfers, and re-enable interrupts only after the application sets up its handlers (or inside the application's initialization).

### 2. Jumping While Still in Thread Mode with `CONTROL` / Stack Mismatch

* **What goes wrong:** If the bootloader ran an RTOS or switched Thread mode to use **PSP (Process Stack Pointer)** instead of **MSP**, or left special `CONTROL` bit settings active, stack behavior in the application can surprise you.
* **Fix:** Ensure `CONTROL` is reset to default (`__set_CONTROL(0)`) if needed and set `MSP` (`__set_MSP(app_msp)`) cleanly before branching.

### 3. `SCB->VTOR` Alignment Rules

* **What goes wrong:** `VTOR` requires alignment to the vector table size / power-of-two boundary (for example, at least 128-byte aligned on Cortex-M3/M4, and often power-of-two aligned to the number of vectors). If `APP_ADDR` isn't aligned to `VTOR`'s requirements, `VTOR` may ignore low bits or fault.
* **Fix:** Align the application start address and vector table section (e.g., `ALIGN(0x200)` / `512` bytes) in the application's linker script and verify `VTOR` alignment for your specific MCU.

### 4. Application Linker Script Doesn't Match `APP_ADDR`

* **What goes wrong:** If the application is flashed to `0x0802_0000` (or `0x0800_4000`), but its `.ld` script still has `FLASH ORIGIN = 0x0800_0000`, its linked addresses (`.isr_vector`, `.text`, `SCB->VTOR`, or position-dependent references) won't match where the code actually sits.
* **Fix:** Update the application's linker script `FLASH` `ORIGIN` (and `LENGTH`) to match `APP_ADDR` and the remaining Flash partition size.

### 5. Clock & Peripheral State Left Over by the Bootloader

* **What goes wrong:** The bootloader may have already switched `SYSCLK` to PLL (e.g., 168 MHz) or enabled clocks/peripherals. An application expecting reset-default clock/peripheral states can miscalculate baud rates/timers or fail re-initialization if a peripheral was left in an active state.
* **Fix:** Either reset clocks/peripherals (`HAL_RCC_DeInit()` / peripheral resets) before jumping, or design the application's `SystemInit()` / peripheral init to handle pre-configured clocks cleanly.

### 6. Missing Thumb Bit (`bit 0 = 1`) or Jumping to an Erased/Invalid Flash Sector

* **What goes wrong:** Erased Flash reads as `0xFFFF_FFFF`. If an image isn't programmed or is corrupted and you jump blindly, `app_reset_handler()` branches into garbage or unmapped/invalid space and faults immediately.
* **Fix:** Validate image integrity (CRC32 / checksum / cryptographic signature if used), check that `app_msp` falls inside valid RAM, and verify `reset_addr` has bit 0 set (`reset_addr & 1U`).