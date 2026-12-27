Assume `sizeof(int) == 4` and `sizeof(void*) == sizeof(int*) == sizeof(int(*)[6]) == 8` unless noted otherwise.

---

### Part 1: Basic Indexing & Pointer Equivalence

1. **Row vs. Column Steps**
```c
int arr[3][4] = {
    {10, 20, 30, 40},
    {50, 60, 70, 80},
    {90, 100, 110, 120}
};
printf("%d %d\n", *(*(arr + 1) + 2), *(arr[2] + 1));

```


2. **Negative & Out-of-Row Offsets Within Contiguous Memory**
```c
int arr[2][3] = {
    {1, 2, 3},
    {4, 5, 6}
};
printf("%d %d\n", *(arr[1] - 1), *(*(arr + 0) + 4));

```


3. **Address-of Row vs. Address-of First Element**
```c
int arr[2][3] = {
    {5, 10, 15},
    {20, 25, 30}
};
printf("%d\n", (arr[1] == *(arr + 1)));
printf("%d\n", ((void*)arr[1] == (void*)&arr[1][0]));

```



---

### Part 2: `sizeof` and Array Decay Traps

4. **`sizeof` on Decayed vs. Non-Decayed Expressions**
```c
int arr[5][6];
printf("%zu %zu %zu\n", sizeof(arr), sizeof(arr + 2), sizeof(*(arr + 2)));

```


5. **`sizeof` After Adding an Offset**
```c
int arr[4][5];
printf("%zu %zu\n", sizeof(*(arr + 1) + 2), sizeof(*(*(arr + 1) + 2)));

```


6. **Pointer to Entire 2D Array (`&arr`)**
```c
int arr[2][4] = {
    {1, 2, 3, 4},
    {5, 6, 7, 8}
};
int (*p)[2][4] = &arr;
printf("%zu %d\n", sizeof(*p), (*p)[1][3]);

```



---

### Part 3: Pointer Subtraction & Casting

7. **Subtracting Two Row Pointers**
```c
int arr[5][6];
printf("%td\n", (arr + 4) - (arr + 1));

```


8. **Subtracting Two `int *` Pointers Across Rows**
```c
int arr[3][4];
int *p1 = &arr[0][0];
int *p2 = &arr[2][1];
printf("%td\n", p2 - p1);

```


9. **Casting Row Pointer to `char *`**
```c
int arr[2][3] = {
    {100, 200, 300},
    {400, 500, 600}
};
char *cp = (char *)(arr + 1);
printf("%d\n", *(int *)cp);

```



---

### Part 4: Tricky Interview Synthesis

10. **Mixed Dereference & Subscript**
```c
int arr[3][3] = {
    {2, 4, 6},
    {8, 10, 12},
    {14, 16, 18}
};
int (*rowPtr)[3] = arr + 1;
printf("%d %d %d\n", rowPtr[0][2], rowPtr[1][0], *(*rowPtr + 1));

```



<details><summary>Answers </summary>

Here is the complete answer key and step-by-step explanation for all 10 problems, using the same assumptions (`sizeof(int) == 4` and pointer size `== 8`).

---

### Part 1: Basic Indexing & Pointer Equivalence

#### 1. Row vs. Column Steps

* **Output:** `70 100`
* **Explanation:**
* `*(*(arr + 1) + 2)`: `arr + 1` points to row `1` (`{50, 60, 70, 80}`). Dereferencing gives row `1` (which decays to `&arr[1][0]`), and `+ 2` moves two `int`s to `&arr[1][2]`. Dereferencing yields `arr[1][2]`, which is `70`.
* `*(arr[2] + 1)`: `arr[2]` is row `2` (`{90, 100, 110, 120}`), decaying to `&arr[2][0]`. Adding `1` moves one `int` to `&arr[2][1]`, and dereferencing yields `arr[2][1]`, which is `100`.



#### 2. Negative & Out-of-Row Offsets Within Contiguous Memory

* **Output:** `3 5` (with undefined behavior caveat in standard C/C++)
* **Explanation:**
* `*(arr[1] - 1)`: `arr[1]` decays to `&arr[1][0]` (`4`). Moving back by `-1` `int` points to the element immediately preceding `arr[1][0]` in row-major memory, which is `arr[0][2]` (`3`). *(Note: strictly speaking, pointer arithmetic outside a single row's bounds is undefined behavior in C/C++, though contiguous layout makes `3` the typical value on flat hardware.)*
* `*(*(arr + 0) + 4)`: `*(arr + 0)` decays to `&arr[0][0]` (`1`). Adding `+ 4` advances four `int`s across the row boundary to `arr[1][1]`, which is `5`.



#### 3. Address-of Row vs. Address-of First Element

* **Output:**
```text
1
1

```


* **Explanation:**
* `arr[1] == *(arr + 1)`: Both expressions refer to row `1` (`int [3]`), which decays to `int *` pointing to `arr[1][0]`. They compare equal (`1` / true).
* `(void*)arr[1] == (void*)&arr[1][0]`: The start address of row `1` (`arr[1]`, decayed to `int *`) is identical in memory to the address of its first element (`&arr[1][0]`). Casting both to `void*` makes the comparison well-defined and true (`1`).



---

### Part 2: `sizeof` and Array Decay Traps

#### 4. `sizeof` on Decayed vs. Non-Decayed Expressions

* **Output:** `120 8 24`
* **Explanation:**
* `sizeof(arr)`: `arr` is not decayed here; it is the full `int [5][6]` array (`5 * 6 * 4 = 120` bytes).
* `sizeof(arr + 2)`: Pointer arithmetic decays `arr` to `int (*)[6]`, so `arr + 2` is a pointer (`8` bytes).
* `sizeof(*(arr + 2))`: `*(arr + 2)` has type `int [6]` (row `2`). Because `sizeof` does not decay its operand (except VLAs), it measures the full row: `6 * 4 = 24` bytes.



#### 5. `sizeof` After Adding an Offset

* **Output:** `8 4`
* **Explanation:**
* `sizeof(*(arr + 1) + 2)`: `*(arr + 1)` has type `int [5]`, which decays to `int *` when `+ 2` is applied. The result of `*(arr + 1) + 2` is an `int *` pointer (`8` bytes).
* `sizeof(*(*(arr + 1) + 2))`: Dereferencing that `int *` yields an `int` (`4` bytes).



#### 6. Pointer to Entire 2D Array (`&arr`)

* **Output:** `32 8`
* **Explanation:**
* `sizeof(*p)`: `p` points to the entire `int [2][4]` array (`*p` has type `int [2][4]`), whose size is `2 * 4 * 4 = 32` bytes.
* `(*p)[1][3]`: Dereferencing `p` recovers the 2D array `arr`, and `[1][3]` indexes row `1`, column `3`, which is `8`.



---

### Part 3: Pointer Subtraction & Casting

#### 7. Subtracting Two Row Pointers

* **Output:** `3`
* **Explanation:**
* `(arr + 4)` and `(arr + 1)` both have type `int (*)[6]`.
* Pointer subtraction yields the number of **elements of the pointed-to type** (`int [6]`, i.e., rows) between them: `4 - 1 = 3` rows (not bytes).



#### 8. Subtracting Two `int *` Pointers Across Rows

* **Output:** `9`
* **Explanation:**
* Both `p1` and `p2` have type `int *` pointing into the same contiguous `int [3][4]` array.
* `p1` is at flat index `0 * 4 + 0 = 0`, and `p2` is at flat index `2 * 4 + 1 = 9`.
* `p2 - p1` gives the number of `int` elements between them: `9 - 0 = 9`.



#### 9. Casting Row Pointer to `char *`

* **Output:** `400`
* **Explanation:**
* `arr + 1` points to row `1` (`{400, 500, 600}`), which starts at byte offset `1 * 3 * 4 = 12` from `arr`.
* Casting `(arr + 1)` to `char *` preserves that exact byte address (`&arr[1][0]`).
* Casting `cp` back to `int *` and dereferencing reads the first `int` at that address, which is `arr[1][0]` = `400`.



---

### Part 4: Tricky Interview Synthesis

#### 10. Mixed Dereference & Subscript

* **Output:** `12 14 10`
* **Explanation:**
* `rowPtr` is `int (*)[3]` initialized to `arr + 1`, so `rowPtr[0]` is row `1` (`{8, 10, 12}`) and `rowPtr[1]` is row `2` (`{14, 16, 18}`).
* `rowPtr[0][2]`: Row `0` relative to `rowPtr` is `arr[1]`; index `[2]` gives `12`.
* `rowPtr[1][0]`: Row `1` relative to `rowPtr` is `arr[2]`; index `[0]` gives `14`.
* `*(*rowPtr + 1)`: `*rowPtr` is `arr[1]` (decays to `&arr[1][0]`), `+ 1` points to `&arr[1][1]`, and dereferencing gives `10`. 


</details>