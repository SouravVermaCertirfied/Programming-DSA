# POR

When an **STM32F4xx** microcontroller experiences a **Power-On Reset (POR)**, hardware and startup code work together to set up memory and clocks before your `main()` function runs.

### 1. Power Stabilization & Reset Release

* Supply voltage (`VDD`) rises and passes the POR threshold.
* The internal reset signal holds the core and peripherals in a known default state until power stabilizes.
* The CPU defaults to the internal **16 MHz HSI** (High-Speed Internal) RC oscillator as the initial clock source.

### 2. Boot Source Selection (Memory Aliasing)

* Hardware samples the **BOOT0** pin (and option bytes) to select where to boot from:
* **Main Flash** (`0x0800 0000` — normal application mode)
* **System Memory** (ST's built-in bootloader for UART/USB DFU/SPI/I2C flashing)
* **Embedded SRAM** (`0x2000 0000` — typically used during debugging/RAM execution)


* The selected region is mapped (aliased) to address `0x0000 0000` so the ARM Cortex-M4 core can read its startup vectors immediately.

### 3. Initial Stack Pointer (MSP) & Reset Vector Fetch

* The Cortex-M4 reads the first two 32-bit words from the start of the vector table:
* **Word 0 (`0x0000 0000`):** Loaded into the **Main Stack Pointer (MSP)** (typically the top of SRAM).
* **Word 1 (`0x0000 0004`):** Loaded into the **Program Counter (PC)**, jumping straight to `Reset_Handler` in the startup file (`startup_stm32f4xx.s`).



### 4. Early Hardware & Clock Setup (`SystemInit()`)

* `Reset_Handler` calls `SystemInit()` (in `system_stm32f4xx.c`).
* This configures the **FPU** (Floating-Point Unit) access if enabled, sets the vector table offset (`SCB->VTOR`), and adjusts Flash wait states/caches as needed.

### 5. C Runtime Initialization (`.data`, `.bss`, C++ / `libc`)

* **`Reset_Handler` (or C runtime startup)** copies initialized global/static variables (`.data` section) from **Flash** to **SRAM** so they hold their initial values in writable RAM.
* Zero-initialized and uninitialized global/static variables (`.bss` section) in **SRAM** are cleared to `0`.
* Standard C/C++ library initialization runs if present (such as `__libc_init_array` for constructors/runtime setup).

### 6. Jump to `main()`

* Execution branches to `main()`, where your application code (and any custom PLL/high-speed clock configuration) takes over. 