""" Keep the baseline unchanged, then parallelize the top of its tree."""
import multiprocessing as mp


def alg2(data):
    """Serial baseline Merge Sort from previous studio."""
    if len(data) <= 1:
        return data
    else:
        split = len(data) // 2
        left = iter(alg2(data[:split]))
        right = iter(alg2(data[split:]))
        result = []
        left_top = next(left)
        right_top = next(right)
        while True:
            if left_top < right_top:
                result.append(left_top)
                try:
                    left_top = next(left)
                except StopIteration:
                    return result + [right_top] + list(right)
            else:
                result.append(right_top)
                try:
                    right_top = next(right)
                except StopIteration:
                    return result + [left_top] + list(left)


def merge_pair(left_run, right_run):
    """Merge two nonempty sorted runs using the baseline's comparison and tie rule."""
    left = iter(left_run)
    right = iter(right_run)
    result = []
    left_top = next(left)
    right_top = next(right)
    while True:
        if left_top < right_top:
            result.append(left_top)
            try:
                left_top = next(left)
            except StopIteration:
                return result + [right_top] + list(right)
        else:
            result.append(right_top)
            try:
                right_top = next(right)
            except StopIteration:
                return result + [left_top] + list(left)


def parallel_alg2(data, num_workers=4):
    """Sort at most one contiguous chunk per worker, then merge in the parent."""
    if num_workers < 1:
        raise ValueError("num_workers must be at least 1")
    n = len(data)
    p = min(n, num_workers)
    if p <= 1:
        return alg2(data)

    chunks = [data[i * n // p:(i + 1) * n // p] for i in range(p)]
    with mp.Pool(processes=p) as pool:
        runs = pool.map(alg2, chunks, chunksize=1)

    while len(runs) > 1:
        next_runs = []
        for i in range(0, len(runs) - 1, 2):
            next_runs.append(merge_pair(runs[i], runs[i + 1]))
        if len(runs) % 2:
            next_runs.append(runs[-1])
        runs = next_runs
    return runs[0]
