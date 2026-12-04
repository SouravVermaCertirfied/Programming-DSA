## STM32 Firmware Bootloaders, Dual-Bank Updates & Rollback Protection — Interview Q&A

These questions focus on **system architecture, power-fail safety, update integrity, and recovery**—areas interviewers probe once you already know `VTOR`, `MSP`, and startup sections.

---

### 1. Power Loss During a Firmware Update

**Question:** What happens if power is cut mid-update while erasing or programming Flash, and how do you make firmware updates power-fail safe?

* **What interviewers look for:**
* **Risk:** Partially written or erased Flash leaves a corrupt/incomplete image; if the bootloader jumps to it blindly, the device bricks or loops in faults.
* **Design patterns:**
* **Staging / Dual-bank or Slot A/B:** Download/write the new image into a **staging slot** or **inactive bank** while the currently running image stays intact.
* **Atomic state/metadata commit:** Write/validate the image header (CRC/signature + version + state flag) **only after** the image payload is fully written and verified.
* **Pending / Trial boot:** Mark a newly flashed slot as `PENDING_VERIFY` on first boot; commit it to `CONFIRMED` only after self-tests/health checks pass, and revert on watchdog reset or failed boot count.





---

### 2. Dual-Bank Flash vs. Single-Bank + External Flash / Staging Slot

**Question:** Compare **dual-bank internal Flash** (like STM32 dual-bank parts) against **single-bank internal Flash + external SPI/QSPI Flash** for OTA/field updates.

* **What interviewers look for:**
* **Dual-bank internal Flash:**
* *Pros:* Fast execution/verification, no external memory chip BOM/pin cost, hardware bank-swap (`BFB2` / option byte bank swap on supported STM32 families) can simplify active/inactive bank selection.
* *Cons:* Cuts usable application Flash capacity roughly in half (or constrains partition sizing), and Flash sector erase/program times still matter.


* **Single-bank internal Flash + External Flash:**
* *Pros:* Preserves full internal Flash size for the active application and supports large images/assets.
* *Cons:* Extra BOM/pins, requires an external Flash driver/SPI/QSPI in the bootloader, and usually requires copying/verifying into internal Flash before execution (unless XIP/execute-in-place is supported).





---

### 3. Executing Flash Operations While Running from Flash

**Question:** On an MCU with a single Flash bank/controller, why can't you simply erase or program the Flash sector your code is currently executing from without care?

* **What interviewers look for:**
* When a Flash bank/array is busy erasing or programming, **instruction fetches (`I-Bus`) and literal/constant reads (`D-Bus`) from that same Flash array stall or fail** (bus stall / read-while-write restriction depending on silicon).
* **Mitigations:** Run Flash erase/write routines from **SRAM** (e.g., placed via a custom linker section), use a **dual-bank architecture** with Read-While-Write (RWW) where supported, or perform updates from a **dedicated bootloader** that doesn't touch its own Flash sectors.



---

### 4. Rollback Protection (Anti-Rollback / Monotonic Version Counter)

**Question:** Why is **rollback protection** needed even when images are signed or checksummed, and how do you implement it?

* **What interviewers look for:**
* **Why it's needed:** A valid older firmware image might contain a known **security vulnerability** or **hardware/protocol incompatibility** (e.g., an older sensor calibration or comms format). An attacker with physical/network update access—or a buggy update server—could downgrade the device to an older signed build unless prevented.
* **How to implement:**
* Embed a **security/firmware version number** inside signed metadata.
* Store a **monotonic version counter** in non-volatile storage that is hard to tamper with—such as **OTP (One-Time Programmable) fuses**, **write-protected/RDP-protected Flash sectors**, or **tamper/backup registers** (note: backup SRAM/RTC registers backed by VBAT usually don't survive full power loss unless paired with non-volatile storage, so interviewers will test whether you pick truly non-volatile storage).
* Reject any candidate image whose version is **less than** the stored minimum accepted version (except carefully controlled field/service recovery if explicitly permitted by policy).





---

### 5. Bootloader Security: Integrity vs. Authenticity

**Question:** What is the difference between using a **CRC32** and a **cryptographic signature** in a bootloader, and what are their trade-offs?

* **What interviewers look for:**
* **CRC32:** Detects **accidental corruption** (flashed bits flipped, noisy UART/CAN/SPI transfer, power glitch). It provides **zero security** against intentional tampering—anyone modifying the binary can recompute a matching CRC.
* **Cryptographic signature (e.g., ECDSA / Ed25519):** Verifies **authenticity and integrity**—proving the image came from a trusted signer and wasn't altered.
* **Trade-offs:** Crypto verification adds **code size (ROM)**, **RAM/stack** usage, and **boot time** (hundreds of milliseconds depending on curve/MCU clock). Often you compute a fast CRC/hash first and verify the signature over the image/manifest.



---

### 6. Watchdog & Boot Loop Prevention

**Question:** A new firmware update boots, enables interrupts, and then hangs inside a peripheral driver before feeding the watchdog. How does a bootloader/system prevent a permanent boot loop?

* **What interviewers look for:**
* Enable the **Independent Watchdog (`IWDG`)** early (it runs off its own dedicated LSI clock, making it resilient even if the main system clock/PLL hangs).
* Track a **boot attempt counter** in a non-volatile or retained status word alongside image state (`TRIAL` / `UNCONFIRMED`).
* If `IWDG` resets the MCU before the application marks the slot **healthy/confirmed**, increment the failure count; after $N$ failed boots (e.g., 3), **roll back** to the last known-good slot or hold in a safe recovery/bootloader mode.



---

### 7. Flash Sector Granularity & Linker Partitioning

**Question:** Why do STM32 bootloader and application partition boundaries align to **Flash sectors** (e.g., `0x0802_0000` on STM32F407 where Sector 5 starts at `0x0802_0000`) rather than arbitrary byte addresses like `0x0801_2345`?

* **What interviewers look for:**
* Flash **erasure happens at the sector (or page) level**, not individual bytes.
* If an application's start or end sits mid-sector, erasing that sector during an update could wipe part of the **bootloader**, **configuration/NV data**, or **adjacent slot**.
* Partition boundaries must align to **Flash erase sector boundaries** and match each image's linker script (`ORIGIN` and `LENGTH`).



---

### 8. Passing Boot Info / State Between Bootloader and Application

**Question:** How can a bootloader pass information—like reset reason, OTA status, or hardware board revision—to the application, and what happens to RAM during `Reset_Handler`?

* **What interviewers look for:**
* **Gotcha:** Remember that the application's `Reset_Handler` **zeroes `.bss` and copies `.data**`, which wipes normal global/static RAM variables!
* **Solutions:**
* Place a shared struct in a **`.noinit` RAM section** (excluded from `.bss` zeroing in the application's linker script, ideally with a magic word + checksum to detect cold-boot garbage).
* Use **RTC Backup Registers** (`RTC->BKPxR`) or **Flash/EEPROM** for data that needs to survive hardware resets or power cycles.
* Read MCU **reset flags** (`RCC->CSR` / `RCC_FLAG_*`) in firmware to see whether the last reset was power-on (`POR`), pin (`NRST`), software (`SFTRST`), or watchdog (`IWDG`/`WWDG`).