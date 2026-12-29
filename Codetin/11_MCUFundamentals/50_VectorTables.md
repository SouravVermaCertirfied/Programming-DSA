# Vector Table

The **vector table** is a lookup table of **32-bit addresses** (or handler pointers) stored in memory that tells the processor where to jump when **reset**, a **system exception**, or a **peripheral interrupt** occurs.

Instead of forcing software to poll peripherals or manually inspect interrupt flags from a single entry point, hardware indexes into this table using the **exception/IRQ number** and automatically branches to the corresponding **Interrupt Service Routine (ISR)**.  

## Exmaple of a Vector table from Stm32f4xx

```ruby
g_pfnVectors:
  .word  _estack
  .word  Reset_Handler

  .word  NMI_Handler
  .word  HardFault_Handler
  .word  MemManage_Handler
  .word  BusFault_Handler
  .word  UsageFault_Handler
  
  ...goes on
```
> - The value of _estack is ususally the end of RAM. because the Stack grows from high memory to low memory.  
> The Reset_Handler has value (reset handler address + 1). Due to thumb bit.

## Relocation

Vector Table Relocation feature provides a programmable register called the Vector Table Offset Register (`VTOR`).

Lets make example to relocate vector table: 
  - we create a vector table in assmebly file (not showing below images)
  - add it in the linker 
  - and then in c file we switch using VTOR 

**Linker file**
```c
SECTIONS
{
  .isr_vector : ALIGN(512)
  {
    . = ALIGN(512);
    KEEP(*(.isr_vector))
    . = ALIGN(512);
  } > FLASH

  .isr_vector_alt : ALIGN(512)
  {
    . = ALIGN(512);
    KEEP(*(.isr_vector_alt))
    . = ALIGN(512);
  } > FLASH

    .isr_vector_ram : ALIGN(512)
  {
    . = ALIGN(512);
    KEEP(*(.isr_vector_ram)) 
    . = ALIGN(512);
  } > RAM // ☢️☢️ see how this is mapped to ram
}

```

**C Snippet**
```c

if(i == 0)
  {
    SCB->VTOR = (uint32_t)vector_table;
    __DSB();
    __ISB();
  }
if(i == 1)
  {
    SCB->VTOR = (uint32_t)vector_table_alt;
    __DSB();
    __ISB();
  }
if(i == 2)
  {
    SCB->VTOR = (uint32_t)vector_table_ram;
    __DSB();
    __ISB();
  }

```

## Relocation to a RAM address

- VT is moved to RAM in those cases when you need to change the handle function int the vector table during run time.
- When initializing the startup code, it is necessary to copy this table from Flash to RAM. This is because RAM does not retain data after a reset.
```c
void init_vector_table_alt(void)
{
    memcpy((void*)vector_table_alt_ram, (const void*)vector_table_alt_flash, sizeof(vector_table_alt_flash));
}
```
- In the reset handler you should add the function `init_vector_table_alt` in the asm files so that the vector table is copied.
- later in c files you can change the values of the reset handler functions
```c
SCB->VTOR = (uint32_t)vector_table_alt_ram; // relocates the vector table
__DSB();
__ISB();
vector_table_alt_ram[15] = (void*)SysTick_Handler2; // change value of the function
__DSB();
__ISB();
vector_table_alt_ram[15] = (void*)SysTick_Handler3; // changes value of the function
__DSB();
__ISB();
```

## When VTOR is not supported in the uC

- Eg in cortex M0, the uC does not has a VTOR.
- then we can create a handler dispatcher. 
- After the interruption, it will go to the function that is declared in the vector table, but from that function we can redirect to the selected handler.

## `.weak` in vector tables

- In a vector table, .weak (or __attribute__((weak)) in C/C++) marks an interrupt handler symbol so that a strong definition elsewhere overrides it during linking, while an unused interrupt still links cleanly to a default/dummy handler instead of failing with an "undefined reference" error.
- If a peripheral interrupt line ever fires when you did not write a strong handler, the weak symbol ensures the vector table still points to a known, deterministic fallback (such as an infinite loop or fault handler) instead of leaving a missing symbol or jumping to an unintended address.
- Startup files commonly define ISRs as `__attribute__((weak))` aliases pointing to a `Default_Handler` (often an infinite loop) so you only override the interrupts you actually use.

## Trampoline
Beyond the scope of this text.



## High-Yield Interview Gotchas

* **Thumb bit (`bit 0 = 1`) on handler addresses:** Cortex-M cores only execute Thumb instructions. Every code entry in the vector table (Reset, NMI, Faults, IRQs) must have bit 0 set to `1`—the toolchain/linker does this automatically for `.thumb_func` / C functions, while raw hand-crafted assembly constants can easily miss it and fault.