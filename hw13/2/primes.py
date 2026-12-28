import os
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from math import isqrt


def count_primes(start, end):
    """Количество простых чисел в полуинтервале [start, end)."""
    start = max(start, 2)
    if start >= end:
        return 0

    # Решето Эратосфена для делителей до корня из последнего числа.
    limit = isqrt(end - 1)
    base = bytearray([1]) * (limit + 1)
    segment = bytearray([1]) * (end - start)

    for p in range(2, limit + 1):
        if not base[p]:
            continue

        for multiple in range(p * p, limit + 1, p):
            base[multiple] = 0

        # Первое кратное p в отрезке, начиная с p².
        first = max(p * p, (start + p - 1) // p * p)
        for multiple in range(first, end, p):
            segment[multiple - start] = 0

    return segment.count(1)


def count_parallel(n, workers, chunks, executor):
    bounds = [i * n // chunks for i in range(chunks + 1)]
    with executor(max_workers=workers) as pool:
        counts = pool.map(count_primes, bounds[:-1], bounds[1:])
        return sum(counts)


def count_threads(n, workers, chunks):
    return count_parallel(n, workers, chunks, ThreadPoolExecutor)


def count_processes(n, workers, chunks):
    return count_parallel(n, workers, chunks, ProcessPoolExecutor)


def measure(method, *args):
    start = time.perf_counter()
    result = method(*args)
    elapsed = time.perf_counter() - start
    if result != 348_513:
        raise ValueError(f"Неверный результат: {result}")
    print(method.__name__, *args, result, f"{elapsed:.4f}", flush=True)


if __name__ == "__main__":
    n = 5_000_000
    cpu_count = os.cpu_count() or 1
    print(f"os.cpu_count() = {cpu_count}")
    measure(count_primes, 0, n)

    for chunks in (4, 100, 10_000):
        for workers in (2, 4, cpu_count):
            measure(count_threads, n, workers, chunks)
            measure(count_processes, n, workers, chunks)
