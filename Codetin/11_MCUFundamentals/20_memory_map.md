## What Is a Memory Map?

A **memory map** is the layout of a microcontroller’s 32-bit address space (`0x0000_0000` to `0xFFFF_FFFF`, giving $2^{32} = 4\text{ GB}$ of addressable space), showing which physical memory blocks, peripherals, or core control registers live at each address range.

In **ARM Cortex-M4** devices (like the STM32F4 family), the **ARM architecture defines fixed top-level memory regions**, while **ST (the silicon vendor)** maps specific Flash sizes, SRAM banks, and peripherals (GPIO, timers, UART, DMA) inside those regions.

---

## Cortex-M4 Fixed Address Regions

Every Cortex-M4 splits the 4 GB address space into standardized regions with default **memory attributes** (Cacheable, Bufferable, Shareable, Execute-Never / XN):

| Address Range | Size | Region | Typical STM32 Mapping & Notes |
| --- | --- | --- | --- |
| `0x0000_0000 – 0x1FFF_FFFF` | 512 MB | **Code** | Flash, System Memory (bootloader), or aliased memory at `0x0000_0000` |
| `0x2000_0000 – 0x3FFF_FFFF` | 512 MB | **SRAM** | On-chip SRAM (e.g., SRAM1, SRAM2, CCM RAM) + SRAM bit-banding |
| `0x4000_0000 – 0x5FFF_FFFF` | 512 MB | **Peripheral** | APB1, APB2, AHB1, AHB2, AHB3 peripheral registers + Peripheral bit-banding |
| `0x6000_0000 – 0x9FFF_FFFF` | 1 GB | **External RAM** | FSMC / FMC external SRAM, PSRAM, SDRAM, NAND/NOR |
| `0xA000_0000 – 0xDFFF_FFFF` | 1 GB | **External Device** | FSMC / FMC external device / memory-mapped peripherals |
| `0xE000_0000 – 0xE00F_FFFF` | 1 MB | **Private Peripheral Bus (PPB)** | Core registers: **NVIC**, **SCB**, **SysTick**, MPU, FPU, CoreSight debug/trace |
| `0xE010_0000 – 0xFFFF_FFFF` | ~511 MB | **Vendor Specific** | Implementation-defined system/debug space |

---

## STM32F4-Specific Memory Layout Highlights

While exact capacities vary by part number (e.g., STM32F407 / F411 / F446), interviewers frequently test these STM32 specifics:

* **Main Flash Memory (`0x0800_0000`):** Where application code and read-only constants (`.text`, `.rodata`) are programmed.
* **Boot Aliasing (`0x0000_0000`):** On reset, the Cortex-M4 fetches the initial **Stack Pointer (MSP)** from `0x0000_0000` and the **Reset Handler** address from `0x0000_0004`. STM32 uses `BOOT0`/`BOOT1` (or option bytes) to alias Main Flash (`0x0800_0000`), System Memory (ST factory UART/USB/CAN/SPI bootloader), or Embedded SRAM (`0x2000_0000`) to `0x0000_0000`.
* **SRAM Banks (`0x2000_0000`+):** Holds `.data` (initialized globals copied from Flash at startup), `.bss` (zero-initialized globals), **heap**, and **stack**. Some STM32F4 parts have **CCM (Core Coupled Memory)** SRAM (e.g., at `0x1000_0000` on STM32F407), which is tightly coupled to the CPU core—fast for code/stack, though typically **not accessible by DMA** (a classic interview gotcha).
* **Bus Matrix & Peripherals (`0x4000_0000`–`0x5FFF_FFFF`):** Peripherals hang off **AHB** and **APB1/APB2** buses. Each peripheral has a base address, and individual registers sit at fixed offsets from that base (e.g., `GPIOx->ODR`, `USARTx->SR`/`DR`).

---

## High-Yield Interview Concepts & Gotchas

1. **Bit-Banding (Cortex-M3/M4 feature):**
Maps each individual bit in a **1 MB bit-band region** (in SRAM `0x2000_0000–0x200F_FFFF` or Peripheral `0x4000_0000–0x400F_FFFF`) to a **32-bit word in a 32 MB bit-band alias region** (`0x2200_0000` or `0x4200_0000`). Writing `0` or `1` to the least significant bit of the alias word performs an atomic read-modify-write on that single bit—useful for concurrency/ISR safety without disabling interrupts. *(Note: Not present on Cortex-M0/M0+ or all Cortex-M7/M33 parts.)*
2. **Why `volatile` Is Mandatory for Memory-Mapped I/O:**
Peripheral registers can change asynchronously due to hardware (e.g., UART status flags, ADC conversion complete, hardware timers) or have side effects on read/write. `volatile` tells the compiler not to cache the value in a CPU register or optimize away "redundant" reads/writes.
3. **Endianness:**
STM32 / ARM Cortex-M operates in **little-endian** format by default (least significant byte at the lowest memory address).
4. **Startup Flow & Linker Script Connection:**
The **linker script (`.ld`)** defines `FLASH` and `RAM` origin addresses and lengths matching the memory map, and places `.isr_vector`, `.text`, `.rodata`, `.data` (LMA in Flash, VMA in SRAM), and `.bss`. During startup (`Reset_Handler`), the startup code copies `.data` from Flash to SRAM, zeroes `.bss`, configures clocks/FPU (`SystemInit`), and jumps to `main()`.
5. **Vector Table & VTOR:**
The interrupt vector table starts at the beginning of the code image (`0x0800_0000` when booting from Flash) and can be relocated at runtime using **SCB->VTOR** (Vector Table Offset Register)—essential for custom bootloaders jumping to an application image.