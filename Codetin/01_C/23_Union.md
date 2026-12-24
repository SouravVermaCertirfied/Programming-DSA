# Union in C


## What & Why

* **What:** A composite type where every member shares offset `0` in memory. Only one member holds a valid value at a time; writing to one member overwrites the shared bytes.
* **Why:** Cuts memory and cache footprint for mutually exclusive states (tagged unions), and gives a typed view over shared raw bytes or registers.
> endianness and bit-order are not the same thing. 

---

### One-Sheeter

| Dimension | Key Rule | Interview One-Liner |
| --- | --- | --- |
| **Offset** | Every member starts at offset `0` | `&u == &u.a == &u.b` (distinct pointer types) |
| **Size** | Largest member size, rounded up to alignment | `sizeof(union)` is a multiple of `_Alignof(union)` |
| **Alignment** | Max alignment of all members (`_Alignof`) | Governs array spacing and hardware alignment |
| **Initialization** | First member by default, or one designated member | `union U u = { .f = 1.0f };` |
| **Copy (`=`)** | Copies all `sizeof(union)` bytes | Can copy uninitialized or inactive bytes |
| **Bit-fields** | Bit order is implementation-defined | Avoid for cross-platform wire/MMIO; use shifts/masks |

---

### High-Yield Concepts

* **Tail padding in arrays:** Even if `max(sizeof)` is `10` bytes, a `4`-byte aligned member forces `sizeof(union)` to `12` bytes so `arr[i]` stays aligned.
* **Type punning vs. strict aliasing:** Casting pointers like `*(uint32_t *)&f` violates strict aliasing and can break under `-O2`/`-O3`. Use `memcpy(&dst, &src, sizeof dst)`—compilers inline it cleanly with zero aliasing UB.
* **Tagged unions (`struct` + `enum` + `union`):** A raw union cannot tell you which field is active. Store a tag alongside it, write the payload first, and set the tag last.
* **Endianness:** Little-endian places LSB at the lowest address; big-endian places MSB at the lowest address. Byte-array overlays flip meaning across architectures.

---

### Important Interview Notes

* **No flexible array member (`[]`) alone** inside a union.
* **Do not use `memcmp`** to compare unions or structs—padding and inactive member bytes can be indeterminate.
* **Use `volatile` + proper barriers** for hardware registers; `volatile` prevents elision, not ordering issues.

---

Bit-fields inside a union look like a clean way to map a 16-bit or 32-bit word to named flags and subfields—until you compile on another ABI, switch endianness, or cross a storage-unit boundary.

---

## More on bit ordering

### 1. Bit Order Within a Storage Unit Is Implementation-Defined

C does **not** specify whether bit-fields pack from **least-significant bit (LSB) to most-significant bit (MSB)** or **MSB to LSB** inside an underlying storage unit (`int`, `unsigned int`, `uint32_t`).

```c
#include <stdint.h>

union Flags16 {
    uint16_t raw;
    struct {
        uint16_t a : 2;
        uint16_t b : 6;
        uint16_t c : 8;
    } fields;
};

```

* On an **LSB-first bit-field ABI** (common on x86/ARM targets), `a` occupies bits `0..1`, `b` occupies bits `2..7`, and `c` occupies bits `8..15`.
* On an **MSB-first bit-field ABI**, `a` can sit at the top of the allocation unit instead.

---

### 2. Endianness vs. Bit-Field Packing (They Are Not the Same Thing) ☢️☢️☢️

Interviewers often test whether you confuse **byte order (endianness)** with **bit packing order**:

* **Endianness** governs how multi-byte integers are ordered across byte addresses in memory (little-endian puts the least significant byte at the lowest address; big-endian puts the most significant byte at the lowest address).
* **Bit-field layout** governs how bits are placed inside the compiler's chosen allocation unit.
* Even on two **little-endian** CPUs, different ABIs or compilers can pack bit-fields differently; conversely, swapping endianness on a multi-byte `raw` value shifts which bytes hold which bits.

---

### 3. Storage-Unit Boundaries, Padding, and Signedness Traps

* **Boundary crossing:** If a bit-field would cross the boundary of its underlying storage unit (for instance, a 12-bit field when only 8 bits remain in a `uint16_t` unit), compilers either pack it into the next unit or pad to the next boundary depending on the ABI.
* **Signed bit-fields:** `int x : 1` has **1 sign bit and 0 value bits**—its valid values are `0` and `-1`, not `0` and `1`. Always use `unsigned int` or fixed-width unsigned types (`uint8_t`, `uint16_t`, `uint32_t` where supported) for flags and unsigned counters.
* **No address-of operator:** You cannot take `&u.fields.a` because bit-fields are not guaranteed to sit at addressable byte boundaries.
* **Read-modify-write hazards:** Writing one bit-field in a shared word often compiles to a **load-modify-store** sequence on the full underlying word. If another thread or hardware DMA/interrupt touches adjacent bits in that same word concurrently without synchronization or atomic operations, data races or lost updates can happen.

---

### 4. Interview-Safe Pattern: Shifts & Masks vs. Bit-Fields

For **wire protocols**, **file formats**, and **portable hardware drivers**, senior C engineers generally prefer explicit masks and shifts over bit-fields inside unions:

```c
#include <stdint.h>

#define CTRL_ENABLE_MASK   (1u << 0)
#define CTRL_MODE_SHIFT    1u
#define CTRL_MODE_MASK     (0x7u << CTRL_MODE_SHIFT)

static inline uint32_t ctrl_get_mode(uint32_t reg) {
    return (reg & CTRL_MODE_MASK) >> CTRL_MODE_SHIFT;
}

static inline uint32_t ctrl_set_mode(uint32_t reg, uint32_t mode) {
    return (reg & ~CTRL_MODE_MASK) | ((mode << CTRL_MODE_SHIFT) & CTRL_MODE_MASK);
}

```

When bit-fields *are* used (for example, inside a tightly scoped internal driver where the toolchain and target ABI are fixed), teams typically guard assumptions with `_Static_assert` checks on `sizeof` and known test values.

## More on ALignment 

**Memory alignment** means an object of type `T` with alignment requirement `A` must be placed at a memory address that is a multiple of `A` (`address % A == 0`). For a **union**, all members sit at offset `0` from the union's start address, so the union's alignment is the **maximum** alignment across all its members, and its `sizeof` is rounded up to a multiple of that alignment.

As shown in the comparison above, a `struct` separates fields with padding gaps while a `union` overlays members onto a single shared block sized to the strictest alignment and largest member.

---

### 1. Why Hardware & ABIs Care About Alignment

* **Memory bus & cache line geometry:** CPUs typically read and write memory in aligned words or cache lines (for example, 4-byte or 8-byte words, 64-byte cache lines). An aligned access hits a single natural boundary; a misaligned access may require two memory transactions, shifting/masking instructions, or a cross-cache-line fetch.
* **Faults vs. penalties:** Some architectures (like many ARM/RISC/strict-alignment targets or certain SIMD/atomic instructions) trigger a bus error or alignment fault on unaligned access. Even on architectures that tolerate unaligned loads/stores (like x86), crossing a cache line or page boundary degrades throughput and can break atomicity guarantees.
* **ABI contracts:** Function calling conventions, struct/union layout rules, and `sizeof` / `_Alignof` values are fixed by the target **Application Binary Interface (ABI)** (such as System V AMD64 or AAPCS64).

---

### 2. How Alignment and `sizeof` Work for Unions

1. **Union alignment (`_Alignof(union U)`):** Equal to the maximum alignment among all members (unless explicitly tightened or raised via `_Alignas` / attributes, within ABI limits).
2. **Union size (`sizeof(union U)`):** At least `max(sizeof(member_i))`, then rounded up to the next multiple of `_Alignof(union U)`.

```c
#include <stdalign.h>
#include <stdio.h>

union PaddedUnion {
    char name[10]; // size 10, alignof 1
    int  id;       // size 4,  alignof 4
};

int main(void) {
    // max size = 10, alignof = 4 -> rounded up to 12
    printf("sizeof = %zu, alignof = %zu\n",
           sizeof(union PaddedUnion), alignof(union PaddedUnion));
    return 0;
}

```

**Why tail padding matters:** Suppose you allocate `union PaddedUnion arr[2]`. If `sizeof` were `10` with alignment `4`, `arr[0]` at address `0x1000` would place `arr[1]` at `0x100A`, which is **not** divisible by `4`—breaking `arr[1].id`'s alignment. Rounding `sizeof` to `12` places `arr[1]` at `0x100C`, keeping every element aligned.

---

### 3. Unions Inside Structs (and Structs Inside Unions)

In senior interviews, watch how alignment cascades across nested types:

* **Union inside a struct:** The struct treats the union like any other member—it advances the current offset up to a multiple of `_Alignof(union U)`, places the union, and later pads the struct's total size to a multiple of the struct's overall alignment (which includes `_Alignof(union U)`).
* **Struct inside a union:** The union's alignment is at least the struct's alignment, and its size is at least the struct's padded size. Even if another member of the union is smaller, the union must reserve enough space for the largest member.

---

### 4. Over-Alignment, Under-Alignment, and Packed Trap

* **Raising alignment (`_Alignas`):** Using `_Alignas(64)` (for example, to avoid false sharing on a cache line) increases the alignment requirement and rounds `sizeof` up to a multiple of `64`. Be careful with dynamic allocation: standard `malloc` guarantees alignment suitable for any standard object type (`max_align_t`), whereas over-aligned types in C11+ may require `aligned_alloc` (with size a multiple of alignment) or platform-specific allocators.
* **Lowering alignment / packed structs:** Marking an inner struct or union with `__attribute__((packed))` removes padding and can drop its alignment to `1`. Dereferencing a pointer to a misaligned member inside a packed layout is a classic source of **undefined behavior** and **unaligned access faults**—copy into a properly aligned local variable with `memcpy` instead of taking or dereferencing a misaligned typed pointer.