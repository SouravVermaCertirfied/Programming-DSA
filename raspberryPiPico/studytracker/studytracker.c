/**
 * @file studytracker.c
 * @brief Raspberry Pi Pico / Pico 2 W Study Tracker with I2C OLED Display & Serial CLI
 * 
 * Hardware Connections:
 * - OLED SDA : GPIO 8 (Physical Pin 11) -> I2C0
 * - OLED SCL : GPIO 9 (Physical Pin 12) -> I2C0
 * 
 * Serial Commands Supported:
 * - 'get record'          : Displays all saved study session records (or "No records found")
 * - 'reset current timer' : Resets the countdown back to 60:00
 * - 'clear all record'    : Erases all stored records
 */

#include <string.h>
#include <stdio.h>
#include "pico/stdlib.h"
#include "hardware/i2c.h"

// --- I2C Screen Configuration (Dedicated Pins: GP8 & GP9) ---
#define I2C_SCREEN_PORT      i2c0
#define I2C_SCREEN_PIN_SDA   8       // Physical Pin 11 (GPIO 8)
#define I2C_SCREEN_PIN_SCL   9       // Physical Pin 12 (GPIO 9)
#define I2C_SCREEN_OLED_ADDR 0x3C    // Standard OLED I2C Address

#define OLED_WIDTH 128
#define OLED_HEIGHT 32
static uint8_t fb[OLED_HEIGHT / 8][OLED_WIDTH];

// Study Timer State (1 Hour = 3600 seconds)
static int remaining_seconds = 3600;
static bool timer_running = true;

// Study Session Records Storage (In-memory buffer)
#define MAX_RECORDS 20
#define RECORD_STR_LEN 32
static char study_records[MAX_RECORDS][RECORD_STR_LEN];
static int record_count = 0;

// Serial Command Buffer
static char serial_buf[64];
static int serial_idx = 0;

// --- I2C Screen Low-Level Functions ---
void i2c_screen_send_byte(uint8_t val, bool is_data) {
    uint8_t buf[2];
    buf[0] = is_data ? 0x40 : 0x00;
    buf[1] = val;
    i2c_write_blocking(I2C_SCREEN_PORT, I2C_SCREEN_OLED_ADDR, buf, 2, false);
}

void i2c_screen_init() {
    uint8_t cmds[] = {
        0xAE,       // Display off
        0xD5, 0x80, // Clock divide ratio
        0xA8, 0x1F, // Multiplex ratio (32 for 128x32)
        0xD3, 0x00, // Display offset
        0x40,       // Start line address
        0x8D, 0x14, // Charge pump
        0x20, 0x00, // Horizontal addressing mode
        0xA1,       // Segment re-map
        0xC8,       // COM output scan direction
        0xDA, 0x02, // COM pins hardware configuration
        0x81, 0x8F, // Contrast control
        0xD9, 0xF1, // Pre-charge period
        0xDB, 0x40, // VCOMH deselect level
        0xA4,       // Entire display on resume
        0xA6,       // Normal display
        0xAF        // Display on
    };
    for (int i = 0; i < sizeof(cmds); i++) {
        i2c_screen_send_byte(cmds[i], false);
    }
}

void i2c_screen_clear() {
    memset(fb, 0, sizeof(fb));
}

void draw_pixel(int x, int y, bool on) {
    if (x < 0 || x >= OLED_WIDTH || y < 0 || y >= OLED_HEIGHT) return;
    int page = y / 8;
    int bit = y % 8;
    if (on) {
        fb[page][x] |= (1 << bit);
    } else {
        fb[page][x] &= ~(1 << bit);
    }
}

void draw_large_char(int start_x, int start_y, char c, int scale) {
    const uint8_t *glyph = NULL;
    static const uint8_t font_digits[10][5] = {
        {0x3E, 0x51, 0x49, 0x45, 0x3E}, // 0
        {0x00, 0x42, 0x7F, 0x40, 0x00}, // 1
        {0x42, 0x61, 0x51, 0x49, 0x46}, // 2
        {0x21, 0x41, 0x45, 0x4B, 0x31}, // 3
        {0x18, 0x14, 0x12, 0x7F, 0x10}, // 4
        {0x27, 0x45, 0x45, 0x45, 0x39}, // 5
        {0x3C, 0x4A, 0x49, 0x49, 0x30}, // 6
        {0x01, 0x71, 0x09, 0x05, 0x03}, // 7
        {0x36, 0x49, 0x49, 0x49, 0x36}, // 8
        {0x06, 0x49, 0x49, 0x29, 0x1E}  // 9
    };
    static const uint8_t font_colon[5] = {0x00, 0x36, 0x36, 0x00, 0x00};
    static const uint8_t font_space[5] = {0x00, 0x00, 0x00, 0x00, 0x00};

    if (c >= '0' && c <= '9') {
        glyph = font_digits[c - '0'];
    } else if (c == ':') {
        glyph = font_colon;
    } else {
        glyph = font_space;
    }

    for (int col = 0; col < 5; col++) {
        uint8_t col_data = glyph[col];
        for (int row = 0; row < 7; row++) {
            if (col_data & (1 << row)) {
                for (int dx = 0; dx < scale; dx++) {
                    for (int dy = 0; dy < scale; dy++) {
                        draw_pixel(start_x + (col * scale) + dx, start_y + (row * scale) + dy, true);
                    }
                }
            }
        }
    }
}

void draw_large_string(int start_x, int start_y, const char *str, int scale) {
    int char_width = 5 * scale;
    int gap = 4;
    int cursor_x = start_x;
    while (*str) {
        draw_large_char(cursor_x, start_y, *str, scale);
        cursor_x += char_width + gap;
        str++;
    }
}

void i2c_screen_flush() {
    i2c_screen_send_byte(0x21, false);  
    i2c_screen_send_byte(0, false);  
    i2c_screen_send_byte(OLED_WIDTH - 1, false);
    
    i2c_screen_send_byte(0x22, false);  
    i2c_screen_send_byte(0, false);  
    i2c_screen_send_byte((OLED_HEIGHT / 8) - 1, false);

    uint8_t packet[(OLED_WIDTH * (OLED_HEIGHT / 8)) + 1];
    packet[0] = 0x40;
    memcpy(&packet[1], fb, sizeof(fb));
    i2c_write_blocking(I2C_SCREEN_PORT, I2C_SCREEN_OLED_ADDR, packet, sizeof(packet), false);
}

// Add a completed session to records
void add_study_record(const char *record_text) {
    if (record_count < MAX_RECORDS) {
        snprintf(study_records[record_count], RECORD_STR_LEN, "%s", record_text);
        record_count++;
    } else {
        for (int i = 0; i < MAX_RECORDS - 1; i++) {
            strcpy(study_records[i], study_records[i + 1]);
        }
        snprintf(study_records[MAX_RECORDS - 1], RECORD_STR_LEN, "%s", record_text);
    }
}

// Process incoming serial commands
void handle_serial_command(const char *cmd) {
    if (strcmp(cmd, "get record") == 0) {
        if (record_count == 0) {
            printf("No records found\n");
        } else {
            printf("--- Study Records (%d) ---\n", record_count);
            for (int i = 0; i < record_count; i++) {
                printf("[%d] %s\n", i + 1, study_records[i]);
            }
        }
    } 
    else if (strcmp(cmd, "reset current timer") == 0) {
        remaining_seconds = 3600;
        timer_running = true;
        printf("Timer reset to 60:00\n");
    } 
    else if (strcmp(cmd, "clear all record") == 0) {
        record_count = 0;
        printf("All records cleared\n");
    } 
    else if (strlen(cmd) > 0) {
        printf("Unknown command: '%s'\n", cmd);
    }
}

int main() {
    // 1. Initialize USB Serial FIRST so the COM port immediately registers on your PC
    stdio_init_all();
    sleep_ms(1500); // Give the OS time to enumerate the USB device
    printf("\n\n[BOOT] Study Tracker Starting...\n");

    // 2. Initialize I2C0 for the screen on GP8 (SDA) and GP9 (SCL)
    i2c_init(I2C_SCREEN_PORT, 400 * 1000);
    gpio_set_function(I2C_SCREEN_PIN_SDA, GPIO_FUNC_I2C);
    gpio_set_function(I2C_SCREEN_PIN_SCL, GPIO_FUNC_I2C);
    gpio_pull_up(I2C_SCREEN_PIN_SDA);
    gpio_pull_up(I2C_SCREEN_PIN_SCL);

    // Check if I2C device is responding before sending commands
    uint8_t rxdata;
    int result = i2c_read_blocking(I2C_SCREEN_PORT, I2C_SCREEN_OLED_ADDR, &rxdata, 1, false);
    if (result < 0) {
        printf("[ERROR] OLED Screen not detected on GP8/GP9! Check your wiring.\n");
    } else {
        i2c_screen_init();
        printf("[INIT] OLED Screen initialized successfully.\n");
    }

    printf("Ready for serial commands: 'get record' | 'reset current timer' | 'clear all record'\n");

    absolute_time_t next_second = delayed_by_ms(get_absolute_time(), 1000);

    while (true) {
        // Non-blocking Serial Input Polling
        int c = getchar_timeout_us(0);
        if (c != PICO_ERROR_TIMEOUT) {
            if (c == '\r' || c == '\n') {
                serial_buf[serial_idx] = '\0';
                handle_serial_command(serial_buf);
                serial_idx = 0;
            } else if (serial_idx < sizeof(serial_buf) - 1) {
                serial_buf[serial_idx++] = (char)c;
            }
        }

        // Handle 1-second countdown timer
        if (absolute_time_diff_us(get_absolute_time(), next_second) <= 0) {
            if (timer_running && remaining_seconds > 0) {
                remaining_seconds--;
                if (remaining_seconds == 0) {
                    add_study_record("Completed 1-Hour Session");
                    printf("Study session completed and logged!\n");
                }
            }
            next_second = delayed_by_ms(next_second, 1000);
        }

        // Update OLED Display
        int mins = remaining_seconds / 60;
        int secs = remaining_seconds % 60;
        char time_str[16];
        snprintf(time_str, sizeof(time_str), "%02d:%02d", mins, secs);

        i2c_screen_clear();
        draw_large_string(6, 2, time_str, 4);
        i2c_screen_flush();

        sleep_ms(20); 
    }

    return 0;
}