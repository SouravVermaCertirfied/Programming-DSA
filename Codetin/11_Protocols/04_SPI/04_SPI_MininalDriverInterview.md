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

## Write a minimal driver for SPI to read and write on a eeprom 
Use STM32F4xx

My assumptions from the datasheets: I'm using `SPI1` on STM32F4xx (`PA5` SCK, `PA6` MISO, `PA7` MOSI in `AF5`, software `CS` on `PA4`), Mode 0 (`CPOL=0, CPHA=0`), 8-bit MSB-first, and a typical SPI EEPROM with a 16-bit address and standard opcodes (`WREN` `0x06`, `RDSR` `0x05`, `WRITE` `0x02`, `READ` `0x03`). 

Here is how I'd write and walk you through a minimal driver:

```c
#include "stm32f4xx.h"
#include <stdint.h>

/* Hardware pin assumptions for STM32F4xx SPI1:
 * PA4 -> Active-low Chip Select (driven manually via GPIO BSRR)
 * PA5 -> SPI1_SCK  (Alternate Function AF5)
 * PA6 -> SPI1_MISO (Alternate Function AF5)
 * PA7 -> SPI1_MOSI (Alternate Function AF5)
 */
#define CS_LOW()         (GPIOA->BSRR = (1U << (4 + 16))) /* Reset PA4 -> assert CS */
#define CS_HIGH()        (GPIOA->BSRR = (1U << 4))        /* Set PA4   -> deassert CS */

/* Standard SPI EEPROM opcodes & status bit (confirm exact values in datasheet) */
#define CMD_WREN         0x06U /* Write Enable latch */
#define CMD_RDSR         0x05U /* Read Status Register */
#define CMD_WRITE        0x02U /* Write data starting at address */
#define CMD_READ         0x03U /* Read data starting at address */
#define SR_WIP_BIT       0x01U /* Write-In-Progress flag in status register */
#define EEPROM_PAGE_SIZE 64U   /* Typical page size; check datasheet to avoid wrap-around */

void eeprom_init(void) {
    /* 1. Turn on peripheral clocks for GPIOA (AHB1) and SPI1 (APB2).
     *    Writing GPIO or SPI registers before enabling clocks is ignored or faults. */
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIOAEN;
    RCC->APB2ENR |= RCC_APB2ENR_SPI1EN;

    /* 2. Put PA5 (SCK), PA6 (MISO), and PA7 (MOSI) into Alternate Function mode (10b).
     *    Clear 2-bit mode fields first so stale reset/prior bits don't linger. */
    GPIOA->MODER &= ~((3U << (5 * 2)) | (3U << (6 * 2)) | (3U << (7 * 2)));
    GPIOA->MODER |=  ((2U << (5 * 2)) | (2U << (6 * 2)) | (2U << (7 * 2)));

    /* Set high output speed on PA5/PA6/PA7 for clean clock/data edges */
    GPIOA->OSPEEDR |= ((3U << (5 * 2)) | (3U << (6 * 2)) | (3U << (7 * 2)));

    /* Select AF5 (SPI1) for pins 5, 6, and 7 in AFR[0] (4 bits per pin) */
    GPIOA->AFR[0] &= ~((0xFU << (5 * 4)) | (0xFU << (6 * 4)) | (0xFU << (7 * 4)));
    GPIOA->AFR[0] |=  ((5U   << (5 * 4)) | (5U   << (6 * 4)) | (5U   << (7 * 4)));

    /* 3. Configure PA4 (CS) as a standard GPIO output (01b) and start HIGH (inactive) */
    GPIOA->MODER &= ~(3U << (4 * 2));
    GPIOA->MODER |=  (1U << (4 * 2));
    CS_HIGH();

    /* 4. Configure SPI1 in Control Register 1 (CR1):
     *    - MSTR: STM32 acts as SPI master (drives SCK and MOSI)
     *    - SSM + SSI: Software slave management with internal NSS high so floating
     *      NSS does not trigger a mode fault (MODF)
     *    - BR: Baud rate prescaler (/16 of PCLK2); tune to stay under slave max SCLK
     *    - CPOL=0, CPHA=0 (Mode 0), 8-bit frame, MSB first left at reset defaults */
    SPI1->CR1 = SPI_CR1_MSTR | SPI_CR1_SSM | SPI_CR1_SSI | (3U << SPI_CR1_BR_Pos);
    SPI1->CR2 = 0U;

    /* Enable SPI1 peripheral last once mode/clock settings are in place */
    SPI1->CR1 |= SPI_CR1_SPE;
}

/* Shifts out one byte on MOSI and simultaneously clocks in one byte from MISO */
static uint8_t spi1_xfer_byte(uint8_t tx_byte) {
    /* Wait until TX buffer is empty before loading next byte */
    while (!(SPI1->SR & SPI_SR_TXE)) {
    }

    /* Cast DR pointer to 8-bit so STM32F4xx performs an 8-bit data access */
    *((volatile uint8_t *)&SPI1->DR) = tx_byte;

    /* Wait until a full byte has shifted in and is ready to read */
    while (!(SPI1->SR & SPI_SR_RXNE)) {
    }

    /* Reading DR clears RXNE and prevents receive overrun (OVR) */
    return *((volatile uint8_t *)&SPI1->DR);
}

/* Ensures the last byte has completely left the shift register before raising CS */
static void spi1_wait_bus_idle(void) {
    while (!(SPI1->SR & SPI_SR_TXE)) {
    }
    while (SPI1->SR & SPI_SR_BSY) {
    }
}

/* Sends WREN so the EEPROM unlocks its write latch for the next write cycle */
static void eeprom_write_enable(void) {
    CS_LOW();
    (void)spi1_xfer_byte(CMD_WREN);
    spi1_wait_bus_idle();
    CS_HIGH();
}

/* Reads the EEPROM status register using a dummy byte (0xFF) to generate SCLK */
static uint8_t eeprom_read_status(void) {
    CS_LOW();
    (void)spi1_xfer_byte(CMD_RDSR);
    uint8_t status = spi1_xfer_byte(0xFFU);
    spi1_wait_bus_idle();
    CS_HIGH();
    return status;
}

/* Blocks until the EEPROM finishes its internal non-volatile write cycle (WIP -> 0) */
static void eeprom_wait_write_done(void) {
    while (eeprom_read_status() & SR_WIP_BIT) {
    }
}

/* Writes a single chunk that does NOT cross a page boundary */
static void eeprom_write_page_chunk(uint16_t addr, const uint8_t *src, uint16_t len) {
    eeprom_write_enable();

    CS_LOW();
    (void)spi1_xfer_byte(CMD_WRITE);
    (void)spi1_xfer_byte((uint8_t)(addr >> 8));   /* High byte of 16-bit address */
    (void)spi1_xfer_byte((uint8_t)(addr & 0xFFU)); /* Low byte of 16-bit address */

    for (uint16_t i = 0; i < len; i++) {
        (void)spi1_xfer_byte(src[i]);
    }

    spi1_wait_bus_idle();
    CS_HIGH(); /* Rising edge of CS starts the internal EEPROM programming cycle */

    eeprom_wait_write_done();
}

/* Public write helper: splits arbitrary-length writes so they never wrap within a page */
void eeprom_write_buffer(uint16_t addr, const uint8_t *data, uint16_t len) {
    if ((data == 0) || (len == 0U)) {
        return;
    }

    uint16_t remaining = len;
    while (remaining > 0U) {
        /* Bytes left until the end of the current page */
        uint16_t page_offset = addr % EEPROM_PAGE_SIZE;
        uint16_t space_in_page = EEPROM_PAGE_SIZE - page_offset;
        uint16_t chunk_len = (remaining < space_in_page) ? remaining : space_in_page;

        eeprom_write_page_chunk(addr, data, chunk_len);

        addr += chunk_len;
        data += chunk_len;
        remaining -= chunk_len;
    }
}

/* Sequential read starting at a 16-bit EEPROM address */
void eeprom_read_buffer(uint16_t addr, uint8_t *dst, uint16_t len) {
    if ((dst == 0) || (len == 0U)) {
        return;
    }

    CS_LOW();
    (void)spi1_xfer_byte(CMD_READ);
    (void)spi1_xfer_byte((uint8_t)(addr >> 8));
    (void)spi1_xfer_byte((uint8_t)(addr & 0xFFU));

    for (uint16_t i = 0; i < len; i++) {
        /* Shift out 0xFF dummy bytes to keep SCK running while reading MISO */
        dst[i] = spi1_xfer_byte(0xFFU);
    }

    spi1_wait_bus_idle();
    CS_HIGH();
}
```

A few things I'd highlight to you as the interviewer:

* I set `SSM` and `SSI` so hardware `NSS` doesn't accidentally trigger a mode fault (`MODF`), and I control `CS` directly with `BSRR`.
* In `spi1_xfer`, I read `SPI1->DR` after `RXNE` sets so the receive path stays drained and avoids overrun (`OVR`).
* Before raising `CS`, I wait for `TXE` and `BSY` to clear so the last clock edge finishes shifting out.
* For production code, I'd add loop timeouts so a stuck bus can't hang forever, and handle page boundaries if writing multiple bytes at once.
