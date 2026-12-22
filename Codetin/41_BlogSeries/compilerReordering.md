# Why Your ISR Sets `ready = 1` Last—and Your Main Loop Still Sees Stale Data

It passes unit tests on `-O0`. It behaves on the bench with a debugger attached. Then you turn on `-O2` for release, crank up the UART or SPI burst rate, and suddenly your main loop parses a packet with half-written payload bytes—even though you wrote `packet_ready = 1` on the very last line of the ISR.

Nothing is "broken" in your microcontroller. Your C code just promised the compiler that only one sequential execution stream cared about the order of those writes.

## The Trap: "Top-to-Bottom" Is a Promise, Not a Guarantee

In C, the compiler does not have to emit machine instructions in the order you typed your statements. Its contract is simpler: if everything happens on a single abstract thread, the final observable state must match what your code implies.

An Interrupt Service Routine (ISR) breaks that unspoken assumption. The CPU can preempt your main loop between almost any two instructions, and the compiler has no idea when that preemption happens unless you tell it how memory accesses relate across boundaries.

Consider a classic producer-consumer pattern: an ISR copies incoming bytes into a buffer and raises a flag for the main loop.

```c
#include <stdint.h>
#include <stdbool.h>

#define PAYLOAD_LEN 16

static uint8_t rx_buf[PAYLOAD_LEN];
static volatile bool packet_ready = false;

void UART_RX_IRQHandler(const uint8_t *src, uint32_t len) {
    uint32_t n = (len < PAYLOAD_LEN) ? len : PAYLOAD_LEN;

    for (uint32_t i = 0; i < n; i++) {
        rx_buf[i] = src[i];
    }

    /* Looks safe: payload is written first, flag is raised last. */
    packet_ready = true;
}

void app_poll_packet(uint8_t *dst) {
    if (packet_ready) {
        for (uint32_t i = 0; i < PAYLOAD_LEN; i++) {
            dst[i] = rx_buf[i];
        }
        packet_ready = false;
    }
}
```

At first glance, `rx_buf` gets populated before `packet_ready = true`. Adding `volatile` to `packet_ready` stops the compiler from caching `packet_ready` in a register forever inside `app_poll_packet()`.

It does **not** stop the compiler from reordering non-volatile stores to `rx_buf` relative to the volatile store to `packet_ready`—or optimizing how the loop around `rx_buf` is scheduled.

## What the Disassembly Actually Shows

If you compile a small snippet like this with `arm-none-eabi-gcc -O2 -S` (or inspect it in Compiler Explorer), you will often see the exact kind of surprise that ruins Friday evenings.

Suppose we write a minimal version where a status flag and a data word sit in static memory:

```c
static int payload_word;
static volatile int ready_flag;

void isr_publish(int value) {
    payload_word = value;
    ready_flag = 1;
}
```

Under `-O2` on ARM (`arm-none-eabi-gcc`), the compiler sees `payload_word` as a plain non-volatile `int` and `ready_flag` as `volatile int`. Because `payload_word` is not `volatile`, the compiler can hoist or sink non-volatile memory operations across the `volatile` store in ways that surprise people who assume `volatile` acts like a full memory fence. Even more commonly in real code, inline copies, loop unrolling, or register allocation delay when `rx_buf` writes hit memory relative to the flag store—or on out-of-order / multi-issue / cached cores, the hardware memory system itself can reorder writes unless a hardware barrier is also present.

Here is the key check you should run whenever a concurrency bug looks "impossible":

```bash
arm-none-eabi-objdump -d -S build/firmware.elf | sed -n '/<UART_RX_IRQHandler>:/,/^$/p'
```

Look closely at two things in the disassembly:
1. **Where the `str` / `strb` instructions for payload bytes land** relative to the store that sets `packet_ready`.
2. **Whether `packet_ready` is cleared or read** in a way that creates a window where stale data is visible.

## The "Aha!" Mental Model

Think of memory ordering in embedded C as two separate layers:

* **Compiler layer:** Decides which instructions are emitted and in what order. A compiler barrier (`__asm volatile("" ::: "memory")`) prevents GCC/Clang from moving memory reads/writes across that point in the instruction stream.
* **Hardware / bus layer:** Decides how the CPU core, write buffers, caches, and interconnect commit those transactions to memory or peripherals. On ARM Cortex-M, instructions like `__DMB()` (Data Memory Barrier) or `__DSB()` (Data Synchronization Barrier) enforce ordering at the hardware level when needed.

Using `volatile` alone is like putting a "Do Not Disturb" sign on one door while leaving the back door wide open.

## A Cleaner Fix: Explicit Ordering Over Guesswork

Instead of hoping `volatile` + line order does the job, make the ordering intent explicit. In modern embedded C (C11 `<stdatomic.h>` when supported by your toolchain and target, or well-tested CMSIS/RT-OS barriers), acquire-release semantics express *why* the flag matters: publishing data happens *before* the flag becomes visible, and observing the flag happens *before* reading the payload.

```c
#include <stdint.h>
#include <stdbool.h>
#include <stdatomic.h>

#define PAYLOAD_LEN 16

static uint8_t rx_buf[PAYLOAD_LEN];
static atomic_bool packet_ready = ATOMIC_VAR_INIT(false);

void UART_RX_IRQHandler(const uint8_t *src, uint32_t len) {
    uint32_t n = (len < PAYLOAD_LEN) ? len : PAYLOAD_LEN;

    for (uint32_t i = 0; i < n; i++) {
        rx_buf[i] = src[i];
    }

    /* Ensures prior writes to rx_buf are ordered before packet_ready becomes true. */
    atomic_store_explicit(&packet_ready, true, memory_order_release);
}

bool app_try_read_packet(uint8_t *dst) {
    if (!atomic_load_explicit(&packet_ready, memory_order_acquire)) {
        return false;
    }

    for (uint32_t i = 0; i < PAYLOAD_LEN; i++) {
        dst[i] = rx_buf[i];
    }

    atomic_store_explicit(&packet_ready, false, memory_order_release);
    return true;
}
```

Notice what this communicates to both the compiler and a future teammate reading your code at 2 AM: `packet_ready` is a synchronization flag, not just a variable that happens to be `volatile`. And if your target architecture or DMA engine also involves data caches or peripheral bus bridges, pair synchronization with the right hardware barrier or DMA cache maintenance.

## Rule of Thumb to Take into Your Next Bring-Up

If a concurrency bug disappears at `-O0` or slows down to zero occurrences when you add a `printf` or breakpoint, **suspect ordering and timing assumptions first**. Check the disassembly before blaming the silicon—the compiler usually left receipts right there in the instructions.