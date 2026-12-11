### Vector Table Offset Register

- by default MCU assumes that vector table isat 0x0000.0000. so when when we have switched to App, the MCU should start refer to App VT which may not be at 0x0000.0000
- since VT is the first thing to be run, VT is kept as the first thing in the app.
- VTOR is updated by rest handler of the app and not the reset handler of the bootloader.

### Command format

| length to follow | comaond code | CRC |

so if sizes are:,

length to follow = 1 byte
command code = 1 byte
CRC = 4 byte
totoal size of the packet becomes 