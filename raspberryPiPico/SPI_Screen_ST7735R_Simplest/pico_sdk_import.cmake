cmake_minimum_required(VERSION 3.13)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

# == DO NOT EDIT THE FOLLOWING LINES for the Raspberry Pi Pico VS Code Extension to work ==
if(WIN32)
    set(USERHOME $ENV{USERPROFILE})
else()
    set(USERHOME $ENV{HOME})
endif()
set(sdkVersion 2.3.1)
set(toolchainVersion 15_2_Rel1)
set(picotoolVersion 2.3.1)
set(picoVscode ${USERHOME}/.pico-sdk/cmake/pico-vscode.cmake)
if (EXISTS ${picoVscode})
    include(${picoVscode})
endif()
# ====================================================================================

set(PICO_BOARD pico2_w CACHE STRING "Board type")

# Pull in Raspberry Pi Pico SDK (must be before project)
include(pico_sdk_import.cmake)

project(study_tracker C CXX ASM)

# Initialise the Raspberry Pi Pico SDK
pico_sdk_init()

add_executable(study_tracker
    studytracker.c
)

pico_set_program_name(study_tracker "study_tracker")
pico_set_program_version(study_tracker "0.1")

# Enable USB stdio, disable UART
pico_enable_stdio_uart(study_tracker 0)
pico_enable_stdio_usb(study_tracker 1)

# Include current directory so it finds lwipopts.h
target_include_directories(study_tracker PRIVATE
    ${CMAKE_CURRENT_LIST_DIR}
)

# Add libraries required for SPI display and Wi-Fi web server
target_link_libraries(study_tracker
    pico_stdlib
    hardware_spi
    pico_cyw43_arch_lwip_poll
)

pico_add_extra_outputs(study_tracker)