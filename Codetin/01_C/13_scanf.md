## `scanf()` — Dedicated Reference

Declared in `<stdio.h>`, `scanf()` reads formatted input from `stdin` (standard input) and writes parsed values into memory addresses you supply.

```c
int scanf(const char *restrict format, ...);

```

---

### How `scanf()` Works

`scanf()` scans the input stream left to right according to the `format` string:

* **Whitespace in the format string:** Any space, tab, or newline in `format` matches zero or more whitespace characters in `stdin` (stopping at the first non-whitespace character).
* **Ordinary characters:** Non-whitespace characters other than `%` must match the next input character directly.
* **Conversion specifiers:** Begin with `%` and tell `scanf()` how to parse and store the next value.

---

### Common Conversion Specifiers

| Specifier | Expected Argument Type | Behaviour Notes |
| --- | --- | --- |
| `%d`, `%i` | `int *` | `%d` reads decimal; `%i` also parses `0x` hex and leading `0` octal |
| `%u` | `unsigned int *` | Reads an unsigned decimal integer |
| `%ld`, `%lld` | `long *`, `long long *` | Longer signed integer widths |
| `%f` | `float *` | Reads a floating-point number |
| `%lf` | `double *` | Reads a `double` (unlike `printf()`, `%lf` matters in `scanf()`) |
| `%c` | `char *` | Reads the **next** character, including spaces and `\n`; does **not** skip whitespace |
| `%s` | `char *` | Skips leading whitespace; reads until the next whitespace character and appends `\0` |
| `%[^\n]` | `char *` | Scanset that reads until `\n` (does not consume the `\n` itself); add a width limit to prevent overflow |

---

### Return Value & Error Handling

Always check the return value instead of assuming input succeeded:

* **Positive integer `N`:** Number of target fields successfully matched and assigned.
* **`0`:** Matching failure occurred immediately (for example, typing `abc` when `%d` expects a number). The offending character stays in `stdin`.
* **`EOF`:** End-of-file or a read error occurred before any conversion completed.

```c
int age;
if (scanf("%d", &age) != 1) {
    fprintf(stderr, "Invalid integer input.\n");
}

```

---

### Common Pitfalls & Safe Practices

1. **Missing `&` on scalar variables:** Passing `age` instead of `&age` passes an integer value as a pointer address, causing undefined behaviour. For a `char name[32]` array, `name` already decays to `&name[0]`.
2. **Unbounded `%s` buffer overflows:** A bare `%s` can write past the end of a fixed array if the user types a long word. Use a maximum field width one less than the array size:
```c
char city[32];
scanf("%31s", city);

```


3. **Leftover `\n` before `%c`:** Reading `%d` stops before the `Enter` key (`\n`). A following `scanf("%c", &ch)` will grab that `\n` unless you write `scanf(" %c", &ch)` (leading space) to skip whitespace.
4. **Reading full lines with spaces:** `%s` stops at spaces. For line-oriented input, `fgets()` paired with `sscanf()` is usually safer and easier to recover from bad input than `scanf()` alone.

---

### Short Example

```c
#include <stdio.h>

int main(void) {
    char name[30];
    int score;

    printf("Enter first name and score: ");
    if (scanf("%29s %d", name, &score) == 2) {
        printf("Name: %s | Score: %d\n", name, score);
    } else {
        printf("Could not read valid input.\n");
    }

    return 0;
}

```