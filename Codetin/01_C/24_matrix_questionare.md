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



---