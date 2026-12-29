# SPI (Serial Peripheral Interface)

SPI is a - serial communication: 
- Full-duplex
- Synchronous (uses clk)
- "Push-Pull" architecture (for  higher data rates) 
- 4 Pin - SPI also work in Tx only / Rx only modes. for that you can remove one of the pins MISO/MOSI.
- Shift Register
- No built-in addressing and `ACK`

Good read on : [SPI Protocol Deep Dive: Clock Polarity, Phase, and Multi-Slave Design](https://nerdyelectronics.com/spi-protocol-deep-dive/#daisy-chain)

## 1. Physical Layer (PHY)

SPI is a 4-wire interface. 

* **SCLK (Serial Clock):** clock signal generated Controller.
* **MOSI**: to slave sent by master
* **MISO**: to master sent by slave
* **CS/SS**: (Chip/Slave Select) - A dedicated line for each Target. The Controller pulls this line **Low** to activate a specific device.



## 2. Logic & Data Transmission

SPI operates on a **Shift Register** principle. As a bit is shifted out of the Controller, a bit is simultaneously shifted in from the Target.

* **Full-Duplex:** Communication occurs in both directions at the same time.
* **No Acknowledgement:** Unlike I2C, SPI has no hardware-level ACK/NACK. The Controller assumes the Target is receiving.
* **Push-Pull Drive:** SPI lines are actively driven High and Low, allowing for much steeper signal edges and higher speeds ($10\text{ MHz}$ to $100\text{ MHz}+$).

### Push Pull

---

## 3. Clock Polarity (CPOL) and Phase (CPHA)

SPI is flexible regarding how data is sampled. There are four distinct "Modes" defined by two parameters:

* **CPOL (Polarity):** Defines the idle state of the clock.  `0`: Clock idles Low.  `1`: Clock idles High. 

* **CPHA (Phase):** Defines which clock edge captures the data.  `0`: Data sampled on the  irst edge.
 `1`: Data sampled on the second edge.

![Four Modes Diagram](https://cdn.mikroe.com/knowlegebase/uploads/2016/07/15005430/spimodes.png)

<details><summary> Tabular form </summary>

| Mode | CPOL | CPHA | Means |
| --- | --- | --- | --- |
| **0** | 0 | 0 | idle is low , and sampling will be done in 1st edge |
| **1** | 0 | 1 | idle is low , and sampling will be done in 2nd edge |
| **2** | 1 | 0 | idle is high, and sampling will be done in 1nd edge |
| **3** | 1 | 1 | idle is high, and sampling will be done in 2nd edge |

</details>

## 4. Bus Topologies and Variant

There are two primary ways to connect multiple Targets to a single Controller:

1. **Standard (Independent) CS:** Each Target has its own dedicated Chip Select line. This is the most common and fastest method.
2. **Daisy Chaining:** The MISO of one Target is connected to the MOSI of the next. Data overflows from one device to the other like a single long shift register.
3. **Protocol Variation**: Dual/Quad SPI (**QSPI**) (using 2 or 4 bidirectional data lines for higher read throughput, common on external flash) and 3-wire SPI (bidirectional data line).


## 5. SPI vs. I2C: Technical Comparison

| Feature | SPI | I2C |
| --- | --- | --- |
| **Throughput** | High (Up to $100\text{ Mbps}+$) | Low/Medium (Up to $3.4\text{ Mbps}$) |
| **Hardware Complexity** | Simple (Shift Registers) | Complex (State Machines) |
| **Pin Efficiency** | Poor ($3 + N$ devices) | Excellent (Always 2) |
| **Communication** | Full-Duplex | Half-Duplex |
| **Flow Control** | None | Clock Stretching |

## Internal block diagram SPI in STM32F4xx

<img src="img\SPI_BlockDiagram.png"
     alt="SPI Block Diagram"
     style="max-width: 500px; height: auto; display: block; margin: 0 auto;">

## 7. Critical Design Constraints

* **Distance:** SPI is highly susceptible to noise over long distances due to the lack of differential signaling and high speeds.
* **Reflections:** At high SCLK frequencies, traces must be treated as transmission lines to avoid signal reflections.
* **Power:** Since it uses push-pull CMOS outputs, it generally consumes more power during high-speed switching than I2C's open-drain setup.

## 8. SPI in 3-pin mode

### When This 3-Pin Setup Works

* **No commands or register writes needed:** Because the master never needs to send configuration bytes, mode settings, or memory addresses to the slave, `MOSI` is unnecessary. Eg: ADC chips, rotary encoders, or simple sensors shift out measurement bits on `MISO` automatically as soon as `CS` goes active and the master toggles `SCK`.


### When Omitting MOSI Breaks Things

* **Devices that require commands or addresses first:** Most flash memories, RTCs, displays, and programmable sensors require the master to send an opcode or register address on `MOSI` before they output data on `MISO`.
* **Unconfigured hardware defaults:** If a sensor powers up in a sleep state, wrong resolution, or different SPI mode and needs a setup byte over `MOSI`, you will not be able to configure it.
* **Leaving the slave's MOSI input floating:** On the slave side, an unconnected `MOSI` pin should be tied to a known logic level (`VDD` or `GND`) via a pull resistor rather than left floating, so internal logic does not draw extra current or misread noise.

