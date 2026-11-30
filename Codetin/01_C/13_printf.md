## `printf()` — Dedicated Reference

Declared in `<stdio.h>`, `printf()` formats and writes output to `stdout` (standard output) according to a `format` string and optional arguments.

```c
int printf(const char *restrict format, ...);

```

---

### How `printf()` Works

`printf()` scans `format` left to right:

* **Ordinary text:** Copied directly to `stdout` until a `%` or `\` escape sequence is encountered.
* **Escape sequences:** Control characters inside string literals—such as `\n` (newline), `\t` (horizontal tab), `\"` (double quote), `\\` (backslash), and `%%` (literal `%` sign).
* **Conversion specifiers:** Begin with `%` and format the corresponding argument value into characters.

---

### Conversion Specifier Anatomy

A specifier follows the general structure `%[flags][width][.precision][length]type`:

* **Flags:** `-` (left-align within width), `+` (always show `+` or `-` for signed numbers), ` ` (space before positive signed numbers), `0` (pad with leading zeros instead of spaces), `#` (alternate form such as `0x` for hex).
* **Width:** Minimum number of characters to output (pads with spaces or zeros if shorter).
* **Precision:** After `.`—minimum digits for integers, decimal places for floating-point (`%.2f`), or maximum characters for strings (`%.10s`).
* **Length modifiers:** `h`/`hh` (short/signed char), `l` (`long`, or wide string/char), `ll` (`long long`), `z` (`size_t`).

---

### Common Specifiers & Examples

| Specifier | Argument Type | Example | Output (for `n = 42`, `pi = 3.14159`, `s = "Hi"`) |
| --- | --- | --- | --- |
| `%d`, `%i` | `int` | `printf("%d", n)` | `42` |
| `%u` | `unsigned int` | `printf("%u", n)` | `42` |
| `%ld`, `%lld` | `long`, `long long` | `printf("%lld", big)` | depends on `big` |
| `%zu` | `size_t` | `printf("%zu", sizeof(int))` | `4` (platform-dependent) |
| `%f`, `%F` | `double` (promoted from `float`) | `printf("%.2f", pi)` | `3.14` |
| `%e`, `%E` | `double` | `printf("%.2e", pi)` | `3.14e+00` |
| `%g`, `%G` | `double` | `printf("%g", pi)` | `3.14159` |
| `%c` | `int` (from `char`) | `printf("%c", 'A')` | `A` |
| `%s` | `const char *` | `printf("[%6s]", s)` | `[    Hi]` |
| `%p` | `void *` | `printf("%p", (void *)ptr)` | implementation-defined hex address |

---

### Return Value & Buffering

* **Return value:** Returns the total number of characters written to `stdout`, or a negative value if an output or encoding error occurs.
* **Buffering:** `stdout` is typically line-buffered when connected to an interactive terminal (flushing on `\n`) and block-buffered when redirected to a file or pipe. Use `fflush(stdout)` when you need partial lines without `\n` to appear immediately.

---

### Common Pitfalls & Safe Practices

1. **Type mismatches:** Passing the wrong argument type for a specifier (such as `%d` for a `long` or `double`, or `%s` for a non-null-terminated buffer) causes undefined behaviour. Note that `float` arguments in variadic functions like `printf()` are promoted to `double`, so `%f` handles both `float` and `double` values.
2. **Untrusted format strings:** Never pass user-supplied input directly as the format string (`printf(user_input)`), because `%` specifiers in the input will be interpreted as format commands. Always use a constant format string such as `printf("%s", user_input)`.
3. **Casting pointers for `%p`:** Convert pointers to `(void *)` when using `%p` so types match cleanly.

---

### Short Example

```c
#include <stdio.h>

int main(void) {
    const char *item = "Notebook";
    int qty = 3;
    double price = 45.5;

    printf("%-12s %3d x %6.2f = %7.2f\n", item, qty, price, qty * price);
    return 0;
}

```