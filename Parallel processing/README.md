# Parallel Merge Sort

This project implements and benchmarks a parallel version of the provided `alg2` merge sort using Python's `multiprocessing` module. On 1,048,576 integers, four workers reduced median runtime from **1.8567 seconds to 0.8465 seconds**, achieving a **2.19× speedup** and a **54.4% reduction in execution time**. This configuration met both assignment timing targets.

## 1a. Parallel Architecture and Task Granularity

The implementation partitions the input into approximately equal contiguous chunks and assigns one chunk to each worker in a single process pool. Each worker sorts its chunk by calling the original serial `alg2`. The coordinator receives the sorted chunks and merges adjacent pairs until one sorted list remains.

For an input of length `n`, the pool size is `min(n, num_workers)`. Empty lists, singleton lists and requests for one worker use the serial baseline directly. At the largest tested input size, four workers each sort 262,144 integers.

Naively creating two child processes at every recursive split down to individual elements would create a binary process tree with `n` leaves and `n − 1` internal nodes. Excluding the original process, this would require `2n − 2` child processes over the computation. For 1,048,576 elements, that is 2,097,150 child processes. Process creation, scheduling and communication would overwhelm the small tasks near the leaves and could exhaust system resources.

The implementation controls granularity by creating a bounded pool and submitting one large sorting task per worker. Workers perform the remaining recursion locally. In `pool.map(alg2, chunks, chunksize=1)`, each task contains one complete sublist. Fewer, larger messages reduce scheduling and IPC overhead per element. Each parallel sort call creates a fresh pool, so startup costs remain visible in the benchmark.

## 1b. Implementation and Correctness Verification

### Baseline and Merge Behavior

The serial `alg2` function is preserved exactly as supplied. The parallel implementation uses this same function for every local sort. The coordinator uses `merge_pair`, which follows the baseline's iterator-based merge, strict less-than comparison and treatment of equal values. Adjacent sorted runs are merged in pairs, with any unpaired run carried into the next round.

For the power-of-two input sizes and worker counts in this experiment, the partitions correspond to subtrees of the original recursive algorithm. The comparison therefore measures the effect of distributing the sorting work while retaining the baseline's local sorting and merge logic.

The benchmark and test entry points are guarded by `if __name__ == "__main__":`. This is necessary for the macOS `spawn` start method because child processes import the program's modules.

### Automated Checks

The test suite compares parallel output with both `alg2(data)` and Python's `sorted(data)`.

| Test input | Behavior checked |
|---|---|
| Empty list | Returns an empty result |
| Single-element list | Preserves the element |
| Duplicate values | Preserves repeated values and their counts |
| Odd-length list with negative values | Handles uneven partitions |
| Already sorted list | Preserves correct ordering |
| Reverse-sorted list | Produces ascending order |
| Seeded random list of 100,003 integers | Checks correctness on a large, uneven input |

Each of these cases is tested with 1, 2, 3 and 4 workers. The three-worker case exercises the unpaired-run merge path. Additional tests check a worker request larger than the input length and rejection of zero workers.

During benchmarking, every timed output is also checked against `sorted(data)` after the timer stops. Completion of all benchmark sizes indicates that these benchmark assertions passed.

Run the dedicated tests with the following command.

## 1c. Benchmarking and Log-Log Scaling

### Experimental Setup

| Setting | Value |
|---|---|
| Operating system | macOS, reported as Darwin |
| Python | 3.12.6 |
| Reported logical CPUs | 8 |
| Multiprocessing start method | spawn |
| Worker counts | 2, 4 and 8 |
| Input sizes | 4,096, 16,384, 65,536, 262,144 and 1,048,576 |
| Repetitions | 3 per configuration and input size |
| Timing statistic | Median wall-clock time |
| Timer | `time.perf_counter()` |

The benchmark generates seeded random integers and converts them to Python lists before timing. Each trial supplies the same input to all configurations and shuffles their execution order. Generating the data and constructing the reference answer are outside the timed interval.

The parallel timer includes splitting the list, starting the worker pool, serializing and transferring data, sorting chunks, receiving results, shutting down the pool and merging. Output validation, CSV writing and plotting occur after timing.

The experiment reports worker process counts. Physical core counts and CPU placement were not measured.

### Log-Log Plot

![Median merge sort runtime versus input size for serial, two-worker, four-worker and eight-worker configurations](results/scaling.png)

Both axes use logarithmic scales. The legend identifies each process configuration. Serial runtime rises steadily with input size. Parallel runtimes change relatively little across the smallest sizes, consistent with a substantial startup cost. At larger sizes, the parallel curves fall below the serial curve.

### Results at 1,048,576 Integers

Let `T1` be the serial median and `Tp` the parallel median. The performance metrics are calculated as follows.

- Speedup = `T1 / Tp`
- Time ratio = `Tp / T1`
- Time saved (%) = `100 × (1 − Tp / T1)`

| Configuration | Median time (s) | Time / serial | Time saved | Speedup | Full-credit target | Extra-credit target |
|---|---:|---:|---:|---:|---|---|
| Serial | 1.8567 | 100.0% | 0.0% | 1.00× | — | — |
| 2 workers | 1.2135 | 65.4% | 34.6% | 1.53× | Met | Not met |
| 4 workers | 0.8465 | 45.6% | 54.4% | 2.19× | Met | Met |
| 8 workers | 0.9887 | 53.3% | 46.7% | 1.88× | Met | Not met |

Full credit requires `Tp / T1 ≤ 0.70`, equivalent to a speedup of at least approximately 1.43×. Extra credit requires `Tp / T1 < 0.50`, equivalent to a speedup greater than 2×.

All three parallel configurations met the full-credit timing target at the largest size. Four workers also met the extra-credit target. Eight workers took approximately 16.8% longer than four workers, showing that increasing the pool size from four to eight reduced performance on this workload.

## 1d. Critical Thinking and Systems Analysis

### Crossover Point

The four-worker curve is above the serial curve at 65,536 integers and below it at 262,144 integers. Its observed crossover is therefore between **65,536 and 262,144 integers**. The eight-worker curve crosses within the same sampled interval, highlighted by the shaded region. These measurements bracket the crossover, while the spacing between tested sizes limits its precision.

For small inputs, local sorting completes quickly. Starting fresh Python interpreters with `spawn`, dispatching chunks and collecting results still costs time. At 4,096 elements, eight workers sort only 512 elements each, leaving little computation available to offset startup and IPC.

Larger chunks provide enough independent sorting work to recover these costs. At the largest input size, four workers achieved the lowest measured runtime. The eight-worker slowdown is consistent with additional startup, IPC and resource contention, although the experiment does not measure these components separately.

### Amdahl's Law and the Serial Merge Bottleneck

Amdahl's law models speedup for a fixed workload as

$$
S_p = \frac{1}{(1-f)+f/p},
$$

where `p` is the worker count and `f` is the effective parallelizable fraction. Using the best observed configuration gives

$$
p=4,\qquad S_4=\frac{1.8567}{0.8465}\approx2.193.
$$

Solving for `f` gives

$$
f=\frac{1-1/S_4}{1-1/4}
  =\frac{1-0.8465/1.8567}{0.75}
  \approx0.725.
$$

The effective parallelizable fraction is approximately **72.5%**, with an effective serial fraction of **27.5%**. This fitted fraction includes the effect of parallel overhead and applies to this input size and configuration.

The coordinator performs all merge rounds after the workers return their sorted chunks. With four chunks, it performs two pairwise merges followed by one final merge. These operations are sequential, and the final merge processes the entire input.

For balanced partitions, each worker performs approximately `O((n/p) log(n/p))` sorting work. The coordinator's merge rounds require `O(n log p)` work, including an `O(n)` final merge. List slicing, object serialization, IPC and process startup add further costs. These operations limit the benefit of increasing the pool size.

### Scaling to a 100-Node Hospital Cluster

For terabytes of records spread across 100 nodes, I would use MPI through `mpi4py`. The current implementation relies on one machine holding the original input, returned chunks and final merged list. A distributed implementation would keep data partitioned across nodes and use explicit communication between ranks.

Each rank could read an input shard, sample sorting keys and participate in selecting global range boundaries. Records would then be exchanged according to their destination key ranges. Each rank would sort or merge its assigned range and write a separate output partition. Ordering the partitions by their key ranges would provide a globally ordered dataset.

Typed buffers and batched exchanges, such as `Alltoallv`, would help control communication costs. Partitions exceeding local RAM would require external sorting, with sorted runs written to disk and merged in bounded memory. Sampling and partition balance would need attention because skewed keys could overload individual ranks.

At this scale, performance would depend on network traffic, disk throughput, available memory and load balance as well as CPU time. MPI would provide cross-node coordination, while an external-memory design would handle partitions larger than RAM.

## Reproducing the Experiment

Keep `merge_sort.py`, `test_merge_sort.py` and `benchmark.py` in the same directory, then run the following commands.

```bash
python -m pip install numpy matplotlib
python -m unittest -v test_merge_sort
python benchmark.py --workers 2 4 8 --powers 12 14 16 18 20 --repeats 3 --out results
```

The benchmark saves the following outputs.

| File | Contents |
|---|---|
| `results/trials.csv` | Raw timings for individual trials |
| `results/summary.csv` | Median runtimes, time ratios and speedups |
| `results/scaling.png` | Log-log scaling figure |

Place this README in the project root so that its relative image link resolves on GitHub.