# What is Thumb bit ?

The **Thumb bit** (`bit 0` of a function address) is just a clever trick ARM uses when jumping to a function so the CPU knows to run in **Thumb** instruction mode.

### Why `bit 0` Is Free to Use as a Flag

In ARM Thumb / Thumb-2, instructions are **2 bytes** (16-bit) or **4 bytes** (32-bit) long and sit at **even addresses** in memory—like `0x0800C120`, `0x0800C122`, or `0x0800C124`.

Because every valid instruction starts at an even address, `bit 0` (the rightmost binary digit) of the real instruction address is always `0`:

* `0x0800C120` in binary ends in `...0000` (`bit 0 = 0`).

Since `bit 0` is never needed to pick an odd byte address for an instruction, ARM reuses `bit 0` inside **branch target values** as the **T-bit (Thumb state flag)**:

* **`bit 0 = 1` (odd number, e.g., `0x0800C121`):** Target is Thumb code. Keep the CPU in Thumb mode.
* **`bit 0 = 0` (even number, e.g., `0x0800C120`):** On older ARM cores that supported both ARM and Thumb modes, `0` meant switch to 32-bit ARM mode. On **Cortex-M**, the core **only** supports Thumb—so branching with `bit 0 = 0` triggers a **HardFault** / usage fault!

---

### What Happens During a Jump (`BX` / `BLX`)

Suppose `Reset_Handler` actually starts in Flash at `0x0800C120`:

1. **In the vector table / function pointer:** The value stored is `0x0800C121` (`0x0800C120 + 1`).
2. **CPU executes `BX R0` (where `R0 = 0x0800C121`):**
* Hardware checks `R0 & 1` (`bit 0`). It sees `1` -> Thumb mode is valid.
* Hardware clears `bit 0` (`addr & ~1UL`) -> gets `0x0800C120`.
* Hardware loads `0x0800C120` into the **Program Counter (`PC`)** and fetches the first instruction from `0x0800C120`.



---

### Two Practical Things to Remember on STM32F4

* **Your compiler and linker already set `+1` for you:** When you write `Reset_Handler` in C or assembly, the toolchain automatically puts the odd address (`+1`) into the vector table and into function pointers.
* **Watch out if you ever hardcode an address by hand:** If you ever test a jump with a raw address in code rather than reading it from the vector table, remember that function entry addresses on Cortex-M are odd (`+ 1`), while the actual bytes sitting at that Flash address start at the even address (`addr & ~1UL`).

---

It is needed because older ARM processors had **two different instruction sets** in the same CPU, and the hardware had to know which one to decode when jumping to a new address.

# The Historical Reason of Thumb bit : Two Instruction Sets in One Core

Classic ARM processors (like ARM7 and ARM9) supported two modes:

* **ARM mode:** Every instruction is a full **32 bits (4 bytes)** wide. Powerful, but takes more Flash space.
* **Thumb mode:** Most instructions are **16 bits (2 bytes)** wide (with some 32-bit Thumb-2 instructions). Smaller code size, saving expensive Flash memory on microcontrollers.

When your code called a function or returned from one, the CPU needed a fast way to know: *"Are the bytes at this target address 32-bit ARM instructions or 16-bit Thumb instructions?"* Putting that mode bit right inside `bit 0` of the branch address meant the CPU got **both** the target address and the instruction mode in a single register or vector entry without needing an extra instruction or extra memory word.

### Why It Still Exists on Cortex-M Even Without ARM Mode

ARM Cortex-M cores **dropped 32-bit ARM mode completely**—they only execute Thumb/Thumb-2 instructions. Yet ARM kept the `bit 0 = 1` rule on `BX` / `BLX` and in exception vector tables for **backward compatibility** with the ARM architecture's branch and exception rules.

So on an STM32F4:

* You never switch to 32-bit ARM mode (`bit 0 = 0` is invalid on Cortex-M).
* `bit 0 = 1` simply satisfies the Cortex-M hardware check that says *"this branch target is a valid Thumb entry point."*