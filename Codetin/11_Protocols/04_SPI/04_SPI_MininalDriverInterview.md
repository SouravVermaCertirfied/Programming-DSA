# SPI Driver

> Impelement Mininal SPI Driver in an interview setup.

## You have been given a reference manual and asked to implement a SPI driver, how will you implement ?


### Step-by-Step Sequence to Set Up an SPI Driver

```
1. Enable clock for GPIO and SPI
2. Enable GPIO : SPI pins SCK, MOSI and MISO - use their as _alterante function_ not as a generic GPIO.
3. Configure SPI Peripheral : CPOL/CPHA, SCLK, SSM SSI  and enable SPI
4. Implement Tx/Rx routines
5. Optional : make robust by adding status flag, error flags.
```

<details><summary>Steps in detail</summary>

1. **Read the peripheral & MCU datasheets first:** Check target `SCLK` max frequency, `CPOL`/`CPHA` mode, bit order (MSB vs. LSB), frame size (8-bit or 16-bit), `CS` polarity/timing, and which MCU SPI instance (`SPI1`, `SPI2`, etc.) and bus clock (`APB1`/`APB2`) you can use.
2. **Enable clocks (`RCC`):** Turn on bus clocks for both the GPIO ports and the target SPI peripheral before touching configuration registers.
3. **Configure pins (`GPIO`):** Set `SCK`, `MOSI`, and `MISO` (if used) to their proper Alternate Function and speed; configure `CS` (and any extra control pins) as GPIO outputs starting in the inactive state.
4. **Configure the SPI peripheral (`CR1` / `CR2`):** Set Master/Slave mode, clock prescaler (`BR`), `CPOL`/`CPHA`, frame size, bit order, and slave-select mode (hardware NSS vs. software `SSM` + `SSI`), then enable the peripheral (`SPE`).
5. **Implement transfer routines (`TX` / `RX`):** Assert `CS`, push data when `TXE` is ready, read received bytes from `DR` when `RXNE` is set (to clear flags/avoid overrun), wait until `TXE` and `BSY` clear so the final bits finish shifting, then deassert `CS`.
6. **Scale & harden for real hardware:** Add timeouts on status flag loops, handle error flags (`OVR`, `MODF`), and move bulk transfers to interrupts or DMA when polling wastes CPU or causes frame gaps.

</details>

### Important Registers
---

These are some important registers for implementing a SPI driver.

| Register / Flag | Role | When It Is Set (`1`) | How It Clears / How You Use It |
| --- | --- | --- | --- |
| **`DR`** | Data register | N/A (holds data) | Write to transmit; read to fetch received data |
| **`TXE`** | TX buffer status | TX buffer is empty | Poll before writing next byte/word to `DR` |
| **`RXNE`** | RX buffer status | Unread data is in RX buffer | Poll before reading `DR`; reading clears it |
| **`BSY`** | Wire activity status | Shift register is actively clocking | Poll `BSY == 0` (after `TXE == 1`) before raising `CS` |

### Coding Outline (Skeleton)
<details>

```c
/* 1. Context / Device & Bus Parameters */
typedef struct {
    SPI_TypeDef *spi;
    uint32_t     prescaler_bits;
    uint8_t      mode;          /* 0..3: CPOL/CPHA */
    uint8_t      use_16bit;
} spi_cfg_t;

/* 2. Clock & Pin Bring-Up */
void spi_pins_and_clocks_init(const spi_cfg_t *cfg) {
    /* Enable RCC clocks for GPIO ports and SPI peripheral */
    /* Configure SCK, MOSI, (MISO) as Alternate Function */
    /* Configure CS pin(s) as output, set inactive high */
}

/* 3. Peripheral Init */
void spi_driver_init(const spi_cfg_t *cfg) {
    spi_pins_and_clocks_init(cfg);

    /* Disable SPI while configuring (clear SPE) */
    /* Set Master mode, baud prescaler, CPOL/CPHA, frame width, SSM/SSI */
    /* Re-enable SPI (set SPE) */
}

/* 4. Single / Buffer Transfer (Full-Duplex or TX/RX) */
int spi_transfer(const spi_cfg_t *cfg,
                 const uint8_t *tx_buf,
                 uint8_t *rx_buf,
                 uint32_t len,
                 uint32_t timeout_ticks) {
    /* Assert CS */
    /* For each unit in len:
     *   - Wait for TXE (with timeout)
     *   - Write tx_buf[i] (or dummy 0xFF if rx-only) to DR
     *   - Wait for RXNE (with timeout)
     *   - Read DR (store into rx_buf[i] if non-NULL, or discard to clear RXNE/OVR)
     */
    /* Wait until TXE == 1 and BSY == 0 before releasing CS */
    /* Deassert CS */
    /* Return status (OK / TIMEOUT / ERR) */
}

/* 5. Deinit / Error Recovery */
void spi_driver_deinit(const spi_cfg_t *cfg) {
    /* Wait idle, disable SPE, optionally gate peripheral clock */
}

```
</details>

## Write a minimal driver for SPI to read and write interview pov

In an embedded systems interview, interviewers rarely want a giant vendor HAL dump. They want a **minimal, clean, full-duplex read/write driver** that proves you understand **how SPI actually shifts bits**, how **chip select (CS)** and **clock polarity/phase (CPOL/CPHA)** work, and how you separate **hardware register access** from **driver logic**.


### Minimal SPI Read/Write Driver (Bare-Metal C)

```c
#include <stdint.h>
#include <stddef.h>

/* Minimal memory-mapped SPI register layout (example) */
typedef struct {
    volatile uint32_t CR1;   /* Control: enable, master mode, CPOL, CPHA, baud */
    volatile uint32_t SR;    /* Status: TXE (TX buffer empty), RXNE (RX not empty), BSY */
    volatile uint32_t DR;    /* Data register (read/write shift buffer) */
} SPI_Regs_t;

#define SPI_SR_RXNE  (1U << 0)
#define SPI_SR_TXE   (1U << 1)
#define SPI_SR_BSY   (1U << 7)

typedef struct {
    SPI_Regs_t *regs;
    void (*cs_assert)(void);
    void (*cs_deassert)(void);
} SPI_Bus_t;

/* Core primitive: SPI is inherently full-duplex (1 byte out = 1 byte in) */
static uint8_t spi_transfer_byte(SPI_Bus_t *bus, uint8_t tx_byte) {
    while (!(bus->regs->SR & SPI_SR_TXE)) {
        /* Wait until transmit buffer is ready */
    }
    bus->regs->DR = tx_byte;

    while (!(bus->regs->SR & SPI_SR_RXNE)) {
        /* Wait until matching byte is shifted into RX buffer */
    }
    return (uint8_t)bus->regs->DR;
}

/* Write a command/register followed by writing data bytes */
void spi_write(SPI_Bus_t *bus, const uint8_t *tx_buf, size_t len) {
    if (!bus || !tx_buf || len == 0) return;

    bus->cs_assert();
    for (size_t i = 0; i < len; i++) {
        (void)spi_transfer_byte(bus, tx_buf[i]);
    }
    while (bus->regs->SR & SPI_SR_BSY) {
        /* Ensure final bit shifts out before deasserting CS */
    }
    bus->cs_deassert();
}

/* Write tx_buf (e.g., reg addr + dummy bytes) and capture rx_buf */
void spi_transfer(SPI_Bus_t *bus, const uint8_t *tx_buf, uint8_t *rx_buf, size_t len) {
    if (!bus || !tx_buf || len == 0) return;

    bus->cs_assert();
    for (size_t i = 0; i < len; i++) {
        uint8_t rx = spi_transfer_byte(bus, tx_buf[i]);
        if (rx_buf) {
            rx_buf[i] = rx;
        }
    }
    while (bus->regs->SR & SPI_SR_BSY) {
        /* Wait until controller finishes shifting last frame */
    }
    bus->cs_deassert();
}

/* Convenience read helper: send register/command byte, clock out dummy 0xFF per read byte */
void spi_read_reg(SPI_Bus_t *bus, uint8_t reg_addr, uint8_t *rx_buf, size_t rx_len) {
    if (!bus || !rx_buf || rx_len == 0) return;

    bus->cs_assert();
    (void)spi_transfer_byte(bus, reg_addr);
    for (size_t i = 0; i < rx_len; i++) {
        rx_buf[i] = spi_transfer_byte(bus, 0xFFU);
    }
    while (bus->regs->SR & SPI_SR_BSY) {
        /* Wait before releasing CS */
    }
    bus->cs_deassert();
}

```

---

### What Interviewers Look For (POV Breakdown)

1. **Why `spi_transfer_byte()` is the single atomic primitive**
* SPI has separate `MOSI` and `MISO` lines driven by a single `SCLK`. Every clock edge shifts a bit out and a bit in simultaneously.
* Writing a separate "blind write" and "blind read" without explaining dummy bytes (`0xFF` or `0x00`) is a classic red flag—the master must generate `SCLK` pulses to clock data back from the slave.


2. **Waiting on `BSY` before deasserting Chip Select (`CS`)**
* `TXE` only means data moved from the buffer into the shift register; `RXNE` triggers at the end of a byte, **but** peripheral pipelines or final clock edges can still be settling. Checking `BSY` before `cs_deassert()` prevents cutting off the last bit early.


3. **Hardware / board coupling decoupled via callbacks**
* Passing `cs_assert()` and `cs_deassert()` (and a `SPI_Regs_t *` instance pointer instead of hardcoded globals) shows you can support **multiple SPI instances** and **multiple slave devices** cleanly. Also mention that many slaves require a brief delay or specific polarity (`CS` is usually active-low).


4. **Clock Mode (`CPOL` & `CPHA`) and Bit Order (`MSB` vs `LSB`)**
* Always ask or state which of the **4 SPI modes** the slave datasheet specifies (`CPOL` = idle clock state; `CPHA` = first vs. second edge sampling). Mismatched `CPOL`/`CPHA` causes off-by-one bit shifts or garbage reads.


5. **Polling vs. Interrupts vs. DMA (Scaling Beyond Minimal)**
* **Polling** is great for short register reads/writes (like reading a `WHO_AM_I` ID or configuring a sensor) because interrupt overhead exceeds transfer time.
* **DMA** becomes essential for large transfers (displays, audio, flash pages, high-rate IMU FIFOs) so the CPU isn't blocked spinning on `TXE`/`RXNE`.
* Always mention **timeout handling** on status-register `while` loops in production code so a wedged bus or disconnected clock line cannot hang the system forever.



---

### Quick Edge Cases Worth Calling Out Out Loud

* **Null pointer / zero-length guards:** Prevents crashes on invalid calls.
* **Slave latency / turn-around bytes:** Some sensors or flash chips need extra dummy bytes or address/mode bits before valid data appears on `MISO`.
* **Bus contention on shared SPI:** If multiple threads or tasks share one SPI controller, protect the `cs_assert` ... `cs_deassert` transaction with a mutex (not just individual byte calls).