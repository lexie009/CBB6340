"""Step 3. Measure full sort calls, save raw trials, summarize and plot."""
import argparse
import csv
from itertools import cycle
import multiprocessing as mp
import os
from pathlib import Path
import platform
import random
from statistics import median
from time import perf_counter
import numpy as np

from merge_sort import alg2, parallel_alg2


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def benchmark(sizes, workers, repeats, out):
    import numpy as np

    trials = []
    for n in sizes:
        for trial in range(1, repeats + 1):
            # Independent reproducible lists across trials, identical across methods.
            seed = np.random.SeedSequence([638, n, trial])
            data = np.random.default_rng(seed).integers(-10**7, 10**7, size=n).tolist()
            expected = sorted(data)
            order = [1, *workers]
            random.Random(n + trial).shuffle(order)
            for p in order:
                start = perf_counter()
                if p == 1:
                    result = alg2(data)
                else:
                    result = parallel_alg2(data, p)
                seconds = perf_counter() - start
                assert result == expected, (n, trial, p)
                del result
                trials.append(dict(n=n, trial=trial, workers=p, seconds=seconds))
        write_csv(out / "trials.csv", trials)
        print(f"Completed n={n:,}", flush=True)

    summary = []
    for n in sizes:
        for p in [1, *workers]:
            times = [r["seconds"] for r in trials if r["n"] == n and r["workers"] == p]
            t = median(times)
            if p == 1:
                serial = t
            summary.append(dict(n=n, workers=p, median_s=t, time_ratio=t / serial,
                                speedup=serial / t))
    write_csv(out / "summary.csv", summary)
    return summary


def plot(summary, workers, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8.4, 5.4), layout="constrained")
    for p, marker in zip([1, *workers], cycle(["o", "s", "^", "D", "v", "X"])):
        rows = [r for r in summary if r["workers"] == p]
        label = "Serial alg2 (1 process)" if p == 1 else f"Parallel ({p} workers)"
        ax.loglog([r["n"] for r in rows], [r["median_s"] for r in rows],
                  marker=marker, label=label, linewidth=2)
    # Highlight the measured crossover interval for the largest worker pool.
    p = max(workers)
    curve = [r for r in summary if r["workers"] == p]
    for before, after in zip(curve, curve[1:]):
        if before["speedup"] <= 1 < after["speedup"]:
            ax.axvspan(before["n"], after["n"], alpha=0.09, color="slateblue",
                       label=f"{p}-worker crossover interval")
            break
    ax.set(title="Merge sort scaling", xlabel="Input size (integers, log scale)",
           ylabel="Median wall-clock time (seconds, log scale)")
    ax.legend()
    ax.grid(True, which="major", alpha=0.28)
    fig.savefig(out / "scaling.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", nargs="+", type=int, default=[2, 4, 8])
    parser.add_argument("--powers", nargs="+", type=int, default=[12, 14, 16, 18, 20])
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    if min(args.workers) < 2 or min(args.powers) < 1 or args.repeats < 1:
        parser.error("Use workers >= 2, powers >= 1, and repeats >= 1.")
    workers = sorted(set(args.workers))
    sizes = [2**power for power in sorted(set(args.powers))]
    if max(workers) > min(sizes):
        parser.error("Choose sizes at least as large as all requested worker counts.")
    args.out.mkdir(parents=True, exist_ok=True)
    print(f"{platform.system()}, Python {platform.python_version()}, "
          f"{os.cpu_count()} logical CPUs, start method = {mp.get_start_method()}", flush=True)
    summary = benchmark(sizes, workers, args.repeats, args.out)
    plot(summary, workers, args.out)

    # Display performance improvements at the largest input size.
    largest_n = max(row["n"] for row in summary)
    largest_results = [
        row for row in summary if row["n"] == largest_n
    ]
    serial_time = next(
        row["median_s"] for row in largest_results
        if row["workers"] == 1
    )

    print(f"\nPerformance comparison for {largest_n:,} integers")
    print(f"Serial median time: {serial_time:.4f} seconds")

    for row in largest_results:
        if row["workers"] == 1:
            continue

        parallel_time = row["median_s"]
        time_ratio = parallel_time / serial_time
        speedup = serial_time / parallel_time
        time_saved_pct = (1 - time_ratio) * 100

        print(f"\nWorkers: {row['workers']}")
        print(f"Parallel median time: {parallel_time:.4f} seconds")
        print(f"Speedup: {speedup:.2f}x")

        if time_saved_pct >= 0:
            print(f"Execution time reduced by: {time_saved_pct:.1f}%")
        else:
            print(f"Execution time increased by: {-time_saved_pct:.1f}%")

        print(f"Parallel time / serial time: {time_ratio:.1%}")
        print(
            "Full-credit timing target: "
            + ("MET" if time_ratio <= 0.70 else "NOT MET")
        )
        print(
            "Extra-credit timing target: "
            + ("MET" if time_ratio < 0.50 else "NOT MET")
        )
