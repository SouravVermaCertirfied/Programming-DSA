## What Is an Interrupt?

An **interrupt** is a hardware or software signal that pauses normal CPU execution (`main()` or lower-priority code) so the processor can run a dedicated **Interrupt Service Routine (ISR)** in response to an event (such as a timer overflow, UART byte received, DMA transfer complete, external pin edge, or system fault).

Instead of wasting CPU cycles **polling** status flags in a loop, interrupts let the CPU do useful work or sleep in low-power mode until an event actually needs attention.

---

## How Interrupts Work on ARM Cortex-M (e.g., STM32)

### 1. NVIC (Nested Vectored Interrupt Controller)

On Cortex-M microcontrollers, the **NVIC** is tightly integrated into the processor core (mapped in the Private Peripheral Bus region) and manages:

* Enabling/disabling interrupts (**ISER / ICER**), setting/clearing pending flags (**ISPR / ICPR**), and checking active state (**IABR**).
* **Priorities & preemption:** Higher-priority interrupts can **preempt** (interrupt) lower-priority ISRs automatically—no messy software nesting boilerplate required.
* **Vectored jumping:** Hardware fetches the ISR address directly from the **vector table** (indexed via `SCB->VTOR`), avoiding slow software interrupt-source decoding.

### 2. Automatic Hardware Stacking & Tail-Chaining

When an exception/interrupt is taken:

1. **Automatic context save (stacking):** Hardware automatically pushes the 8 core registers—`xPSR`, `PC`, `LR`, `R12`, `R3`, `R2`, `R1`, `R0`—onto the active stack (MSP or PSP) according to the AAPCS stacking rules.
2. **Branch to ISR:** The CPU loads the ISR address from the vector table and sets `LR` to a special **`EXC_RETURN`** value (encoding return mode, stack pointer used, and FPU frame info).
3. **Tail-chaining & late arrival:** If another interrupt becomes pending while entering or exiting an ISR, the core can jump directly to the next ISR without popping and re-pushing the frame (`tail-chaining`), or swap in a higher-priority pending exception before stacking starts (`late arrival`).
4. **Return:** Branching to `EXC_RETURN` (e.g., `bx lr`) triggers hardware unstacking and resumes normal execution.

---

## Interrupt Priority & Grouping (Cortex-M4)

Cortex-M4 implements configurable priority levels (the exact number of implemented priority bits depends on the silicon vendor, e.g., 4 bits = 16 levels on many STM32F4 parts) split into:

* **Preemption priority (Group priority):** Determines whether an interrupt can **interrupt/preempt** an already-running ISR. **Lower numeric value = higher priority** (e.g., priority `0` beats priority `5`).
* **Subpriority:** Breaks ties when two interrupts with the **same preemption priority** are pending at the exact same time—it decides who runs first, **not** preemption.

> **FreeRTOS / RTOS Note:** On Cortex-M3/M4, ISRs that call FreeRTOS `FromISR` APIs must have a priority numerically **greater than or equal to** `configMAX_SYSCALL_INTERRUPT_PRIORITY` (lower logical urgency than kernel-masked interrupts), whereas zero-latency/highest-priority ISRs above that threshold cannot call RTOS APIs.

---

## Golden Rules for Writing Good ISRs

* **Keep ISRs short, fast, and deterministic:** Do heavy protocol parsing, flash writes, complex math, or blocking delays in the main loop or a deferred task/worker—not inside the ISR.
* **Clear the peripheral interrupt flag:** If you don't clear the source flag in the peripheral status/clear register (e.g., timer update flag, EXTI pending flag, UART flag), the ISR can re-enter immediately upon exit.
* **Use `volatile` for shared variables:** Any variable modified inside an ISR and read in `main()` (or vice versa) must be marked `volatile` so the compiler doesn't optimize reads/writes away or cache them in registers.
* **Protect multi-byte / non-atomic shared data:** On an 8/16/32-bit MCU, updating a 32-bit/64-bit variable or ring-buffer indices/struct fields across ISR and main code can race; use atomic operations, lock-free ring buffers (single producer, single consumer), or brief interrupt masking (`__disable_irq()` / `__enable_irq()` or `BASEPRI`).
* **Never block, sleep, or `malloc()` inside an ISR:** Mutexes/semaphores that block or heap allocators that aren't ISR-safe can deadlock or corrupt heap state.

---

## Common Interview Gotchas

* **Forgetting to clear the interrupt flag $\rightarrow$ ISR storm / hang:** The CPU exits the ISR, sees the flag still asserted in hardware, and immediately re-enters the ISR—starving `main()` or tripping a watchdog.
* **Confusing peripheral enable, NVIC enable, and global interrupt enable:** All three generally need to be in order: (1) peripheral generates the interrupt event & has its interrupt enable bit set, (2) NVIC line is enabled (`NVIC_EnableIRQ`), and (3) core interrupts aren't globally masked (`PRIMASK` / `BASEPRI`).
* **Stack overflow from deep ISR nesting:** Each preempting ISR pushes a stack frame (plus optional FPU context if floating-point is used in the ISR), so deep nesting + large local arrays in ISRs can overflow the stack.
* **Not calling `HAL_NVIC_ClearPendingIRQ` / clearing flags before enabling:** Stale pending flags from initialization can fire immediately once enabled if not cleared first.