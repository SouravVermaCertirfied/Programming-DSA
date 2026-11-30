## `fflush()` — Dedicated Reference

Declared in `<stdio.h>`, `fflush()` flushes buffered data on an output or update stream (`FILE *`) so pending bytes are written out immediately.

```c
int fflush(FILE *stream);

```

---

### How `fflush()` Works

Standard I/O streams often buffer data in memory before making system calls to write to a terminal, file, or pipe:

* **Non-null `stream`:** Flushes buffered output on `stream` if the stream was opened for writing or updating and its last operation was not an input operation.
* **`NULL` argument (`fflush(NULL)`):** Flushes all open output and update streams in the program at once.
* **`stdout` prompts:** Interactive terminals usually line-buffer `stdout` (flushing on `\n`). If you print a prompt without `\n`—such as `printf("Enter choice: ");`—calling `fflush(stdout)` ensures the prompt appears before the program blocks waiting for input.

---

### Return Value & Error Handling

* **`0`:** Flushing succeeded (or `stream` was `NULL` and all eligible streams flushed cleanly).
* **`EOF`:** A write or stream error occurred while flushing, and the stream's error indicator is set.

```c
printf("Saving progress...");
if (fflush(stdout) == EOF) {
    perror("fflush failed");
}

```

---

### Common Pitfalls & Safe Practices

1. **Calling `fflush(stdin)` is undefined behaviour in standard C:** The C standard defines `fflush()` for output streams and update streams whose most recent operation was not input—not for input streams like `stdin`. While some older Windows/DOS toolchains provided non-standard extensions for `fflush(stdin)`, relying on it is non-portable and invalid standard C.
2. **Clearing leftover `stdin` characters portably:** If a previous read left characters (such as a trailing `\n` or invalid text) in `stdin`, drain them with a loop instead of `fflush(stdin)`:
```c
int ch;
while ((ch = getchar()) != '\n' && ch != EOF) {
    /* discard remaining characters on the line */
}

```


3. **Switching between reads and writes on an update stream (`r+`, `w+`, `a+`):** Standard C requires an intervening file-positioning call (`fseek`, `fsetpos`, `rewind`) or `fflush()` when switching direction on an update stream (except after reading `EOF`).

---

### Short Example

```c
#include <stdio.h>

int main(void) {
    printf("Enter an integer: ");
    fflush(stdout); /* ensure prompt shows even without a trailing newline */

    int value;
    if (scanf("%d", &value) != 1) {
        printf("Invalid number.\n");
        return 1;
    }

    printf("You entered: %d\n", value);
    return 0;
}

```