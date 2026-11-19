## What Is the NVIC?

The **Nested Vectored Interrupt Controller (NVIC)** is the built-in interrupt controller inside ARM Cortex-M processors (such as Cortex-M3, M4, M7, M33). Sitting in the **Private Peripheral Bus (PPB)** space (`0xE000_E000` onward), it connects external/peripheral interrupts directly to the processor core with low latency, hardware-managed nesting, and automatic state saving.

Unlike older microcontrollers where software had to read a central status register, branch through a giant `switch` statement, and manually save/restore registers for nested interrupts, the Cortex-M NVIC handles **vectored dispatch**, **priority preemption**, and **hardware stacking** natively.

---

## Core Registers & Operations (CMSIS View)

In CMSIS (`core_cm4.h`), you typically use helper functions rather than hand-coding bit shifts, though interviewers love knowing the underlying register groups:

| Register Group | Role | Common CMSIS Helpers |
| --- | --- | --- |
| **ISER / ICER** | **Interrupt Set-Enable / Clear-Enable** registers (enable or disable IRQ lines) | `NVIC_EnableIRQ(irqn)`, `NVIC_DisableIRQ(irqn)` |
| **ISPR / ICPR** | **Interrupt Set-Pending / Clear-Pending** registers (force software-pending or clear a pending IRQ) | `NVIC_SetPendingIRQ(irqn)`, `NVIC_ClearPendingIRQ(irqn)` |
| **IABR** | **Interrupt Active Bit** register (read-only view of whether an IRQ is currently active) | `NVIC_GetActive(irqn)` |
| **IPR** | **Interrupt Priority** registers (8-bit slots per IRQ, with only top `N` MSBs implemented) | `NVIC_SetPriority(irqn, prio)`, `NVIC_GetPriority(irqn)` |
| **STIR** | **Software Trigger Interrupt Register** (trigger an interrupt via software) | `NVIC_TriggerPendingIRQ(irqn)` / direct `NVIC->STIR` |

---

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