### 1. Register & Bitfield Manipulation (Hardware-Facing)

* **Extract, insert, and clear a multi-bit field:** Given a `uint32_t` register value, write helpers to read bits `[msb:lsb]` (e.g., bits 11:6) and write a new value into `[msb:lsb]` without disturbing surrounding bits or invoking shift UB.
* **Safe bitmask macros & alignment:** Write macros to set, clear, and toggle bits, plus align an address up or down to a power-of-two boundary (e.g., `ALIGN_UP(addr, align)` where `align` is a power of 2) without overflow bugs.
* **Bit-banding / bitmap allocator:** Implement `find_first_set` / `find_first_zero` across a `uint64_t` bitmap (used in resource/interrupt/DMA channel tracking) and explain how you handle multi-word boundaries.

### 2. Endianness, Byte Packing & Bit Ordering

* **32-bit / 64-bit endian swap:** Swap byte order (`0x12345678` -> `0x78563412`) using shifts and masks on unsigned types, and discuss when `__builtin_bswap32` / standard library helpers make more sense than hand-rolled shifts.
* **Bit reversal & bit rotations:** Reverse all 32 bits of a `uint32_t` (`ReverseBits`) and implement circular left/right bit shifts (`rotl` / `rotr`) that avoid shifting by `>= width` (undefined behavior in C).
* **Unaligned byte buffer to register:** Pack or unpack a `uint8_t` byte stream (e.g., a packet header or SPI/I2C frame) into structured fields without relying on unaligned pointer casts or compiler-specific bitfield layout assumptions.

### 3. Classic Bit Algorithms & Edge Cases

* **Count set bits (Hamming weight) & power-of-two checks:** Implement `popcount` using Brian Kernighan's trick (`x &= x - 1`) and check power-of-two (`x && !(x & (x - 1))`), including edge cases like `0` and `UINT32_MAX`.
* **Isolate / clear lowest set bit:** Use `x & -x` or `x & (x - 1)` on unsigned types and explain why doing signed arithmetic/shifts on negative numbers in C is risky.
* **Single / dual non-repeating elements:** Given an array where elements appear twice (or three times) except one or two unique values, find the unique value(s) in `O(n)` time and `O(1)` space using XOR and bit partitioning.

### 4. Lead-Level Follow-Ups They Will Probe

* **Signed vs. unsigned & UB:** Why should bit masks and shifts use `uint32_t` / `uint64_t` rather than `int` or `1 << 31`? What happens on right-shifting negative signed integers (`>>`)?
* **Bitfields vs. shift/mask:** Why do firmware leads often avoid C struct bitfields for hardware MMIO registers (endianness, bit ordering, read/write side effects, non-atomic read-modify-write)?
* **Read-modify-write hazards:** If a hardware status register has "write-1-to-clear" (W1C) bits, what happens if you do a naive `reg |= MASK`?

---

If you want, pick any one of these problems and write your C solution—I can review it like a firmware interviewer and throw lead-level edge cases at it.

[Firmware Engineer C Interview Questions](https://www.youtube.com/watch?v=JXH8Q8idHbI)

This video covers endianness swapping, counting set bits, and compiler-accelerated techniques that commonly come up in low-level firmware interviews.