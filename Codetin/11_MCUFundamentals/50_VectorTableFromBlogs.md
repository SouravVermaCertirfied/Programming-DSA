# Vector tables

- A architecture specific data structure, through which process can know where to jump when asynchronous events like (resets, execptions, hardware interrupts) occur.
- Vector tables serve as entry points for such events.

---

Good article on VT:
- ["Dynamic Control of ARM Cortex-M Interrupts Through Vector Tables" by Nicolai Levinet on Medium](https://medium.com/@levinet.nicolai/dynamic-control-of-arm-cortex-m-interrupts-through-vector-tables-25d1c306f0cb)
- ["Fixing Cortex-M Vector Table Relocation Bugs in Startup Code" by Jithin Tom on emdeddedSoft](https://www.embeddedsoft.net/fixing-cortex-m-vector-table-relocation-bugs-in-startup-code/#the-reset-sequence-and-vtor-timing)

## Cortex-M Reset & VTOR Sequence

VTOR must be written before any interrupt can fire. This means after clock initialization but before __enable_irq() or the first NVIC_EnableIRQ() call. The __DSB() / __ISB() barrier pair ensures the write is globally visible before the processor samples VTOR on the next exception entry.

```c

+------------------------------------------------------------------------------------+
|                          Cortex-M Reset & VTOR Sequence                            |
+====================================================================================+
|                                                                                    |
|  [POWER-ON RESET]                                                                  |
|           |                                                                        |
|           v                                                                        |
|  [HARDWARE FETCHES INITIAL SP FROM 0x00000000]                                     |
|  [HARDWARE FETCHES INITIAL PC FROM 0x00000004 (Reset_Handler)]                     |
|           |                                                                        |
|           v                                                                        |
|  [RESET_HANDLER EXECUTES IN THREAD MODE, MSP ACTIVE]                               |
|           |                                                                        |
|           v                                                                        |
|  [SYSTEM INIT: Clock config, Flash wait states, FPU enable]                        |
|           |                                                                        |
|           v                                                                        |
|  [CRITICAL WINDOW: VTOR MUST BE WRITTEN HERE]                                      |
|       |                                                                            |
|       |  SCB->VTOR = (uint32_t)&__Vectors;  // ☢️Or bootloader-provided address      |
|       |  __DSB(); __ISB();  // Ensure write completes before interrupts enabled    |
|       |                                                                            |
|           v                                                                        |
|  [ENABLE INTERRUPTS: __enable_irq() OR NVIC_EnableIRQ()]                           |
|           |                                                                        |
|           v                                                                        |
|  [MAIN() / RTOS START]                                                             |
|                                                                                    |
+------------------------------------------------------------------------------------+

```

## The alignment rule

The vector table base address must be aligned to the size of the table rounded up to the next power of two.

> **Practical rule**: 
(16 + IRQ_COUNT) * 4 and round up to the next power of two.  

For many modern MCUs, this means using a 512-byte (0x200) or 1024-byte (0x400) alignment in the linker script. The first 16 bytes are main stack pointer and program counter.

```ruby

SECTIONS
{
  .isr_vector : ALIGN(512)
  {
    . = ALIGN(512);
    KEEP(*(.isr_vector))
    . = ALIGN(512);
  } > FLASH
}

```

## Jumps to the application

- the bootloader sets VTOR for its fbl vector table, when it fbl had started.
- when jump happens to the application VTOR should be store the address the applicaction's vector table.

Here is the minimal code:

```c

// Bootloader jump to application — CORRECT pattern
typedef void (*app_entry_t)(void);

void jump_to_application(uint32_t app_address) {
    // 1. Disable all interrupts FIRST
    __disable_irq();
    
    // 2. Clear pending NVIC interrupts
    // Warning: Writing to unimplemented ICER/ICPR registers may cause a BusFault!
    // Adjust the loop limit based on your MCU's specific IRQ count (e.g., 3 for 82 IRQs)
    for (int i = 0; i < 3; i++) {
        NVIC->ICER[i] = 0xFFFFFFFF;
        NVIC->ICPR[i] = 0xFFFFFFFF;
    }
    
    // 3. ☢️☢️Restore VTOR to application's vector table
    //    The application's vector table is at its load address
    SCB->VTOR = app_address;
    __DSB();
    __ISB();
    
    // 4. Load application's initial SP
    uint32_t app_sp = *(volatile uint32_t *)app_address;
    __set_MSP(app_sp);
    
    // 5. Jump to application's Reset_Handler (second word in vector table)
    app_entry_t app_entry = (app_entry_t)*(volatile uint32_t *)(app_address + 4);
    app_entry();
}

```

## Storing Vector Table in RAM

Firmware sometimes relocate the vector table to RAM to allow runtime handler patching (e.g., for software breakpoints, profiling, or hot-patching).

Ensure `relocate_vector_table_to_ram()` is called after the C runtime initializes `.bss` (which zeroes the array), so the memcpy overwrites the zeroed memory with valid vectors.

<details><summary> Sample C code for relocating VT to RAM </summary>

```c

// RAM vector table relocation — typically done early in main()
#define VECTOR_TABLE_SIZE  (48 * 4)  // 16 system + 32 external = 48 entries
#define VECTOR_TABLE_ALIGN 256

__attribute__((aligned(VECTOR_TABLE_ALIGN)))
static uint32_t ram_vector_table[VECTOR_TABLE_SIZE / 4];

void relocate_vector_table_to_ram(void) {
    // 1. Copy flash vector table to RAM
    extern uint32_t __Vectors[];
    memcpy(ram_vector_table, __Vectors, VECTOR_TABLE_SIZE);
    
    // 2. Point VTOR at RAM copy
    SCB->VTOR = (uint32_t)ram_vector_table;
    __DSB();
    __ISB();
    
    // 3. Now you can modify handlers at runtime
    // ram_vector_table[EXTI0_IRQn + 16] = (uint32_t)my_custom_exti0_handler;
}

```
</details>

## Pro tips : for handing VT related issues

```plaintext

+------------------------------------------------------------------------------+
|                          VTOR DEBUG CHECKLIST                                |
+==============================================================================+
|                                                                              |
|  [ ] 1. Read SCB->VTOR in debugger - does it match vector table addr?        |
|  [ ] 2. Is address aligned to power-of-two size? (e.g., addr & 0x1FF == 0)   |
|  [ ] 3. Is the memory region mapped as EXECUTABLE in MPU?                    |
|  [ ] 4. Does the vector table contain valid handler addresses?               |
|       - Check entry 0 (Initial SP) points to valid stack top                 |
|       - Check entry 1 (Reset_Handler) points to code in flash/RAM            |
|       - Check a few IRQ entries (e.g., SysTick at offset 15*4)               |
|  [ ] 5. Was VTOR written BEFORE __enable_irq() or first NVIC_EnableIRQ()?    |
|  [ ] 6. Are __DSB() / __ISB() barriers present after VTOR write?             |
|  [ ] 7. If bootloader exists: does it restore VTOR before jumping to app?    |
|  [ ] 8. Check HFSR (0xE000ED2C) after HardFault - FORCED bit set?            |
|       -> Indicates escalated fault, likely from bad vector fetch             |
|                                                                              |
+------------------------------------------------------------------------------+

```
