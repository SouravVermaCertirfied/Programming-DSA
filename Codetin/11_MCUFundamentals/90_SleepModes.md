## Why Low-Power Modes Matter in Embedded Systems

Battery-powered and energy-harvested devices spend most of their lifecycle **waiting** (for sensor samples, timer ticks, button presses, or radio/network packets). Running the CPU at full speed in a busy-wait or polling loop burns **dynamic switching power** ($P \propto C V^2 f$) and **static/leakage power** continuously.

Low-power modes trade **wake-up latency** and **active peripheral availability** for **lower current draw** by gating clocks (`HCLK`/`PCLK`), freezing the CPU core, or powering down voltage domains until a wake-up event occurs.

---

## Core Low-Power States (Typical MCU / STM32 Model)

While exact names and current numbers vary across MCU families (such as STM32F4, L4, U5, or nRF/ESP), interviewers expect you to understand the **spectrum of sleep depths**:

| Mode | CPU & Clocks | SRAM & Registers | Wake-Up Sources | Wake Latency & Power Trade-Off |
| --- | --- | --- | --- | --- |
| **Run** | CPU active, system & peripheral clocks running | Full state retained | N/A (normal execution) | Highest current; zero wake latency |
| **Sleep** | CPU clock stopped (`WFI` / `WFE`), peripheral clocks generally stay running | Retained | Any enabled NVIC interrupt or event | Very fast wake-up (few cycles); moderate current (peripherals + clock tree still active) |
| **Stop** | CPU clock & main PLL/high-speed clocks stopped; voltage regulator often in low-power/run mode | SRAM & peripheral registers **retained** | EXTI lines (GPIO), RTC alarm/wakeup, UART/I2C/LPUART wake (family-dependent) | Moderate wake-up time (oscillator/PLL relock); much lower current than Sleep |
| **Standby / Deep Sleep** | Core & most/all internal clocks/voltage domains powered down | Most SRAM & peripheral registers **lost** (backup/RTC/retention RAM may persist) | Wake-up pins (`WKUP`), RTC alarm/tamper/wakeup, external reset, `IWDG` (if enabled) | Lowest current; **wakes via reset sequence** (re-runs startup/init) |

---

## `WFI` vs. `WFE` (Cortex-M Sleep Entry)

On ARM Cortex-M cores, entering sleep modes typically uses one of two instructions:

* **`WFI` (Wait For Interrupt):**
* Suspends the core until an **unmasked interrupt** or **pending debug event** occurs.
* When an enabled interrupt fires, the CPU **executes the ISR first**, then returns to the instruction right after `WFI`.


* **`WFE` (Wait For Event):**
* Suspends the core until an **event** occurs—which can come from an **event signal**, an **SEV** instruction, a **TXEV** from another core/peripheral, or an **interrupt** (even if that interrupt is masked in `PRIMASK`, if `SEVONPEND` is set in `SCB->SCR`!).
* Often used for lightweight event signaling or waking without forcing a full ISR branch when polled/handled in-line.



---

## High-Yield Interview Concepts & Gotchas

### 1. The Wake-Up Race Condition (Missed Event Before Sleep)

* **Scenario:** Main code checks `if (!event_flag) { enter_stop_mode(); }`. Right *after* checking `event_flag` (and *before* executing `WFI`), an ISR sets `event_flag = 1`. If `WFI` runs now, the MCU sleeps even though work is already waiting!
* **How to prevent it:**
* Check the condition / shared flag with interrupts disabled (or inside a critical section right before `WFI`), or use `WFE` with `SEVONPEND` and clear pending flags carefully so any event arriving before sleep wakes the core immediately instead of being missed.



### 2. Peripheral Clocks & Wake-Up Capability in `Stop` Mode

* In `Stop` mode, standard APB/AHB clocks are typically stopped, so a normal peripheral cannot clock itself unless it has an **independent clock source** (like `LSE`/`LSI` for RTC/LPUART) or hardware wake support (`EXTI`).
* Remember to **reconfigure system clocks / PLL** after waking from `Stop` mode if the MCU fell back to an internal oscillator (such as MSI/HSI) during `Stop`.

### 3. `Standby` Wakes Like a Reset

* Unlike `Sleep` or `Stop` (which resume right after `WFI`/`WFE`), waking from **Standby** behaves like a **reset**—execution starts from `Reset_Handler`, `.data` and `.bss` are re-initialized, and non-retained SRAM is lost.
* Use **RTC backup registers**, **retention RAM**, or **non-volatile memory** to preserve state across `Standby`, and check wake-up/reset flags at boot to tell a `Standby` wake apart from a cold power-on.

### 4. `SysTick` & Watchdogs During Low Power

* **`SysTick`:** Often stops in `Stop`/`Standby` (and can even wake from `Sleep` every 1 ms if left enabled—which hurts deep-sleep current if you're trying to sleep for seconds!). In RTOS tickless idle, `SysTick` is paused/adjusted so the MCU sleeps across idle periods without waking unnecessarily every millisecond.
* **Watchdogs (`IWDG`):** Driven by LSI, `IWDG` typically keeps counting in `Stop` and `Standby`—make sure your sleep interval doesn't exceed the watchdog timeout.

### 5. Floating GPIO Pins & Leakage Current

* A classic hardware/firmware power trap: **floating input pins** can sit near mid-rail voltage and cause **shoot-through / CMOS leakage current**, or analog/external pull-ups/pull-downs can leak current through connected sensors/LEDs/level shifters during sleep.
* Configure unused pins cleanly (e.g., analog or defined pull state) and put external peripherals/sensors into low-power/off states before sleeping.

### 6. Debugger Connection vs. Low-Power Current

* If a debug probe (SWD/JTAG) is attached or `DBGMCU` debug-in-stop/standby bits are enabled, the debug logic/clocks can keep power domains awake and inflate current measurements by milliamps—always measure sleep current **unplugged from the debugger** (and in release/power-test configuration).