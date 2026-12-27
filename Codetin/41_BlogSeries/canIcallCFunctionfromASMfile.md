# Can i call a c function from asm file ?

Yes, you can call a C function from an assembly (`.asm` or `.s`) file. You just have to declare the C function as external in assembly, pass arguments according to your target platform's **calling convention**, and link the assembled object file with the compiled C object file.

---

### How It Works

1. **Declare the symbol as external** in assembly (`extern add_nums` in NASM/MASM, or `.extern add_nums` / `.globl` in GAS) so the linker resolves it to the C function.
2. **Follow the calling convention** for your architecture and OS (which registers or stack slots hold arguments, who cleans up the stack, and which registers must be preserved).
3. **Preserve callee-saved registers** (`rbx`, `rbp`, `r12`–`r15` on System V x86-64) if your assembly code uses them before calling into C.
4. **Align the stack** (on 64-bit System V / macOS x86-64, the stack pointer `rsp` must be 16-byte aligned right before a `call` instruction).
5. **Read the return value** from the return register (`eax`/`rax` on x86/x64, `w0`/`x0` on ARM64).

---

### Example: x86-64 Linux (NASM + GCC)

#### 1. C function (`math_helper.c`)

```c
int add_values(int a, int b) {
    return a + b;
}

```

#### 2. Assembly caller (`caller.asm`)

On System V AMD64 (Linux/macOS x86-64), the first two integer arguments go in `rdi` and `rsi`, and the return value comes back in `eax`.

```nasm
global main
extern add_values
extern printf

section .data
    fmt db "Result: %d", 10, 0

section .text
main:
    sub rsp, 8          ; Keep 16-byte stack alignment before call

    mov edi, 6          ; 1st arg: a = 6
    mov esi, 7          ; 2nd arg: b = 7
    call add_values     ; returns 13 in eax

    mov edi, fmt        ; 1st arg to printf: format string
    mov esi, eax        ; 2nd arg to printf: result
    xor eax, eax        ; 0 vector registers used (variadic ABI requirement)
    call printf

    add rsp, 8
    xor eax, eax        ; return 0 from main
    ret

```

#### 3. Assemble, link, and run

```bash
nasm -f elf64 caller.asm -o caller.o
gcc -c math_helper.c -o math_helper.o
gcc caller.o math_helper.o -o app -no-pie
./app

```

---

### Key Calling Convention Differences

| Architecture / OS | First Integer Args | Return Register | Notes |
| --- | --- | --- | --- |
| **x86-64 Linux / macOS** (System V) | `rdi`, `rsi`, `rdx`, `rcx`, `r8`, `r9` | `rax` / `eax` | Stack must be 16-byte aligned before `call` |
| **x86-64 Windows** (MSVC / MinGW) | `rcx`, `rdx`, `r8`, `r9` | `rax` / `eax` | Requires 32-byte "shadow space" on stack before `call` |
| **ARM64** (Linux / Apple Silicon) | `x0`, `x1`, `x2`, `x3`, `x4`, `x5`, `x6`, `x7` | `x0` / `w0` | Apple Silicon prepends `_` to C symbol names |

---

### Common Pitfalls

* **Name mangling / leading underscores:** C functions on Linux/Windows ELF/PE usually have no leading underscore, whereas macOS/Mach-O often prefixes C symbols with `_`. Also, if the C implementation is compiled as C++, wrap the declaration in `extern "C"` so C++ name mangling doesn't break linking.
* **Stack misalignment (`SIGSEGV`):** Pushing an odd number of 8-byte values onto the stack without compensating can misalign `rsp` before calling C library functions (like `printf`), causing crashes inside SSE/XMM instructions.
* **Clobbered caller-saved registers:** Registers like `rax`, `rcx`, `rdx`, `rsi`, `rdi`, `r8`–`r11` on System V x86-64 may be overwritten by the C function—save anything you still need in callee-saved registers or on the stack before `call`.