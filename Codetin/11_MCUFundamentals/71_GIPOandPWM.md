## GPIO & PWM Interview Questions & Worked Calculations

These questions test practical hardware/firmware judgment on **push-pull vs. open-drain**, **atomic bit manipulation**, and **timer PWM / dead-time math**.

---

### 1. Push-Pull vs. Open-Drain (and Contention)

**Question:** When would you choose **open-drain** over **push-pull** for a GPIO pin, and what happens if two push-pull outputs driving opposite logic levels (`HIGH` and `LOW`) are tied together?

* **What interviewers look for:**
* **Open-drain use cases:** Shared buses like **I2C**, wired-AND/wired-OR interrupt lines, level shifting toward a different pull-up voltage rail (within pin voltage tolerance), or fault-tolerant lines where multiple devices can pull low without driving high.
* **Why push-pull isn't used on shared lines:** Tying two push-pull outputs together when one drives `HIGH` (to $V_{\text{DD}}$) and the other drives `LOW` (to `GND`) creates a **direct short / bus contention** through the active transistors—causing excessive current, heat, potential pin damage, and an indeterminate/corrupted voltage level.
* **Open-drain speed trade-off:** Falling edges are driven actively (fast), while rising edges rely on the **pull-up resistor + bus capacitance** ($RC$ time constant)—so strong pull-ups speed up rise times at the cost of higher current when pulled low.



---

### 2. Atomic Bit Writes vs. Read-Modify-Write

**Question:** Why is `GPIOA->ODR |= (1U << 3);` risky in interrupt-driven firmware, and how do atomic set/reset registers (`BSRR`) solve it?

* **What interviewers look for:**
* `ODR |= (1U << 3)` compiles to a **read-modify-write** sequence (read `ODR`, OR bit 3, write back `ODR`). If a higher-priority ISR modifies another pin on `GPIOA` between the read and write, that ISR's pin change gets overwritten and lost.
* A dedicated set/reset register like **`BSRR`** performs the bit set/clear in **one single bus write** without reading `ODR` first—making pin updates atomic with respect to ISRs on other pins of the same port. *(Note: Two separate `BSRR` writes—e.g., setting one pin then clearing another—are still two separate instructions, though each individual write is atomic.)*



---

### 3. Edge-Aligned PWM Frequency & Duty Cycle Calculation

**Question:** A timer receives a clock of **$72\text{ MHz}$**. You set `PSC = 71` and `ARR = 999` in up-counting edge-aligned mode, and set `CCR1 = 250` (active-high). What are the **counter tick frequency**, **PWM frequency**, and **duty cycle**?

* **Step-by-step calculation:**
1. Counter tick frequency:

$$f_{\text{cnt}} = \frac{72\text{ MHz}}{71 + 1} = \frac{72\text{ MHz}}{72} = 1\text{ MHz} \quad (1\ \mu\text{s per tick})$$


2. PWM period & frequency (`ARR + 1` ticks per cycle in up-counting mode):

$$\text{Period} = (999 + 1) \times 1\ \mu\text{s} = 1000\ \mu\text{s} = 1\text{ ms}$$


$$f_{\text{PWM}} = \frac{1\text{ MHz}}{999 + 1} = 1\text{ kHz}$$


3. Duty cycle:

$$\text{Duty Cycle} = \frac{\text{CCR1}}{\text{ARR} + 1} = \frac{250}{1000} = 25\%$$



*(Common pitfall: dividing `CCR1` by `ARR` instead of `ARR + 1` gives a slight off-by-one error—e.g., `250/999 = 25.03%`.)*



---

### 4. PWM Frequency vs. Resolution Trade-Off

**Question:** Suppose your timer clock is **$84\text{ MHz}$** (with `PSC = 0`, so `f_cnt = 84 MHz`) and you need a **$200\text{ kHz}$** PWM signal. How many discrete duty-cycle steps (`ARR + 1`) do you get, and what happens if you raise PWM frequency to **$2.1\text{ MHz}$**?

* **Step-by-step calculation:**
* At **$200\text{ kHz}$**:

$$\text{ARR} + 1 = \frac{84\text{ MHz}}{200\text{ kHz}} = 420 \implies \text{ARR} = 419$$



You have **420 steps** ($\approx 8.7$ bits of resolution, or $\approx 0.24\%$ per step).
* At **$2.1\text{ MHz}$**:

$$\text{ARR} + 1 = \frac{84\text{ MHz}}{2.1\text{ MHz}} = 40 \implies \text{ARR} = 39$$



Resolution drops to **40 steps** ($2.5\%$ per step). Higher frequency = fewer counter ticks per period = coarser duty-cycle resolution for a given clock.



---

### 5. Complementary PWM & Dead-Time Calculation

**Question:** In a half-bridge motor/power stage driven by complementary PWM channels (`CH1` and `CH1N`), why is **dead time** needed, and if the dead-time clock tick (`t_DTS`) is **$25\text{ ns}$** and you configure a dead-time delay of **$500\text{ ns}$** on a **$20\text{ kHz}$** ($50\ \mu\text{s}$ period) PWM signal, roughly what fraction of the PWM period is dead time?

* **What interviewers look for:**
* **Why dead time is needed:** Prevents **shoot-through** (cross-conduction)—where the high-side and low-side switches are both on simultaneously during a transition, shorting the power rail to ground.
* **Fraction of period:**

$$\frac{500\text{ ns}}{50\ \mu\text{s}} = \frac{0.5\ \mu\text{s}}{50\ \mu\text{s}} = 1\% \text{ of the PWM period}$$


* **Interview nuance:** Too little dead time risks shoot-through (especially as switches slow down with temperature/aging); too much dead time increases **output distortion/non-linearity** (especially around zero current in motor control) and body-diode conduction losses.



---

### 6. Updating `CCR` / `ARR` Without Glitches

**Question:** You update `CCR1` dynamically in a control loop while PWM is running. Why can disabling preload/shadow buffering cause a bad pulse, and how do you avoid it?

* **What interviewers look for:**
* Without preload buffering, writing a smaller `CCR1` value *after* `CNT` has already passed the new `CCR1` value in the current cycle can delay or miss the intended turn-off edge for that cycle, producing an irregular pulse width.
* Enabling **preload/shadow registers** latches the new `CCR1` / `ARR` value into the active shadow register at the **update event** (counter overflow/underflow), giving clean cycle-to-cycle updates.