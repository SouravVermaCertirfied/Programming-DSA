/*

Based on the candidate's starter code and comments, the problem statement asks you to implement a **bounded, 
thread-safe producer-consumer task queue / thread pool in C using POSIX threads (`pthreads`)**.

### Core Requirements

* **Bounded task buffer:** Store tasks in a fixed-size queue (capacity `PQ = 10` in the starter code) shared between producer(s) and a pool of `W = 5` worker threads.
* **Task types & shared state:** Encode tasks as `0` (add `1`) and `1` (subtract `1`) applied to a shared counter `allsum`, 
protected from data races by its own mutex (`sumlock`).
* **Synchronization & backpressure:**
* Block producers when the queue is full (`readytowrite` condition variable) until space is available.
* Block workers when the queue is empty (`readytoread` condition variable) until a task arrives or shutdown occurs.


* **Thread pool lifecycle API:** Implement initialization (`init`), task submission (`submit`), 
task retrieval/delegation (`delegate`), graceful `shutdown` (draining remaining queued tasks before workers exit), and resource cleanup (`destroy` / `free`).

+----------------------------------------------------------------------+
|                BOUNDED PTHREAD POOL PROBLEM SUMMARY                  |
+----------------------------------------------------------------------+
|                                                                      |
|  PRODUCER (main)                BOUNDED RING BUFFER (cap = PQ)       |
|  +-----------------------+      +---------------------------------+  |
|  | submit_task(type,end) | ---> | [ slot 0 | slot 1 | ... | N-1 ] |  |
|  | - task: 0 (+1), 1 (-1)|      |  front, rear, count, shutdown   |  |
|  | - waits if full       |      |  lock + readytoread + readytowr |  |
|  +-----------------------+      +---------------------------------+  |
|                                                |                     |
|                                                v                     |
|                                 WORKER POOL (W = 5 threads)          |
|                                 +---------------------------------+  |
|                                 | delegate_task() -> pop task     |  |
|                                 | - waits if empty & !shutdown    |  |
|                                 | - drains queue on shutdown      |  |
|                                 +---------------------------------+  |
|                                                |                     |
|                                                v                     |
|                                 SHARED RESULT STATE                  |
|                                 +---------------------------------+  |
|                                 | sumlock -> allsum += 1 / -= 1   |  |
|                                 +---------------------------------+  |
|                                                                      |
|  LIFECYCLE: init -> submit -> delegate -> shutdown (drain) -> destroy|
+----------------------------------------------------------------------+

*/

#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

#define QUEUE_CAPACITY 10
#define WORKER_COUNT 5
#define TOTAL_TASKS 50

enum {
    TASK_ADD = 0,
    TASK_SUB = 1
};

typedef struct {
    int *buff;
    int capacity;
    int front;
    int rear;
    int count;
    bool shutdown;

    pthread_mutex_t lock;
    pthread_cond_t readytoread;
    pthread_cond_t readytowrite;
} pool_t;

static int allsum = 0;
static pthread_mutex_t sumlock = PTHREAD_MUTEX_INITIALIZER;

static bool is_full(const pool_t *pp) {
    return pp->count == pp->capacity;
}

static bool is_empty(const pool_t *pp) {
    return pp->count == 0;
}

static void push_task(pool_t *pp, int task_type) {
    pp->buff[pp->rear] = task_type;
    pp->rear = (pp->rear + 1) % pp->capacity;
    pp->count++;
}

static int pop_task(pool_t *pp) {
    int task_type = pp->buff[pp->front];
    pp->front = (pp->front + 1) % pp->capacity;
    pp->count--;
    return task_type;
}

bool init_pool(pool_t *pp, int pool_size) {
    if (pp == NULL || pool_size <= 0) {
        return false;
    }

    pp->buff = calloc((size_t)pool_size, sizeof(int));
    if (pp->buff == NULL) {
        return false;
    }

    pp->capacity = pool_size;
    pp->front = 0;
    pp->rear = 0;
    pp->count = 0;
    pp->shutdown = false;

    if (pthread_mutex_init(&pp->lock, NULL) != 0) {
        free(pp->buff);
        pp->buff = NULL;
        return false;
    }
    if (pthread_cond_init(&pp->readytoread, NULL) != 0) {
        pthread_mutex_destroy(&pp->lock);
        free(pp->buff);
        pp->buff = NULL;
        return false;
    }
    if (pthread_cond_init(&pp->readytowrite, NULL) != 0) {
        pthread_cond_destroy(&pp->readytoread);
        pthread_mutex_destroy(&pp->lock);
        free(pp->buff);
        pp->buff = NULL;
        return false;
    }

    return true;
}

bool submit_task(pool_t *pp, int task_type, bool last_task) {
    pthread_mutex_lock(&pp->lock);

    while (!pp->shutdown && is_full(pp)) {
        pthread_cond_wait(&pp->readytowrite, &pp->lock);
    }

    if (pp->shutdown) {
        pthread_mutex_unlock(&pp->lock);
        return false;
    }

    push_task(pp, task_type);
    if (last_task) {
        pp->shutdown = true;
    }

    pthread_cond_broadcast(&pp->readytoread);
    pthread_mutex_unlock(&pp->lock);
    return true;
}

bool delegate_task(pool_t *pp, int *out_task_type) {
    pthread_mutex_lock(&pp->lock);

    while (!pp->shutdown && is_empty(pp)) {
        pthread_cond_wait(&pp->readytoread, &pp->lock);
    }

    if (is_empty(pp)) {
        /* Shutdown requested and no tasks remain */
        pthread_mutex_unlock(&pp->lock);
        return false;
    }

    *out_task_type = pop_task(pp);
    pthread_cond_broadcast(&pp->readytowrite);
    pthread_mutex_unlock(&pp->lock);
    return true;
}

void pool_shutdown(pool_t *pp) {
    pthread_mutex_lock(&pp->lock);
    pp->shutdown = true;
    pthread_cond_broadcast(&pp->readytoread);
    pthread_cond_broadcast(&pp->readytowrite);
    pthread_mutex_unlock(&pp->lock);
}

void pool_destroy(pool_t *pp) {
    if (pp == NULL || pp->buff == NULL) {
        return;
    }

    pthread_cond_destroy(&pp->readytowrite);
    pthread_cond_destroy(&pp->readytoread);
    pthread_mutex_destroy(&pp->lock);

    free(pp->buff);
    pp->buff = NULL;
}

static void apply_task(int task_type) {
    pthread_mutex_lock(&sumlock);
    if (task_type == TASK_SUB) {
        allsum -= 1;
    } else {
        allsum += 1;
    }
    pthread_mutex_unlock(&sumlock);
}

static void *worker_thread(void *args) {
    pool_t *pp = (pool_t *)args;
    int task_type = 0;

    while (delegate_task(pp, &task_type)) {
        apply_task(task_type);
    }

    return NULL;
}

int main(void) {
    pthread_t workers[WORKER_COUNT];
    pool_t pool;

    if (!init_pool(&pool, QUEUE_CAPACITY)) {
        fprintf(stderr, "Failed to initialize thread pool\n");
        return 1;
    }

    for (int i = 0; i < WORKER_COUNT; i++) {
        if (pthread_create(&workers[i], NULL, worker_thread, &pool) != 0) {
            pool_shutdown(&pool);
            for (int j = 0; j < i; j++) {
                pthread_join(workers[j], NULL);
            }
            pool_destroy(&pool);
            fprintf(stderr, "Failed to create worker thread %d\n", i);
            return 1;
        }
    }

    for (int i = 0; i < TOTAL_TASKS; i++) {
        bool is_last = (i == TOTAL_TASKS - 1);
        int task_type = (i % 2 == 0) ? TASK_ADD : TASK_SUB;
        if (!submit_task(&pool, task_type, is_last)) {
            break;
        }
    }

    /* Ensure all workers wake even if no tasks were submitted */
    pool_shutdown(&pool);

    for (int i = 0; i < WORKER_COUNT; i++) {
        pthread_join(workers[i], NULL);
    }

    pool_destroy(&pool);
    pthread_mutex_destroy(&sumlock);

    /* 25 adds (+25) and 25 subs (-25) -> 0 */
    printf("Final allsum: %d\n", allsum);
    return 0;
}