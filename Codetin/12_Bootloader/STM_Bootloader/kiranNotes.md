### Notes  

- in stm32f4xx. memeory can be alisased eg 0x0000.0000 can be made same as 0x0800.0000
- in the flash memory the first 4 bytes should have MSP
- the second 4 bytes should are PC

- MSP points to a memory in RAM that is used as main stack
- PC gets loaded with address of the reset_handler, whcih contains the first instruction that the CPU executes.

## Exploring the ST's bootrom

### Boot configuration of STM32F4xx  

- there is boot mode selection pin that is used to tell the MCU from where does the boot happens.
- boot 1 is dont care and boot 0 is 0 then  main flash memeory
- boot 1 is 0 and boot 0 is 1 then system memory (system memory is nothing but bootROM equivalent in raspberry pi pico, system memory in stm32f4xx is used to store the bootrom)
- boot 1 is 1 and boot 0 is zero then from embedded SRAM.

### Activating ST's bootloader  

- system memory begins at 0x1FFF.0000
- identify the boot 0 pin and make it boot 1 to 0 and boot 0 to 1
- here is bootrom flowchart 

- when you are flashing the .hex file using UART and stm 
- so if you jump from bootrom to app, you cannot talk to the MCU same way you did for 

## Custom bootloader creation

### Transport protocol of my custom bootloader
- we are going to pick UART protocol
- we use UART 2 for comm tx and rx 
- UART 3 for debug
- we will place the bootloader in the memory in block 0 and block 1
- boot loader commands we will implement that we will send over the UART 2:
    - bl_get_ver 
    - bl_get_help
    - bl_get_cid
    - bl_get_status
    - bl_cmd_addr
    - bl_cmd_erase
    - bl_mem_erase
    - bl_mem_write
    - bl_end
- find the pins for UART 2 and UART 3 and and activate them using the HAL GUI and generate the code.
- once the bolilerplate code is generated, expore the code to identify the tx and rx functions from the HAL and then call them in main, so send some messages on the UART and see if it is being read using putty or terafrom. (it is optional for you make a wrapper of printf function so that it is easy for you to print something to the putty).
---
- pick a GPIO pin that makes will make custom bootloader decide weather to stay in the custom bootloader or to jump 
---
- now that the comm is tested to communicate
- in the main function add this logic, if the GPIO is pressed:
    - yes, then stay in the custom bootloader (if it says in the bootloader should go the function where it can wait for commands comming from UART 2)
    - no, then jump to application

### Jump to application function

```c
void jump_to_app(){
    // load the MSP
    // load the address of the reset handler
    // jump to app reset handler
}

```

## Application - simplest application

- make a new project for application, implement a LED that blink on IRQ
- modify the linker script so that the application is placed in the sector 3.
- vector table re-location
- when the application starts running, the MCU has to be told that the vector table of the application has to be refered.
- VTOR should be modified so that the user app IRQ are directed via the app vector table.
