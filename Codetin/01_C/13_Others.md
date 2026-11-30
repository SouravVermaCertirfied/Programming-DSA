### `getchar()`

* **Header & Signature:** `<stdio.h>` — `int getchar(void);`
* **Purpose:** Reads a single character from `stdin`.
* **Return Value:** Returns the character read as an `int` (converted via `unsigned char` to `int`), or `EOF` on end-of-file or read error.
* **Key Quirks:** Typically line-buffered on interactive terminals, meaning input arrives after `Enter` is pressed and leaves the trailing newline (`\n`) in `stdin` for the next read.

---

### `getc()`

* **Header & Signature:** `<stdio.h>` — `int getc(FILE *stream);`
* **Purpose:** Reads the next character from the given `FILE *stream` (such as `stdin` or an opened file pointer).
* **Return Value:** Returns the character as an `int`, or `EOF` on end-of-file or error.
* **Key Quirks:** Behaviorally equivalent to `fgetc()`, except `getc()` may be implemented as a macro—so avoid passing expressions with side effects (like `*fp++`) as the `stream` argument.

---

### `getch()`

* **Header & Signature:** Non-standard `<conio.h>` (common on DOS/Windows toolchains such as Turbo C or MinGW).
* **Purpose:** Reads a single keystroke directly from the console without waiting for `Enter`.
* **Return Value:** Returns the key code (typically as an `int`).
* **Key Quirks:** Does not echo the pressed character to the screen, making it common in older console menus or password prompts, but non-portable outside supported Windows/DOS environments.

---

### `printf()`

* **Header & Signature:** `<stdio.h>` — `int printf(const char *format, ...);`
* **Purpose:** Writes formatted text and values to `stdout` using format specifiers and escape sequences (`\n`, `\t`, `\\`, `%%`).
* **Return Value:** Returns the total number of characters transmitted, or a negative value if an output or encoding error occurs.
* **Key Quirks:** Format specifiers must match argument types (for example, `%d` for `int`, `%lf` or `%f` for `double` in variadic arguments) to avoid undefined behaviour.

---

### `putc()`

* **Header & Signature:** `<stdio.h>` — `int putc(int ch, FILE *stream);`
* **Purpose:** Writes a single character `ch` (converted to `unsigned char`) to the specified output `stream` (`stdout` or a file pointer).
* **Return Value:** Returns the written character cast to `int`, or `EOF` if a write error occurs.
* **Key Quirks:** Similar to `fputc()`, but may be implemented as a macro that evaluates `stream` (and potentially `ch`) more than once—keep arguments free of side effects.

---