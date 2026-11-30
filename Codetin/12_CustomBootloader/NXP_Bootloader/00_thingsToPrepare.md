### Startup & Early Hardware Init

1. What executes from the reset vector before `main()` is reached, and why is stack pointer initialization required before running C code?
2. How do early watchdog servicing and clock initialization behave in a bootloader compared to an application?
3. How do you detect and handle different reset causes (power-on reset, software reset, watchdog reset) inside the bootloader?

### Memory Map, Linker Script & Vector Table

4. How do you read a `.ld` linker script and `.map` file to verify flash boundaries for the bootloader, metadata/header, active application, and inactive/OTA slot?
5. Why is vector table relocation (such as updating `VTOR`) necessary when jumping from the bootloader to the application, and what happens if it is missed?
6. How does the bootloader find and validate the application entry point (such as the initial stack pointer and reset handler address) before branching?

### HSM & Secure Boot Integration

7. How does the bootloader coordinate with a Bosch HSM during secure boot to verify an application image's signature or hash?
8. Where do cryptographic keys, lifecycle states, and anti-rollback counters live, and how does a failure in any of these affect boot flow?
9. What happens if signature verification fails on the primary application image—what fallback, recovery, or safe-state options exist?

### Flashing, UDS Diagnostics & Update Flow

10. Walk through the typical UDS reprogramming sequence over CAN/CAN-FD or Ethernet (session control, security access, erase routine, download, transfer data, transfer exit, check routine).
11. How do you protect against power loss or communication drops mid-flash so the ECU is not left unbootable?
12. How do integrity checks and cryptographic verification fit into firmware updates before an image is marked valid?

### Jump Logic, De-Initialization & Failure Debugging

13. Which peripherals, interrupts, DMA channels, or timers should be de-initialized or disabled before jumping from bootloader to application, and why?
14. How does a running application request a jump or reboot back into bootloader reprogramming mode?
15. If a board immediately crashes or hard-faults right after the jump instruction to the application, what are the top causes and how do you debug them?

### Architecture & Career Framing

16. How do you explain your shift from HSM work into automotive bootloader development in an interview so it reads as a clear strength?
17. What trade-offs do you weigh when designing a single-bank versus dual-bank (A/B) bootloader architecture for an ECU?