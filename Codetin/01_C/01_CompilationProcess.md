## Compliation Process

**GNU** : Gnu Not Unix  
**Make** : This is a tool that can - build executable programs and libs via makefile script.  
**Compiler Flags** : These can be used to show all the intermediate file during the compilation.


`CIS_OH` :


```text
       [ main.c ]  ──────────────────> Source Code
           │
           ▼  PRE-PROCESSOR (gcc -E / cpp)
       [ main.i ]  ──────────────────> Preprocessed C Source
           │
           ▼  COMPILER (gcc -S / cc1)
       [ main.s ]  ──────────────────> Assembly Language
           │
           ▼  ASSEMBLER (gcc -c / as)
       [ main.o ]  ──────────────────> Object File (Machine Code)
           │
           ▼  LINKER (gcc -T custom_linker.ld / ld)  <-- Custom Linker Script
       [ main.elf ]  ──────────────────> Linked Binary / Executable
           │
           ▼  (objcopy / hex converter)
       [ main.hex ]  ──────────────────> Intel HEX File (Ready for Microcontroller)

```



---

### 1. Source Code (`.c`) $\rightarrow$ **Preprocessor** $\rightarrow$ Intermediate File (`.i`)

* **What happens:** The preprocessor (`cpp`) handles all directives starting with `#`. It strips out comments, expands `#define` macros, includes header files (like `#include <stdio.h>`), and handles conditional compilation (`#if`, `#ifdef`).
* **GCC command:** `gcc -E main.c -o main.i`

### 2. Intermediate File (`.i`) $\rightarrow$ **Compiler** $\rightarrow$ Assembly Code (`.s`)

* **What happens:** The compiler (`cc1`) analyzes the preprocessed C code for syntax and semantic correctness, optimizes it, and translates it into architecture-specific **assembly language** (e.g., x86, ARM, or AVR assembly).
* **GCC command:** `gcc -S main.i -o main.s`

### 3. Assembly Code (`.s`) $\rightarrow$ **Assembler** $\rightarrow$ Object File (`.o`)

* **What happens:** The assembler (`as`) translates the human-readable assembly instructions into raw **machine code** (binary instructions). The output is an object file containing relocatable machine code, but references to external functions (like `printf` or hardware register addresses) are still unresolved.
* **GCC command:** `gcc -c main.s -o main.o`

### 4. Object File (`.o`) $\rightarrow$ **Linker** $\rightarrow$ Executable / Binary (`.elf` or `.out`)

* **What happens:** The linker (`ld`) combines your object file(s) with precompiled library code (like standard libraries or startup code), resolves all symbol references, and assigns absolute memory addresses according to a linker script. For desktop apps, this produces an executable; for embedded systems, it typically produces an ELF file.  

* **GCC command:** `gcc main.o -o main.elf`  
* **GCC command with custom linker file:** `gcc main.o -T custom_linker.ld -o main.elf`  

### 5. Binary $\rightarrow$ **Objcopy / Hex Converter** $\rightarrow$ Intel HEX File (`.hex`)

* **What happens:** In desktop programming, the linker output is executed directly by the OS. However, for microcontrollers (like Arduino, PIC, or STM32), hardware programmers need a specific text-based format like **Intel HEX** or **Motorola S-record** (`.hex`) that encodes the binary data along with memory address metadata for flash memory burning.
* **Tool used:** `avr-objcopy` or `arm-none-eabi-objcopy`

---
---
