STM32F4xx chips **do** have factory bootloader firmware in **System Memory** (ROM). That part is true.

The distinction is **how you talk to it**:

* **ST-LINK (SWD / JTAG)** bypasses that ROM bootloader completely. It connects straight to the **on-chip debug hardware** (CoreSight DAP / MEM-AP), which works even if the ROM bootloader is never entered or if the main Flash is completely blank.
* **System Memory ROM bootloader** only runs when the MCU boots with the **BOOT pins** set to boot from System Memory (for example, `BOOT0 = 1`, `BOOT1 = 0` on STM32F4), and you talk to it over serial/USB interfaces like **UART, USB DFU, or CAN**—not via ST-LINK SWD/JTAG.

In short: the ROM bootloader is there, it just isn't what ST-LINK talks to over SWD/JTAG.