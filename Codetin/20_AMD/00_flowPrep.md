# List

1. 90 mins protocol, you are given a refernece sheet and stm32f4xx, impelmement a simple driver for tx and rx for the following protocol, talk about advantanges, disadsvantes, trade off and speed limitations:
    - UART
    - I2C
    - SPI
1B Implement simple:
    - timers for the mcu (example of timeers that you use on )
    - interrupts for the mcu 
2. Talk us through the features of microcontroller that you worked on, inlcude things like pheriphers, timers, bus, their speed what is hanging to which peripheral :
    - NXP s32k3
    - renesas rh850

3. Considering 


---
---

Here is a complete, one-shot mock interview tailored to **AMD Job #94423: Lead Security Firmware Engineer (Bengaluru)**. It covers low-level firmware, hardware security, peripherals/debugging, and lead-level ownership.

---

### 1. Bootloader, Secure Boot & Low-Level Firmware (C & Assembly)

* **Chain of Trust:** Walk through a multi-stage boot sequence from ROM/BL1 to an RTOS or OS kernel. Where do signature verification and key validation happen at each stage, and how do you handle rollback protection?
* **C & Assembly Boundaries:** When writing startup/reset handlers in assembly before C runtime initialization, what processor state (stack, caches, MMU/MPU, exception vectors) must be set up first, and how do you safely pass data or context from assembly to C?
* **Bare Metal vs. RTOS:** When designing security firmware, how do you decide between bare-metal execution and an RTOS? What trade-offs come up around interrupt latency, memory isolation, and attack surface?
* **IP Initialization:** How do you sequence hardware IP initialization during early bring-up so sensitive security blocks or memory regions are locked down before untrusted masters can access them?

---

### 2. Security Concepts, Root of Trust & Cryptography

* **Root of Trust (RoT):** Explain what establishes a hardware Root of Trust. How do immutable fuses/OTP, cryptographic keys, and access policies work together so a compromised firmware image cannot forge its own identity?
* **Symmetric vs. Asymmetric Crypto in Firmware:** Where do you use asymmetric signatures versus symmetric authentication/encryption during boot, firmware updates, and runtime operations? How do performance and code/key size constraints influence those choices on embedded cores?
* **Side-Channel & Fault Awareness:** What practical risks exist in cryptographic or boot code on embedded targets (such as timing leaks, uninitialized buffers, or skipped checks), and how do you structure defensive code and validation?

---

### 3. Peripherals, Drivers & Hardware Bring-Up

* **Serial & Flash Interfaces:** You are bringing up a board over **UART**, **I2C**, **SPI**, or **QSPI**. How do you debug a peripheral that fails during early firmware execution—for example, a QSPI flash read returning garbage or an I2C bus hanging?
* **DMA & Memory Coherence:** If a peripheral or cryptographic engine uses DMA while caches are active, what cache-coherency or alignment bugs can occur, and how do you prevent corrupt reads/writes or stale descriptors?
* **Driver vs. Security Firmware:** What belongs inside a low-level driver or security firmware service versus higher-level software, and how do you keep interfaces clean and auditable?

---

### 4. Firmware Debugging & Tooling

* **Silent Boot Failures:** A new firmware build fails silently before UART logs are initialized. Walk through your step-by-step debugging workflow using a hardware debugger/JTAG, register/memory inspection, or trace tools.
* **Heisenbugs & Timing Issues:** How do you isolate an intermittent failure that disappears when you add print statements or halt execution with a debugger?
* **Git/Gerrit Workflows:** In a team using Git and Gerrit for security-sensitive firmware, how do you structure patches, enforce thorough peer review, and trace regressions across branches or customer customizations?

---

### 5. Lead Responsibilities, Feasibility & Stakeholder Alignment

* **Feasibility Studies:** When a customer or internal team requests a new security feature or custom product adaptation on a tight timeline, how do you run a quick feasibility study to test hardware limits, schedule risk, and security impact before committing?
* **Stakeholder & Delivery Ownership:** You are accountable for planning, tracking, and delivering firmware commitments across hardware, silicon/IP, software, and external/customer teams. How do you handle mid-cycle requirement changes or unresolved silicon/hardware blockers without letting quality slip?
* **Mentoring & Code Standards:** As a Lead engineer, how do you mentor junior and mid-level firmware engineers on debugging discipline, threat awareness, and clean C/assembly practices during daily reviews?

---