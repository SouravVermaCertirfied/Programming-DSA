
# `enum` in C — Interview One-Pager

An **enumeration (`enum`)** defines a named set of integer constants, making state flags, error codes, and option sets readable instead of scattering magic numbers through code.

```c
enum Status {
    STATUS_OK = 0,
    STATUS_ERR,
    STATUS_RETRY = 10
};

```

---

### Core Rules & Mechanics

* **Underlying type is an integer:** Enumerators represent integer constant expressions (`int` by default in standard C, or a compatible integer type depending on values and compiler/standard). Unspecified values start at `0` and increment by `1` from the previous enumerator (`STATUS_ERR` becomes `1`, then `STATUS_RETRY` resets to `10`).
* **Duplicate values are allowed:** Two names can map to the same integer value (useful for aliases), and values can be negative or non-contiguous.
* **Scope:** Enumerator constants follow block/file scope rules—if declared at file scope, names cannot collide with other identifiers in the same namespace.
* **Type safety is weak in C:** Unlike C++ `enum class`, C `enum` values implicitly convert to and from `int`, and compilers generally do not prevent assigning an out-of-range integer to an `enum` variable (though modern compilers warn on unhandled `switch` cases with `-Wswitch`).

---

### Common Interview Gotchas

* **`sizeof(enum ...)` is not fixed to `1` or `2`:** It equals the size of the chosen underlying integer type (often `sizeof(int)` on standard compilers, though implementations can pick a smaller or larger integer type to fit the range).
* **No automatic string conversion or bounds check:** An `enum` holds an integer, not a string name—write a helper function or lookup table for logging/debugging, and validate external inputs before casting.
* **Bitmasking with `enum`:** Possible for small flag sets (`1U << 0`, `1U << 1`), though `unsigned` types or explicit bitmask helpers avoid signedness/width surprises.
* **Forward declarations:** Standard C historically restricted forward-declaring incomplete `enum` types (newer C standards like C23 added fixed underlying types, whereas C99/C11/C17 require the full definition before complete type use—good to clarify if asked).

---

### Quick Cheat Sheet

| Question / Topic | Crisp Interview Takeaway |
| --- | --- |
| Why use `enum`? | Self-documenting named integer constants; easier refactoring and `switch` readability than `#define` magic numbers |
| Default starting value? | `0`, incrementing by `+1` unless explicitly assigned |
| Type safety in C? | Weak—implicitly converts to `int`; enable `-Wswitch` to catch missing cases |
| `enum` vs `#define`? | `enum` respects C scoping rules and appears in debuggers; `#define` is pure preprocessor text replacement |