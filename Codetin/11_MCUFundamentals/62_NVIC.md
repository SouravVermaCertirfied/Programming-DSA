## What Is the NVIC?

- the **NVIC is dedicated hardware**, while the **Vector Table (VT) is a data structure in memory** defined by software and read by the hardware when an exception occurs.
- Cortex-M NVIC handles **vectored dispatch**, **priority preemption**, and **hardware stacking** natively.
- NVIC sits in the **Private Peripheral Bus (PPB)** space (`0xE000_E000` onward), it connects external/peripheral interrupts directly to the processor core with low latency, hardware-managed nesting, and automatic state saving.

## How NVIC and the Vector Table Differ

| Aspect | NVIC (Nested Vectored Interrupt Controller) | Vector Table (VT) |
| --- | --- | --- |
| **Nature** | Hardware peripheral/block inside the core/MCU | Array of 32-bit words in memory (Flash or SRAM) |
| **Owned / Written By** | Silicon designer; configured at runtime via memory-mapped registers (enable, pending, priority) | Firmware/software (startup assembly or C array placed by the linker script) |
| **Primary Job** | Tracks pending/active interrupts, resolves priorities, supports nesting/tail-chaining, and signals the core | Maps each exception/IRQ number to the starting address of its handler (plus initial `MSP` at offset `0x00`) |
| **Relocation** | Fixed register map in the System Control Space | Relocatable in software via the **VTOR** (Vector Table Offset Register) |

---

## How NVIC Work Together on an Interrupt

1. **Hardware detection:** A peripheral asserts an interrupt line into the NVIC.
2. **Hardware arbitration:** If enabled and higher priority than the current execution level, the NVIC marks the interrupt pending/active and triggers exception entry without software polling.
3. **Table lookup:** The processor hardware reads the entry at `VTOR + (Exception_Number * 4)` from memory (the vector table) and loads the handler address into `PC` (ensuring bit `0` is `1` for Thumb execution).
4. **Software execution:** Your Interrupt Service Routine (ISR) runs, clears the peripheral interrupt flag, and returns (`EXC_RETURN`), letting the NVIC unstack or tail-chain into the next highest-priority pending interrupt.



## Priority Levels, Preemption & Subpriority

### 1. Implemented Priority Bits

Cortex-M defines up to 8 bits per interrupt priority field in `IPR`, giving 256 possible levels architecturally—but **silicon vendors implement a subset** (for example, STM32F4 commonly implements **4 bits** = `16` priority levels `0..15`, while unimplemented lower bits read/write as `0`).

* **Lower numerical value = higher priority** (`0` is the highest configurable priority; `15` is the lowest of 16 levels).
* System exceptions like **Reset** (`-3`), **NMI** (`-2`), and **HardFault** (`-1`) have fixed highest priority above configurable interrupts.

### 2. Priority Grouping (`SCB->AIRCR` `PRIGROUP`)

When priority bits are split into **preemption priority** (group priority) and **subpriority** via `NVIC_SetPriorityGrouping(...)` / `SCB->AIRCR`:

* **Preemption priority:** Decides if a newly arriving interrupt can **preempt** (interrupt) a currently running ISR. If `new_preempt < active_preempt`, preemption happens immediately.
* **Subpriority:** Decides **order of execution** when two or more interrupts with the **same preemption priority** are pending simultaneously. It **never** causes preemption of an already-running ISR with the same preemption priority.

---

## Special Cortex-M Mechanisms Tied to NVIC

* **Late Arrival:** If a higher-priority interrupt arrives while the CPU is stacking registers for a lower-priority exception, the core aborts/redirects to the higher-priority handler right after stacking completes—saving an extra stack/unstack cycle.
* **Tail-Chaining:** When an ISR finishes and another interrupt is already pending, the core skips unstacking and re-stacking the 8-word frame and jumps straight into the next ISR.
* **Interrupt Masking Registers (`PRIMASK`, `BASEPRI`, `FAULTMASK`):**
* **`PRIMASK` (`__disable_irq()` / `__enable_irq()`):** Masks all configurable exceptions/IRQs (leaves NMI and HardFault active).
* **`BASEPRI` (`__set_BASEPRI()` / `__get_BASEPRI()`):** Masks interrupts with priority **at or below** a chosen threshold (`prio >= threshold`), while letting higher-priority urgent ISRs run—widely used in RTOS kernels (like FreeRTOS) to protect critical sections without disabling ultra-high-priority interrupts.
* **`FAULTMASK`:** Elevates execution priority to HardFault level (`-1`), masking even faults (rarely used in normal application code).



---

## High-Yield Interview Questions & Gotchas

1. **Why does clearing a peripheral flag *before* vs. *after* work in an ISR—and why can write buffering bite you?**
Clear the **peripheral status/pending flag** (and `NVIC_ClearPendingIRQ` if needed) cleanly, and be aware of **AHB/APB write buffering**: a peripheral register write clearing an interrupt flag might still be sitting in a write buffer for a couple of cycles when the ISR exits. Adding a data synchronization barrier (`__DSB()`) when timing/ordering is critical ensures the hardware flag clears before the core checks for pending interrupts on return.
2. **What is the difference between `NVIC_ClearPendingIRQ(irq)` and clearing the peripheral's interrupt flag?**
If the **peripheral itself** still has its interrupt condition/flag active, clearing only the NVIC pending bit won't stop it—the peripheral can re-assert the interrupt line to the NVIC. You must clear the **peripheral flag** first (or resolve the condition), and clear NVIC pending state when needed.
3. **How does `BASEPRI` work with priority numbering?**
Because **lower numbers = higher priority**, setting `BASEPRI` to a priority value blocks interrupts whose priority is **numerically greater than or equal to** that level (i.e., equal or lower urgency) and allows interrupts with **numerically smaller** values (higher urgency). Setting `BASEPRI = 0` disables `BASEPRI` masking.
4. **Why do you sometimes see an ISR fire even after `NVIC_DisableIRQ()`?**
`NVIC_DisableIRQ()` prevents the NVIC from *starting* new executions of that IRQ, **not** an ISR that was already accepted/running or already stacked when the disable happened. Also, the peripheral's own hardware flag remains set in the peripheral until cleared.