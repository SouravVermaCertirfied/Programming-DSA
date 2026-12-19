# C++ Templates: Interview Prep & Explainer Notes

Templates enable **compile-time polymorphism** in C++. Instead of writing separate functions or classes for every type, you write one parameterized blueprint. The compiler generates concrete code for the types you actually use—a process called **template instantiation**.

---

## 1. Function Templates & Type Deduction

A function template defines a family of functions parameterized by types (`typename` or `class`) or non-type values.

```cpp
#include <iostream>

template <typename T>
T maxVal(T a, T b) {
    return (a > b) ? a : b;
}

int main() {
    std::cout << maxVal(10, 20) << '\n';       // Deduces T = int
    std::cout << maxVal<double>(3, 4.5) << '\n'; // Explicit T = double
}

```

### Key Interview Points

* **Type deduction rules:** Passing `maxVal(3, 4.5)` fails deduction because `int` and `double` conflict unless you specify `<double>` or add a second template parameter `typename U`.
* **Non-type template parameters (NTTPs):** Templates can take values (such as `std::size_t N`, integers, enums, or pointers/references with static storage), not just types.

---

## 2. Class Templates & Explicit Instantiation

Class templates generalize data structures and wrappers across types or compile-time constants.

```cpp
template <typename T, std::size_t Capacity>
class FixedBuffer {
    T data_[Capacity];
    std::size_t size_ = 0;

public:
    bool push(const T& value) {
        if (size_ >= Capacity) return false;
        data_[size_++] = value;
        return true;
    }

    std::size_t size() const noexcept { return size_; }
};

```

### Key Interview Points

* **Two-phase name lookup:** Non-dependent names are checked at template definition time; dependent names (names that depend on a template parameter) are checked at instantiation time.
* **Definitions in headers:** Because the compiler needs the full template definition to instantiate it for a type in another translation unit, template definitions usually live in header files (unless using **explicit instantiation** to pre-generate specific types in a `.cpp` file).
* **Code bloat:** Instantiating a template with ten different types generates ten separate sets of machine code. Extract non-type-dependent logic into a non-template base class when needed.

---

## 3. Template Specialization

Specialization lets you customize behavior for specific types or type categories.

### Partial vs. Full Specialization

* **Full specialization:** Provides a custom implementation for one exact type combination (`template <> struct Printer<bool>`). Allowed for both class and function templates.
* **Partial specialization:** Restricts some parameters while keeping others generic (`template <typename T> struct Box<T*>`). **Allowed for class templates, not function templates**—overload function templates instead.

```cpp
template <typename T>
struct TypeLabel {
    static constexpr const char* name = "generic";
};

// Partial specialization for pointers
template <typename T>
struct TypeLabel<T*> {
    static constexpr const char* name = "pointer";
};

// Full specialization for bool
template <>
struct TypeLabel<bool> {
    static constexpr const char* name = "bool";
};

```

---

## 4. Variadic Templates & Parameter Packs

Variadic templates accept zero or more template arguments (`typename... Args`) and function arguments (`Args&&... args`).

```cpp
#include <iostream>
#include <utility>

template <typename... Args>
void printAll(Args&&... args) {
    // C++17 fold expression
    ((std::cout << std::forward<Args>(args) << ' '), ...);
    std::cout << '\n';
}

```

### Key Interview Points

* **Fold expressions (C++17):** Simplify operations over parameter packs without writing recursive base-case overloads.
* **Perfect forwarding (`std::forward`):** Pairs with universal/forwarding references (`T&&` in a deduced context) to preserve lvalue vs. rvalue value categories when passing arguments onward.

---

## 5. SFINAE, `if constexpr`, and C++20 Concepts

Modern C++ gives cleaner tools than older metaprogramming tricks for constraining templates.

| Mechanism | Standard | How It Works | Interview Takeaway |
| --- | --- | --- | --- |
| **SFINAE** | C++98 / C++11 | *Substitution Failure Is Not An Error*—invalid type substitutions during overload resolution remove that candidate instead of failing compilation. | Classic interview concept; heavily used in pre-C++20 `std::enable_if` codebases. |
| **`if constexpr`** | C++17 | Discards the untaken branch at compile time so type-invalid code in that branch does not fail to compile. | Replaces many recursive template base cases and `enable_if` branches. |
| **Concepts & `requires`** | C++20 | Expresses explicit semantic constraints on template arguments directly in signatures. | Produces clearer compiler errors and cleaner code than SFINAE. |

```cpp
#include <concepts>
#include <type_traits>

template <typename T>
concept Integral = std::is_integral_v<T>;

template <Integral T>
T doubleIfEven(T value) {
    if constexpr (sizeof(T) <= 4) {
        return value * 2;
    } else {
        return value;
    }
}

```

---

## Quick Interview Cheat Sheet

* **Templates vs. macros:** Templates are type-checked by the compiler; preprocessor macros do blind text substitution.
* **Templates vs. runtime polymorphism (`virtual`):** Templates resolve at compile time (zero vtable overhead, enables inlining, larger binary if over-instantiated); virtual functions resolve at runtime via vtable/vptr.
* **Dangling / two-phase gotcha:** Use `typename` when naming a dependent nested type (e.g., `typename T::value_type`) and `template` before a dependent member template call (`obj.template parse<int>()`).