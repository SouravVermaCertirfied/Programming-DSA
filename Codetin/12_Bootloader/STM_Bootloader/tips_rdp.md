# Read Out Protection

On ARM Cortex-M7 microcontrollers (most commonly seen in ST's **STM32F7** and **STM32H7** families), **RDP** stands for **Readout Protection**. It is a silicon-level flash security feature configured via **option bytes** to stop external attackers from dumping your firmware or reading protected memory over a debug interface (SWD/JTAG) or system bootloader.

Note that ARM defines the Cortex-M7 core architecture (ARMv7E-M), while each chip vendor implements flash protection registers and option bytes around it—so RDP levels and exact behaviour belong to the MCU's flash/security controller.

---

### How the RDP Levels Work

On classic Cortex-M7 devices like the STM32F7 and STM32H7, RDP has three main levels:

| Level | Option Byte Value | Debug (SWD/JTAG) & Bootloader Access | CPU Execution from User Flash | Reversibility |
| --- | --- | --- | --- | --- |
| **Level 0** | `0xAA` | Full read, write, and erase allowed. | Normal operation. | Default state; move up to Level 1 or Level 2. |
| **Level 1** | Any value other than `0xAA` or `0xCC` | Reading flash/protected SRAM via debugger or RAM/bootloader boot is blocked (triggers a bus fault/error). | Allowed when booting from user flash. | Dropping back to Level 0 triggers a **mass erase** of user flash (and backup SRAM where applicable). |
| **Level 2** | `0xCC` | Debug ports (JTAG/SWD/trace) and system bootloader/RAM boot are locked out; option bytes are frozen. | Allowed when booting from user flash. | **Permanent** on standard parts—cannot be regressed or unlocked. |

---

### Practical Pitfalls and Companion Protections

* **Test Level 2 carefully:** Because Level 2 (`0xCC`) permanently locks debug and option bytes on standard parts, enabling it on a prototype or development board can brick the chip for further debugging or reflashing.
* **Regressing from Level 1 wipes flash:** If you set Level 1 during development and later switch back to Level 0 to debug, expect a full mass erase of protected flash contents.
* **RDP alone is not full security:** RDP prevents external read-out, but does not by itself stop a buggy or compromised firmware image running on the CPU from overwriting flash or leaking secrets. Pair it with **WRP** (Write Protection) to block accidental/malicious sector erases, and **PCROP** (Proprietary Code Readout Protection) where supported to protect specific code regions.

## How read the value of RDP ?
- you can do it either by reading out the address by checking in the data sheet.
- or using the HAL API