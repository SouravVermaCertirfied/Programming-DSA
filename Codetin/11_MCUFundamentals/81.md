## What Is a Watchdog Timer?

A **watchdog timer (WDT)** is a hardware timer designed to detect software hangs, deadlocks, infinite loops, or clock/control-flow faults and **reset the microcontroller** (or trigger an early warning interrupt) to recover automatically.

The core contract is simple: firmware must periodically **reload / "kick" / "feed"** the watchdog counter before it expires. If firmware stops kicking it—because a task deadlocked, an ISR looped forever, or the main clock froze—the watchdog times out and resets the system.

---

## Independent Watchdog (IWDG) vs. Window Watchdog (WWDG)

Microcontrollers (such as STM32) commonly provide **two** distinct watchdogs because a single timer can't cover every failure mode:

| Feature | Independent Watchdog (`IWDG`) | Window Watchdog (`WWDG`) |
| --- | --- | --- |
| **Clock Source** | Dedicated **low-speed internal RC clock (LSI)**—independent of main CPU/PLL clock | Derived from **APB peripheral clock (`PCLK1`)** |
| **Resilience to Main Clock Failure** | **High:** Still counts even if `SYSCLK` / PLL hangs or misconfigures | **Lower:** Stops or shifts if the APB/main clock stalls |
| **Timing Window** | **Lower bound only:** Must kick *before* counter hits `0` (too late = reset) | **Both upper and lower bounds:** Must kick *after* counter drops below a window value, and *before* it expires |
| **Early Wakeup Interrupt (EWI)** | Typically **no** early interrupt (direct reset on timeout) | **Yes:** Can fire an early interrupt near expiry to log state/flush critical data before reset |
| **Typical Role** | Last-resort safety net against deadlocks, hangs, or main-clock loss | Catches both **stalled code** *and* **runaway/too-fast loops** (e.g., an ISR or fast loop kicking the watchdog blindly while skipping normal work) |

---

## How Window Watchdogs Catch Subtle Bugs

A standard watchdog only checks whether a kick happens *before* timeout. A **window watchdog** checks *when* the kick happens:

* **Too late (counter expires):** Software froze, deadlocked, or got stuck in a blocking call $\rightarrow$ **Reset**.
* **Too early (counter above window threshold):** Software is kicking too frequently—for instance, inside a fast timer ISR or a tight loop that bypassed real application/RTOS health checks $\rightarrow$ **Reset**.

---

## Best Practices & High-Yield Interview Gotchas

### 1. Where Should You Kick the Watchdog?

* **Avoid kicking inside a high-frequency timer ISR:** If you feed the watchdog inside a 1 ms `SysTick` or hardware timer ISR, the watchdog will keep getting fed even if `main()` or your RTOS scheduler/worker tasks are completely wedged.
* **Tie feeding to real system liveness:** In a superloop, kick once per healthy main cycle (after checking critical state/flags); in an RTOS, use a **health-monitoring/supervisor task** that verifies expected task heartbeats/check-ins before reloading the watchdog.

### 2. Detecting a Watchdog Reset at Startup

After a watchdog reset, check the MCU's **reset status flags** (e.g., `RCC->CSR` flags on STM32, then clear them) so firmware knows it rebooted due to `IWDG` or `WWDG` rather than power-on (`POR`) or a pin reset (`NRST`). This is critical for **OTA/bootloader rollback** and telemetry/fault logging.

### 3. Debugger Freeze Behavior (`DBGMCU`)

During debugging with a breakpoint or halt, a live watchdog can keep counting and reset the chip right when you pause execution. Most MCUs let you configure debug freeze bits (e.g., `DBGMCU` freeze for `IWDG` and `WWDG` while halted in debug) so debugging isn't frustrating—just make sure debug-freeze behavior doesn't accidentally stay active in production builds.

### 4. Watchdog Reload / Window Register Gotchas

* On many MCUs (including STM32), hardware watchdogs have **write protection / key sequences** (e.g., writing specific reload/key values like `0xAAAA` to `IWDG->KR`) or **busy flags** (`IWDG->SR`) while prescaler/reload registers synchronize across clock domains.
* Once started, hardware watchdogs generally **cannot be disabled in software** until the next reset (and some can even be hardware-enabled via option bytes on power-up).

### 5. Watchdog Is Not a Band-Aid for Bad Code

A watchdog **recovers** from unexpected faults—it does **not** fix race conditions, stack overflows, memory corruption, or uninitialized peripherals. If a bug triggers deterministically every 50 ms and your timeout is 100 ms, you'll just get a constant reboot loop unless you diagnose the root cause and use bounded retries/fallback modes.