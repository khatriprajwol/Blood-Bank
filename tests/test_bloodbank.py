"""
Correctness tests for MinHeap, HashTable, CompatibilityGraph, and the
integrated BloodBankInventory.

Run with: pytest tests/test_bloodbank.py
(from the project root, with src/ on the Python path)
"""

import sys
import os
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from min_heap import MinHeap
from hash_table import HashTable
from compatibility_graph import CompatibilityGraph
from blood_bank_inventory import BloodBankInventory, BloodUnit


# ---- MinHeap -------------------------------------------------------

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


# ---- HashTable -------------------------------------------------------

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


# ---- CompatibilityGraph -----------------------------------------------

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


# ---- BloodBankInventory (integration) -------------------------------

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
