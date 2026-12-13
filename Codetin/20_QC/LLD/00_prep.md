## 1. [Queue](https://leetcode.com/problems/design-circular-queue/) 

1. Without size
2. with size variable

## 2. Producer - Consumer
1. SPSC - SPMC - MPSC - MPMC
2. Bust increase size of SPSC

### Common Variants AMD Interviewers Ask

* **SPSC Ring Buffer (Lock-Free / Atomic):** A single host thread pushing work items and a single consumer or worker draining them via `head`/`tail` atomics or MMIO/doorbell pointers. Often paired with questions on `acquire`/`release` ordering, false sharing (`alignas(64)`), and power-of-two index wrapping.
* **MPSC (Multiple Producers, Single Consumer):** Many CPU threads submitting tasks or log/telemetry records into one queue drained by a single dispatcher or I/O thread. Tests atomic reservation (such as `fetch_add` on a producer cursor) and handling slots that are reserved before payload writes complete.
* **MPMC (Multiple Producers, Multiple Consumers):** A shared work pool across multiple worker threads. Usually tests whether the candidate uses a mutex + condition variable or a bounded atomic ring/array design, plus avoiding starvation or ABA-style pitfalls.
* **Backpressure / Drop-on-Full vs. Block:** Adapting the bounded queue when the consumer (or GPU/device ring) falls behind—blocking the producer, returning `false` (`try_push`), dropping/overwriting oldest samples (common in telemetry/profiling), or coalescing work.
* **Batching / Ring-Doorbell Handoff:** Submitting multiple descriptors at once and ringing a doorbell or updating a write pointer once per batch rather than per item, reducing atomic/MMIO overhead in high-throughput pipelines.
* **Priority or Multi-Queue Dispatch:** Separate high-priority and normal queues (or weighted polling across queues) so urgent control/compute commands are not stuck behind bulk traffic.

## Design a firmware header parser
