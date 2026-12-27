## What Is the Vector Table?

The **vector table** is a lookup table of **32-bit addresses** (or handler pointers) stored in memory that tells the processor where to jump when **reset**, a **system exception**, or a **peripheral interrupt** occurs.

Instead of forcing software to poll peripherals or manually inspect interrupt flags from a single entry point, hardware indexes into this table using the **exception/IRQ number** and automatically branches to the corresponding **Interrupt Service Routine (ISR)**.  

Good article on:
- ["Dynamic Control of ARM Cortex-M Interrupts Through Vector Tables" by Nicolai Levinet on Medium](https://medium.com/@levinet.nicolai/dynamic-control-of-arm-cortex-m-interrupts-through-vector-tables-25d1c306f0cb)
- ["Fixing Cortex-M Vector Table Relocation Bugs in Startup Code" by Jithin Tom on emdeddedSoft](https://www.embeddedsoft.net/fixing-cortex-m-vector-table-relocation-bugs-in-startup-code/#the-reset-sequence-and-vtor-timing)

---

## How It Works on ARM Cortex-M (e.g., STM32)

On Cortex-M microcontrollers, each entry in the vector table is a **32-bit word (4 bytes)**:

| Word Offset | Byte Offset | Cortex-M Meaning |
| --- | --- | --- |
| **Entry 0** | `+0x00` | **Initial Main Stack Pointer (MSP)** value (not a code address) |
| **Entry 1** | `+0x04` | **Reset Handler** address (with **Thumb bit `bit 0 = 1**`) |
| **Entry 2** | `+0x08` | **NMI Handler** |
| **Entry 3** | `+0x0C` | **HardFault Handler** |
| **Entries 4–15** | `+0x10–0x3C` | Other system exceptions (MemManage, BusFault, UsageFault, SVCall, PendSV, SysTick; reserved slots are `0`) |
| **Entry 16+** | `+0x40+` | **External / Peripheral Interrupts (IRQ0, IRQ1, ...)** defined by the silicon vendor (e.g., EXTI, TIM, USART, DMA) |

### Reset Sequence in 3 Steps

1. Hardware reads **Entry 0** into **MSP** (`SP`).
2. Hardware reads **Entry 1** into **PC** (`Reset_Handler`).
3. `Reset_Handler` initializes `.data` and `.bss`, calls `SystemInit()`, and jumps to `main()`.

---

## Relocation with `VTOR` (Vector Table Offset Register)

By default after reset, the vector table is read starting at `0x0000_0000` (which on STM32 is typically aliased to Flash `0x0800_0000`).

* You can move the vector table at runtime by writing a new base address to **`SCB->VTOR`** (Vector Table Offset Register).
* **Primary use cases:**
* **Bootloaders:** A bootloader at `0x0800_0000` sets `SCB->VTOR = APP_BASE_ADDR` (e.g., `0x0802_0000`) before jumping to the application so interrupts use the application's ISRs.
* **Dynamic / RAM vector tables:** Copying the table to SRAM (`0x2000_0000`) so ISRs can be patched at runtime (with strict alignment requirements on `VTOR`).



---

## High-Yield Interview Gotchas

* **Thumb bit (`bit 0 = 1`) on handler addresses:** Cortex-M cores only execute Thumb instructions. Every code entry in the vector table (Reset, NMI, Faults, IRQs) must have bit 0 set to `1`—the toolchain/linker does this automatically for `.thumb_func` / C functions, while raw hand-crafted assembly constants can easily miss it and fault.
* **Alignment requirement for `VTOR`:** `VTOR` cannot be set to an arbitrary unaligned byte address; it must be aligned to the vector table size/power-of-two boundary required by the core (typically at least 128-byte aligned, and often power-of-two aligned to the number of entries).
* **Disabling interrupts during a bootloader jump:** Before switching `MSP` and `SCB->VTOR` to jump to an application, disable global interrupts (`__disable_irq()`) and clear/stop active peripheral interrupts or DMA transfers so a stale interrupt doesn't fire mid-transition.
* **Weak symbols & default handlers:** Startup files commonly define ISRs as `__attribute__((weak))` aliases pointing to a `Default_Handler` (often an infinite loop) so you only override the interrupts you actually use.