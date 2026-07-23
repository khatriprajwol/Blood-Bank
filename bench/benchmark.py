"""
Benchmarks comparing the Phase 2 baseline against the Phase 3
optimizations: hash table resizing, compatibility graph caching, and
heap-order-aware purge_expired. Produces the numbers and charts used
in the Deliverable 3 Performance Analysis section.
"""

import sys
import os
import time
import random
import statistics
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from min_heap import MinHeap
from compatibility_graph import CompatibilityGraph, DONATE_TO_EDGES
from blood_bank_inventory import BloodUnit


# ---- Baseline (Phase 2) classes, reconstructed here for a fair,
# ---- like-for-like comparison against the Phase 3 versions in src/ ----

class FixedHashTable:
    """The Phase 2 HashTable: fixed bucket count, no resizing."""

    def __init__(self, bucket_count=64):
        self._bucket_count = bucket_count
        self._buckets = [[] for _ in range(bucket_count)]
        self._size = 0

    def __len__(self):
        return self._size

    def _hash(self, key):
        return hash(key) % self._bucket_count

    def set(self, key, value):
        bucket = self._buckets[self._hash(key)]
        for i, (existing_key, _) in enumerate(bucket):
            if existing_key == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1

    def get(self, key, default=None):
        bucket = self._buckets[self._hash(key)]
        for existing_key, value in bucket:
            if existing_key == key:
                return value
        return default


def uncached_bfs_lookup(graph, recipient_type):
    """Reproduces Phase 2's behavior: a fresh BFS on every call."""
    return graph._bfs(recipient_type, graph._recipient_to_donors)


def naive_purge(heap, as_of_date):
    """What purge_expired would look like without leveraging heap
    order: scan every unit, rebuild the heap from the survivors."""
    surviving = [u for u in heap._data if u.expiration_date >= as_of_date]
    removed = len(heap._data) - len(surviving)
    new_heap = MinHeap()
    for u in surviving:
        new_heap.push(u)
    return new_heap, removed


# ---- Benchmark 1: hash table insert cost as inventory grows -----------

def bench_hash_table():
    sizes = [1_000, 5_000, 20_000, 50_000, 100_000, 200_000]
    fixed_times, resizing_times = [], []

    for n in sizes:
        rng = random.Random(1)
        keys = [(f"key{i}", rng.random()) for i in range(n)]

        table = FixedHashTable(bucket_count=64)
        start = time.perf_counter()
        for k, v in keys:
            table.set(k, v)
        fixed_times.append((time.perf_counter() - start) / n * 1e6)  # us/op

        from hash_table import HashTable  # Phase 3, resizing
        table2 = HashTable(bucket_count=64)
        start = time.perf_counter()
        for k, v in keys:
            table2.set(k, v)
        resizing_times.append((time.perf_counter() - start) / n * 1e6)

    return sizes, fixed_times, resizing_times


# ---- Benchmark 2: purge cost as total inventory grows, with the ------
# ---- number of expired units held constant ----------------------------

def bench_purge():
    sizes = [1_000, 5_000, 20_000, 100_000, 400_000]
    expired_count = 20
    naive_times, optimized_times = [], []

    for n in sizes:
        base_date = date(2027, 1, 1)
        heap_a = MinHeap()
        heap_b = MinHeap()
        for i in range(expired_count):
            u = BloodUnit(date(2020, 1, 1) + timedelta(days=i), f"E{i}", "O-", "OKC")
            heap_a.push(u)
            heap_b.push(u)
        for i in range(n - expired_count):
            u = BloodUnit(base_date + timedelta(days=i), f"F{i}", "O-", "OKC")
            heap_a.push(u)
            heap_b.push(u)

        start = time.perf_counter()
        naive_purge(heap_a, base_date)
        naive_times.append((time.perf_counter() - start) * 1000)  # ms

        start = time.perf_counter()
        removed = 0
        while not heap_b.is_empty() and heap_b.peek().expiration_date < base_date:
            heap_b.pop()
            removed += 1
        optimized_times.append((time.perf_counter() - start) * 1000)
        assert removed == expired_count

    return sizes, naive_times, optimized_times


# ---- Benchmark 3: compatibility lookup, cached vs fresh BFS -----------

def bench_compatibility():
    graph = CompatibilityGraph()
    rng = random.Random(2)
    calls = 500_000
    types = list(DONATE_TO_EDGES.keys())
    lookups = [rng.choice(types) for _ in range(calls)]

    start = time.perf_counter()
    for t in lookups:
        uncached_bfs_lookup(graph, t)
    uncached_total = time.perf_counter() - start

    start = time.perf_counter()
    for t in lookups:
        graph.compatible_donors(t)
    cached_total = time.perf_counter() - start

    return calls, uncached_total, cached_total


if __name__ == "__main__":
    print("=== Benchmark 1: HashTable insert cost (us/op) ===")
    sizes, fixed_t, resize_t = bench_hash_table()
    for n, f, r in zip(sizes, fixed_t, resize_t):
        print(f"  n={n:>7}  fixed={f:6.3f} us/op   resizing={r:6.3f} us/op")

    print("\n=== Benchmark 2: purge_expired cost (ms), 20 expired units ===")
    sizes2, naive_t, opt_t = bench_purge()
    for n, nv, op in zip(sizes2, naive_t, opt_t):
        print(f"  n={n:>7}  naive={nv:8.4f} ms   optimized={op:8.4f} ms   speedup={nv/op:7.1f}x")

    print("\n=== Benchmark 3: compatibility lookup, 500,000 calls ===")
    calls, uncached_total, cached_total = bench_compatibility()
    print(f"  uncached (fresh BFS each call): {uncached_total:.4f} s total, {uncached_total/calls*1e9:.1f} ns/call")
    print(f"  cached (dict lookup):           {cached_total:.4f} s total, {cached_total/calls*1e9:.1f} ns/call")
    print(f"  speedup: {uncached_total/cached_total:.2f}x")
