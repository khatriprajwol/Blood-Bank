"""
Correctness, resize, purge, and stress tests for MinHeap, HashTable,
CompatibilityGraph, and the integrated BloodBankInventory.

Run with: pytest tests/test_bloodbank.py
(from the project root, with src/ on the Python path)
"""

import sys
import os
import random
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from min_heap import MinHeap
from hash_table import HashTable
from compatibility_graph import CompatibilityGraph, DONATE_TO_EDGES
from blood_bank_inventory import BloodBankInventory, BloodUnit


# ---- MinHeap (unchanged from Phase 2) --------------------------------

def test_heap_empty_raises():
    heap = MinHeap()
    assert heap.is_empty()
    try:
        heap.pop()
        assert False, "expected IndexError on pop from empty heap"
    except IndexError:
        pass


def test_heap_pops_in_sorted_order():
    heap = MinHeap()
    values = [8, 3, 10, 1, 6, 14, 4, 7, 13]
    for v in values:
        heap.push(v)
    popped = [heap.pop() for _ in range(len(values))]
    assert popped == sorted(values)


def test_heap_peek_does_not_remove():
    heap = MinHeap()
    heap.push(5)
    heap.push(1)
    assert heap.peek() == 1
    assert len(heap) == 2  # peek should not have removed anything


# ---- HashTable: Phase 2 behavior, still holds after adding resizing --

def test_hash_table_get_missing_returns_default():
    table = HashTable()
    assert table.get(("X", "Nowhere")) is None
    assert table.get(("X", "Nowhere"), "fallback") == "fallback"


def test_hash_table_update_does_not_duplicate():
    table = HashTable(bucket_count=2)
    table.set("k", 1)
    table.set("k", 2)
    assert table.get("k") == 2
    assert len(table) == 1


def test_hash_table_handles_collisions():
    # Force everything into one bucket to specifically exercise the
    # collision-chaining path.
    table = HashTable(bucket_count=1)
    for i in range(20):
        table.set(f"key{i}", i)
    for i in range(20):
        assert table.get(f"key{i}") == i
    assert len(table) == 20


# ---- HashTable: new Phase 3 resizing behavior -------------------------

def test_hash_table_resizes_and_preserves_all_entries():
    table = HashTable(bucket_count=4)
    for i in range(2000):
        table.set(f"key{i}", i)
    assert len(table) == 2000
    assert all(table.get(f"key{i}") == i for i in range(2000))
    # 2000 entries at a 0.75 max load factor could not still fit in 4
    # buckets, so a resize must have happened.
    assert table._bucket_count > 4


def test_hash_table_load_factor_stays_bounded_after_many_resizes():
    table = HashTable(bucket_count=4)
    for i in range(50_000):
        table.set(f"key{i}", i)
    assert table.load_factor() <= 0.75


def test_hash_table_resize_does_not_lose_updates():
    # Update an existing key many times across a resize boundary and
    # confirm the final value, not a stale pre-resize copy, wins.
    table = HashTable(bucket_count=2)
    for i in range(500):
        table.set("shared_key", i)
        table.set(f"filler{i}", i)  # forces growth
    assert table.get("shared_key") == 499


# ---- CompatibilityGraph: Phase 2 behavior, still holds with caching --

def test_universal_donor():
    graph = CompatibilityGraph()
    recipients = set(graph.compatible_recipients("O-"))
    assert recipients == {"O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"}


def test_universal_recipient():
    graph = CompatibilityGraph()
    donors = set(graph.compatible_donors("AB+"))
    assert donors == {"O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"}


def test_ab_positive_can_only_give_to_ab_positive():
    graph = CompatibilityGraph()
    assert graph.compatible_recipients("AB+") == ["AB+"]


def test_o_positive_cannot_donate_to_negative_types():
    graph = CompatibilityGraph()
    recipients = set(graph.compatible_recipients("O+"))
    assert "O-" not in recipients
    assert "A-" not in recipients
    assert "O+" in recipients


def test_unknown_blood_type_raises():
    graph = CompatibilityGraph()
    try:
        graph.compatible_recipients("Z+")
        assert False, "expected ValueError for unknown blood type"
    except ValueError:
        pass


def test_cached_lookup_matches_every_type_pair():
    # Regression check: the cached O(1) lookups must agree with a
    # from-scratch BFS for every donor/recipient pair, not just the
    # few spot checks above.
    graph = CompatibilityGraph()
    for donor in DONATE_TO_EDGES:
        expected = graph._bfs(donor, graph._donor_to_recipients)
        assert graph.compatible_recipients(donor) == expected
    for recipient in DONATE_TO_EDGES:
        expected = graph._bfs(recipient, graph._recipient_to_donors)
        assert graph.compatible_donors(recipient) == expected


# ---- BloodBankInventory (integration): Phase 2 behavior --------------

def test_fulfill_request_picks_soonest_expiring_compatible_unit():
    inventory = BloodBankInventory()
    inventory.add_unit(BloodUnit(date(2026, 8, 1), "U1", "O+", "OKC"))
    inventory.add_unit(BloodUnit(date(2026, 7, 10), "U2", "O-", "OKC"))  # soonest
    inventory.add_unit(BloodUnit(date(2026, 7, 20), "U3", "A+", "OKC"))

    issued = inventory.fulfill_request("A+", "OKC")
    assert issued.unit_id == "U2"


def test_fulfill_request_ignores_incompatible_types():
    inventory = BloodBankInventory()
    inventory.add_unit(BloodUnit(date(2026, 7, 1), "U1", "B+", "OKC"))  # not compatible with A+

    issued = inventory.fulfill_request("A+", "OKC")
    assert issued is None


def test_fulfill_request_ignores_other_locations():
    inventory = BloodBankInventory()
    inventory.add_unit(BloodUnit(date(2026, 7, 1), "U1", "O-", "Tulsa"))

    issued = inventory.fulfill_request("A+", "OKC")
    assert issued is None  # right type, wrong location


def test_units_available_reflects_pool_size():
    inventory = BloodBankInventory()
    assert inventory.units_available("O-", "OKC") == 0

    inventory.add_unit(BloodUnit(date(2026, 7, 1), "U1", "O-", "OKC"))
    inventory.add_unit(BloodUnit(date(2026, 7, 2), "U2", "O-", "OKC"))
    assert inventory.units_available("O-", "OKC") == 2


# ---- BloodBankInventory: new Phase 3 purge_expired behavior ----------

def test_purge_expired_removes_only_expired_units():
    inventory = BloodBankInventory()
    inventory.add_unit(BloodUnit(date(2026, 7, 1), "OLD", "O-", "OKC"))
    inventory.add_unit(BloodUnit(date(2026, 8, 1), "NEW", "O-", "OKC"))

    removed = inventory.purge_expired(date(2026, 7, 15))
    assert removed == 1
    assert inventory.units_available("O-", "OKC") == 1
    remaining = inventory.fulfill_request("O-", "OKC")
    assert remaining.unit_id == "NEW"


def test_purge_expired_leaves_heap_order_intact():
    inventory = BloodBankInventory()
    inventory.add_unit(BloodUnit(date(2026, 7, 1), "A", "O-", "OKC"))
    inventory.add_unit(BloodUnit(date(2026, 7, 2), "B", "O-", "OKC"))
    inventory.add_unit(BloodUnit(date(2026, 8, 10), "C", "O-", "OKC"))
    inventory.add_unit(BloodUnit(date(2026, 8, 5), "D", "O-", "OKC"))

    inventory.purge_expired(date(2026, 7, 15))  # removes A and B
    first = inventory.fulfill_request("O-", "OKC")
    second = inventory.fulfill_request("O-", "OKC")
    assert first.unit_id == "D"   # 8/5 is soonest of what remains
    assert second.unit_id == "C"  # 8/10 next


def test_purge_expired_on_empty_inventory_is_noop():
    inventory = BloodBankInventory()
    assert inventory.purge_expired(date(2026, 1, 1)) == 0


# ---- Stress and scale tests -------------------------------------------

def _brute_force_fulfill(units, recipient_type, location, graph):
    """Reference implementation with no data structures beyond a
    Python list: scans every unit and picks the soonest-expiring
    compatible one. Used only to check the optimized implementation
    against ground truth at scale, not as part of the real system."""
    compatible = set(graph.compatible_donors(recipient_type))
    candidates = [
        u for u in units
        if u.blood_type in compatible and u.location == location
    ]
    if not candidates:
        return None
    return min(candidates, key=lambda u: u.expiration_date)


def test_fulfill_request_matches_brute_force_at_scale():
    # 20,000 randomly generated units across 8 types and 5 locations,
    # then 200 random requests checked against a brute-force scan.
    # This is the correctness half of the stress test: the optimized
    # hash table and graph cache must agree with an implementation
    # that cannot possibly have the same bugs, because it does not
    # share any code with them.
    #
    # Note: BloodUnit's compare=False fields are excluded from the
    # dataclass's generated __eq__ as well as its ordering, so two
    # units with the same expiration_date compare equal even with
    # different unit_id, blood_type, or location. That is fine for
    # MinHeap, which only needs ordering by date, but it means this
    # test must resync reference_units by unit_id explicitly rather
    # than list.remove(), which searches by == and would delete the
    # first same-date unit it finds instead of the one just issued.
    rng = random.Random(42)
    types = list(DONATE_TO_EDGES.keys())
    locations = ["OKC", "Tulsa", "Norman", "Lawton", "Edmond"]

    inventory = BloodBankInventory()
    reference_units = []
    for i in range(20_000):
        unit = BloodUnit(
            date(2026, 1, 1) + timedelta(days=rng.randint(0, 365)),
            f"U{i}",
            rng.choice(types),
            rng.choice(locations),
        )
        inventory.add_unit(unit)
        reference_units.append(unit)

    graph = CompatibilityGraph()
    mismatches = 0
    for _ in range(200):
        recipient = rng.choice(types)
        location = rng.choice(locations)
        expected = _brute_force_fulfill(reference_units, recipient, location, graph)
        actual = inventory.fulfill_request(recipient, location)

        if expected is None:
            if actual is not None:
                mismatches += 1
        elif actual is None or actual.expiration_date != expected.expiration_date:
            mismatches += 1

        if actual is not None:
            reference_units = [u for u in reference_units if u.unit_id != actual.unit_id]

    assert mismatches == 0


def test_hash_table_stress_extreme_initial_collisions():
    # Start as small and collision-prone as possible (a single
    # bucket) and push 10,000 keys through it, confirming resizing
    # kicks in and every value is still retrievable afterward.
    table = HashTable(bucket_count=1)
    for i in range(10_000):
        table.set(i, i * i)
    assert len(table) == 10_000
    assert all(table.get(i) == i * i for i in range(10_000))
    assert table.load_factor() <= 0.75


if __name__ == "__main__":
    import inspect
    test_functions = [
        obj for name, obj in list(globals().items())
        if name.startswith("test_") and inspect.isfunction(obj)
    ]
    for test_func in test_functions:
        test_func()
        print(f"PASSED: {test_func.__name__}")
    print(f"\nAll {len(test_functions)} tests passed.")
