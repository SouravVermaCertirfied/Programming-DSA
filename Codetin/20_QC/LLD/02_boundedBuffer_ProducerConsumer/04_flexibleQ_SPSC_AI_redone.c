#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

#define MIN_CAP 2
#define PRODUCE_COUNT 100

typedef struct {
    int *buff;
    int front;
    int rear;
    int size;
    int cap;
    bool shutdown;

    pthread_mutex_t lock;
    pthread_cond_t not_empty;
} ring_q_t;

bool q_init(ring_q_t *q, int initial_cap) {
    if (!q || initial_cap < MIN_CAP) {
        return false;
    }

    q->buff = malloc((size_t)initial_cap * sizeof(int));
    if (!q->buff) {
        return false;
    }

    q->front = 0;
    q->rear = 0;
    q->size = 0;
    q->cap = initial_cap;
    q->shutdown = false;

    if (pthread_mutex_init(&q->lock, NULL) != 0) {
        free(q->buff);
        q->buff = NULL;
        return false;
    }

    if (pthread_cond_init(&q->not_empty, NULL) != 0) {
        pthread_mutex_destroy(&q->lock);
        free(q->buff);
        q->buff = NULL;
        return false;
    }

    return true;
}

void q_destroy(ring_q_t *q) {
    if (!q) {
        return;
    }
    pthread_cond_destroy(&q->not_empty);
    pthread_mutex_destroy(&q->lock);
    free(q->buff);
    q->buff = NULL;
}

/* Caller must hold q->lock. */
static bool q_resize_locked(ring_q_t *q, int new_cap) {
    if (new_cap < MIN_CAP || new_cap < q->size) {
        return false;
    }

    int *next_buff = malloc((size_t)new_cap * sizeof(int));
    if (!next_buff) {
        return false;
    }

    for (int i = 0; i < q->size; i++) {
        next_buff[i] = q->buff[(q->front + i) % q->cap];
    }

    free(q->buff);
    q->buff = next_buff;
    q->front = 0;
    q->rear = (q->size == new_cap) ? 0 : q->size;
    q->cap = new_cap;
    return true;
}

/* Caller must hold q->lock. */
static bool q_push_locked(ring_q_t *q, int val) {
    if (q->size == q->cap) {
        if (!q_resize_locked(q, q->cap * 2)) {
            return false;
        }
    }

    q->buff[q->rear] = val;
    q->rear = (q->rear + 1) % q->cap;
    q->size += 1;
    pthread_cond_signal(&q->not_empty);
    return true;
}

/* Caller must hold q->lock. Returns false only if empty and shut down. */
static bool q_pop_locked(ring_q_t *q, int *out_val) {
    while (q->size == 0 && !q->shutdown) {
        pthread_cond_wait(&q->not_empty, &q->lock);
    }

    if (q->size == 0 && q->shutdown) {
        return false;
    }

    *out_val = q->buff[q->front];
    q->front = (q->front + 1) % q->cap;
    q->size -= 1;

    if (q->cap > MIN_CAP && q->size <= q->cap / 4) {
        int target_cap = q->cap / 2;
        if (target_cap < MIN_CAP) {
            target_cap = MIN_CAP;
        }
        if (target_cap != q->cap) {
            q_resize_locked(q, target_cap);
        }
    }

    return true;
}

void q_shutdown(ring_q_t *q) {
    pthread_mutex_lock(&q->lock);
    q->shutdown = true;
    pthread_cond_broadcast(&q->not_empty);
    pthread_mutex_unlock(&q->lock);
}

static void *producer_fn(void *arg) {
    ring_q_t *q = (ring_q_t *)arg;

    for (int i = 0; i < PRODUCE_COUNT; i++) {
        pthread_mutex_lock(&q->lock);
        if (!q_push_locked(q, i)) {
            pthread_mutex_unlock(&q->lock);
            break;
        }
        pthread_mutex_unlock(&q->lock);
    }

    q_shutdown(q);
    return NULL;
}

static void *consumer_fn(void *arg) {
    ring_q_t *q = (ring_q_t *)arg;
    int val = 0;

    for (;;) {
        pthread_mutex_lock(&q->lock);
        bool ok = q_pop_locked(q, &val);
        pthread_mutex_unlock(&q->lock);

        if (!ok) {
            break;
        }
        /* Process consumed item without holding the queue lock. */
        (void)val;
    }

    return NULL;
}

int main(void) {
    ring_q_t q;
    if (!q_init(&q, MIN_CAP)) {
        fprintf(stderr, "Failed to initialize queue\n");
        return 1;
    }

    pthread_t prod, cons;
    if (pthread_create(&prod, NULL, producer_fn, &q) != 0) {
        fprintf(stderr, "Failed to create producer thread\n");
        q_destroy(&q);
        return 1;
    }

    if (pthread_create(&cons, NULL, consumer_fn, &q) != 0) {
        fprintf(stderr, "Failed to create consumer thread\n");
        q_shutdown(&q);
        pthread_join(prod, NULL);
        q_destroy(&q);
        return 1;
    }

    pthread_join(prod, NULL);
    pthread_join(cons, NULL);
    q_destroy(&q);
    return 0;
}