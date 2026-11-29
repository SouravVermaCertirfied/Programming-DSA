# Structure Padding: Intuition, Hardware Reality, and an STM32F4 Walkthrough

## What Is Padding?

**Structure padding** is the extra, unused space (padding bytes) a compiler inserts inside a `struct`—between fields and sometimes at the very end—so that every field sits at a memory address that matches its **natural alignment** (typically a multiple of its size in bytes, like 2 for a 16-bit type, 4 for a 32-bit `int`/`uint32_t`, or 8 for a 64-bit `double`/`uint64_t`).

In intuitive terms, memory isn't just an endless tape of single-byte cubbies that the CPU treats identically; the hardware moves data across buses and memory controllers in organized chunks and byte lanes. Padding is the compiler's way of lining up your struct's fields with those natural boundaries instead of cramming them back-to-back with gaps.

---

## What Happens If Padding Is Not Done?

Here is the intuition behind what goes wrong when a multi-byte variable isn't aligned to a natural boundary—along with two important technical corrections to keep your mental model sharp:

* **A processor cannot read a single *bit* directly from RAM**, and wide buses/caches move data in multi-byte chunks (such as 32-bit words on a 32-bit AHB bus or multi-byte cache lines). However, buses like AHB also carry transfer-size signals (byte, halfword, word) and byte lanes, so an *aligned* single byte (`LDRB`) or halfword (`LDRH`) can be transferred directly. The real trouble starts when a **multi-byte value crosses a natural alignment boundary**.
* **Extra work can come from *either* hardware or the compiler:** When a value straddles a boundary, it cannot be fetched or stored as one clean aligned word in a single step. Depending on the architecture, compiler flags, and instruction type, **either the CPU hardware splits the access into multiple bus transactions** or **the compiler emits extra instructions** (such as multiple smaller loads plus shifts and bitwise ORs) to read the pieces and assemble the value.

When padding is skipped (for example, using `__attribute__((packed))`), you get:

1. **More bus transactions or extra instructions:** One logical read or write can turn into multiple bus transfers or a sequence of smaller loads, shifts, and masks—slowing execution and adding bus traffic.
2. **Loss of atomicity:** A split transfer across a boundary isn't atomic; an interrupt handler or another bus master (like DMA) can step in between the pieces.
3. **Faults on strict instructions:** While some single-word loads/stores can be split in hardware on certain cores, multi-word/double-word instructions or exclusive operations can fault if unaligned.

---

## How Padding Solves It

By inserting padding bytes so each field starts at its natural boundary—and adding **trailing padding** at the end of the struct so `sizeof(struct)` is a multiple of the struct's largest alignment requirement:

* **Each field lands on a clean boundary:** A 32-bit field lands on an address divisible by 4, and an 8-byte field lands on an address divisible by 8, allowing a single aligned transfer instead of a boundary-crossing split.
* **Arrays of structs stay aligned too:** Because trailing padding rounds the struct size up to its alignment multiple, every element in `struct Packet pkt[10]` starts at a properly aligned address—not just `pkt[0]`.
* **Compiler code stays simpler and faster:** Knowing the exact alignment of every member lets the compiler emit straightforward load/store instructions without defensive byte-by-byte assembly workarounds.

---

## Real-World Example: STM32F4xx

Let's trace this on an **STM32F4xx** microcontroller (ARM **Cortex-M4F** core with a **32-bit multi-layer AHB bus matrix** and SRAM1 starting at `0x20000000`).

Suppose we have a 1-byte flag followed by a 4-byte value:

```c
#include <stdint.h>

// Naturally padded (8 bytes total)
struct PaddedData {
    uint8_t  flag;   // 0x20000000 (1 byte)
                     // 0x20000001..0x20000003: 3 bytes padding
    uint32_t value;  // 0x20000004 (4 bytes, aligned to 4)
};

// Packed / unpadded (5 bytes total)
struct __attribute__((packed)) UnpaddedData {
    uint8_t  flag;   // 0x20000000 (1 byte)
    uint32_t value;  // 0x20000001..0x20000004: 4 bytes, crosses 0x20000004 boundary!
};

```

### 1. Reading `value` in `PaddedData` (Aligned)

`value` sits at `0x20000004`, which is a multiple of 4. The compiler emits a single 32-bit word load:

```asm
ldr r0, [r0, #4]
bx  lr

```

Because `0x20000004` is naturally aligned, the Cortex-M4's **S-Bus** (System Bus) can carry out a single clean 32-bit AHB word transfer through the AHB bus matrix to SRAM1 (subject to normal bus arbitration/wait states).

### 2. Reading `value` in `UnpaddedData` (Unaligned)

Here `value` starts at `0x20000001` and spans across `0x20000004`—straddling two 4-byte word regions. How STM32F4 handles this shows the exact hardware-vs.-compiler distinction:

* **With default Cortex-M4 unaligned support (`-munaligned-access` and `CCR.UNALIGN_TRP = 0`):**
The compiler still emits a single instruction:
```asm
ldr r0, [r0, #1]
bx  lr

```


However, **the Cortex-M4 hardware** sees that `0x20000001` crosses a 4-byte boundary and decomposes that single `LDR` into **multiple smaller aligned AHB bus transactions** across the boundary, then reassembles the 32-bit word in `r0`. One instruction in code becomes multiple bus beats on the STM32F4 interconnect—creating extra AHB traffic that can contend with **DMA1/DMA2** transfers on SRAM and breaking atomicity.
* **With `-mno-unaligned-access` (or when targeting a mode/region where unaligned loads aren't emitted directly):**
**The compiler** steps in and generates multiple instructions—loading individual bytes (`LDRB`) and shifting/combining them (`LSL` + `ORR`) to reconstruct the 32-bit `value` in `r0`. That turns one logical read into several instructions, increasing Flash code size and CPU cycles.
* **What if double-word or multiple-register instructions are used (`LDRD`, `STRD`, `LDM`, `STM`)?**
Unlike single `LDR`/`STR` or `LDRH`/`STRH`, the Cortex-M4 **does not** split unaligned `LDRD`/`STRD`/`LDM`/`STM` accesses in hardware—they trigger a **UsageFault** (often escalating to a **HardFault**). Keeping fields padded prevents these subtle traps while keeping STM32F4 bus traffic clean and predictable.