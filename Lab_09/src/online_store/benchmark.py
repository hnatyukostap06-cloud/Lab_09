"""Відтворюваний порівняльний benchmark інвентаризації."""

from __future__ import annotations

import argparse
import csv
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np

from .analytics import inventory_value_numpy, inventory_value_python, numeric_columns
from .parallel import _sum_chunk


def _measure(function: Callable[[], float], repeats: int) -> list[float]:
    results: list[float] = []
    expected: float | None = None
    for _ in range(repeats):
        started = perf_counter()
        result = function()
        results.append(perf_counter() - started)
        if expected is None:
            expected = result
        elif not np.isclose(result, expected, rtol=1e-12):
            raise AssertionError("Реалізації повернули різні результати")
    return results


def _chunks(
    prices: Sequence[float], quantities: Sequence[int], workers: int
) -> list[tuple[Sequence[float], Sequence[int]]]:
    chunk_size = max(1, (len(prices) + workers - 1) // workers)
    return [
        (prices[start:start + chunk_size], quantities[start:start + chunk_size])
        for start in range(0, len(prices), chunk_size)
    ]


def run_benchmarks(
    sizes: Sequence[int] = (10_000, 100_000, 1_000_000),
    workers_list: Sequence[int] = (1, 2, 4),
    repeats: int = 5,
) -> list[dict[str, str | int | float]]:
    if repeats < 2:
        raise ValueError("Для benchmark потрібно щонайменше два повтори")
    if any(size < 1 for size in sizes) or any(workers < 1 for workers in workers_list):
        raise ValueError("Розмір набору та workers мають бути додатними")

    rows: list[dict[str, str | int | float]] = []
    for size in sizes:
        prices, quantities = numeric_columns(size)
        expected = inventory_value_python(prices, quantities)
        python_times = _measure(
            lambda: inventory_value_python(prices, quantities), repeats
        )
        baseline_mean = mean(python_times)
        rows.append(_row(size, "Python loops", 1, python_times, baseline_mean))

        started = perf_counter()
        numpy_prices = np.asarray(prices, dtype=np.float64)
        numpy_quantities = np.asarray(quantities, dtype=np.int64)
        numpy_setup = perf_counter() - started
        if not np.isclose(
            inventory_value_numpy(numpy_prices, numpy_quantities),
            expected,
            rtol=1e-12,
        ):
            raise AssertionError("NumPy повернув іншу вартість залишків")
        numpy_times = _measure(
            lambda: inventory_value_numpy(numpy_prices, numpy_quantities), repeats
        )
        rows.append(
            _row(size, "NumPy", 0, numpy_times, baseline_mean, numpy_setup)
        )

        for workers in workers_list:
            chunks = _chunks(prices, quantities, workers)
            thread_setup_started = perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as executor:
                thread_result = sum(executor.map(_sum_chunk, chunks))
                thread_setup = perf_counter() - thread_setup_started
                if not np.isclose(thread_result, expected, rtol=1e-12):
                    raise AssertionError("ThreadPoolExecutor повернув інший результат")
                thread_times = _measure(
                    lambda: sum(executor.map(_sum_chunk, chunks)), repeats
                )
            rows.append(_row(
                size, "ThreadPoolExecutor", workers, thread_times, baseline_mean,
                thread_setup,
            ))

            process_setup_started = perf_counter()
            with ProcessPoolExecutor(max_workers=workers) as executor:
                process_result = sum(executor.map(_sum_chunk, chunks))
                process_setup = perf_counter() - process_setup_started
                if not np.isclose(process_result, expected, rtol=1e-12):
                    raise AssertionError("ProcessPoolExecutor повернув інший результат")
                process_times = _measure(
                    lambda: sum(executor.map(_sum_chunk, chunks)), repeats
                )
            rows.append(_row(
                size, "ProcessPoolExecutor", workers, process_times, baseline_mean,
                process_setup,
            ))
    return rows


def _row(
    size: int,
    method: str,
    workers: int,
    times: list[float],
    baseline_mean: float,
    setup_seconds: float = 0.0,
) -> dict[str, str | int | float]:
    average = mean(times)
    row: dict[str, str | int | float] = {
        "dataset_size": size,
        "method": method,
        "workers": workers,
    }
    row.update({f"run_{index}": value for index, value in enumerate(times, start=1)})
    row.update(
        {
            "mean_seconds": average,
            "speedup": baseline_mean / average,
            "speedup_single_call": baseline_mean / (average + setup_seconds),
            "speedup_repeated": (
                baseline_mean * len(times) / (average * len(times) + setup_seconds)
            ),
            "setup_seconds": setup_seconds,
        }
    )
    return row


def write_csv(rows: list[dict[str, str | int | float]], path: str | Path) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError("Немає результатів benchmark для запису")
    with destination.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark інтернет-магазину")
    parser.add_argument(
        "--sizes", nargs="+", type=int, default=[10_000, 100_000, 1_000_000]
    )
    parser.add_argument("--workers", nargs="+", type=int, default=[1, 2, 4])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", default="results/benchmark.csv")
    args = parser.parse_args()

    rows = run_benchmarks(args.sizes, args.workers, args.repeats)
    write_csv(rows, args.output)
    for row in rows:
        print(
            f"{row['dataset_size']:>9,} {row['method']:<20} "
            f"workers={row['workers']} mean={row['mean_seconds']:.6f}s "
            f"speedup={row['speedup']:.2f}x "
            f"single-call={row['speedup_single_call']:.2f}x "
            f"setup={row['setup_seconds']:.4f}s"
        )
    print(f"Результати записано: {args.output}")


if __name__ == "__main__":
    main()
