"""
Blood Bank Inventory System
-----------------------------
Ties the three data structures together into one working system:

  - CompatibilityGraph answers "which donor types can supply this
    recipient type" without hardcoded if/elif rules.
  - HashTable maps (blood_type, location) to a MinHeap of that
    type's available units at that location, giving O(1) average
    access to the right pool of candidates.
  - MinHeap keeps each pool ordered by expiration date, so the
    soonest-to-expire compatible unit is always the cheapest one to
    retrieve, enforcing First-Expired-First-Out (FEFO) issuing.

A request for blood is fulfilled by: (1) asking the compatibility
graph which donor types can supply the requested type, (2) looking up
each compatible type's heap at the requested location via the hash
table, (3) peeking the earliest expiration date across those heaps,
and (4) popping from whichever heap holds that unit.
"""

from dataclasses import dataclass, field
from datetime import date

from min_heap import MinHeap
from hash_table import HashTable
from compatibility_graph import CompatibilityGraph


@dataclass(order=True)
class BloodUnit:
    # 'order=True' plus listing expiration_date first makes BloodUnit
    # instances directly comparable by expiration date, which is
    # exactly what MinHeap needs to keep units in FEFO order without
    # any extra comparator code.
    expiration_date: date
    unit_id: str = field(compare=False)
    blood_type: str = field(compare=False)
    location: str = field(compare=False)


class BloodBankInventory:
    def __init__(self):
        self._graph = CompatibilityGraph()
        # Keys are (blood_type, location); values are MinHeap[BloodUnit].
        self._pools = HashTable(bucket_count=64)

    def add_unit(self, unit: BloodUnit):
        """Adds a newly collected unit to the correct pool. O(1) average
        to find the pool, O(log n) to insert into its heap."""
        key = (unit.blood_type, unit.location)
        heap = self._pools.get(key)
        if heap is None:
            heap = MinHeap()
            self._pools.set(key, heap)
        heap.push(unit)

    def fulfill_request(self, recipient_type, location):
        """
        Finds and removes the single best unit to issue for a request:
        the soonest-to-expire unit among every blood type compatible
        with the recipient, at the given location.

        Returns the issued BloodUnit, or None if no compatible unit
        is available at that location.
        """
        compatible_types = self._graph.compatible_donors(recipient_type)

        best_type = None
        best_heap = None

        # Check the front of each compatible type's heap. This is
        # O(k) heap peeks, where k is the number of compatible donor
        # types (at most 8 here), not a scan over every unit in
        # inventory.
        for donor_type in compatible_types:
            heap = self._pools.get((donor_type, location))
            if heap is None or heap.is_empty():
                continue
            if best_heap is None or heap.peek() < best_heap.peek():
                best_type = donor_type
                best_heap = heap

        if best_heap is None:
            return None  # nothing compatible in stock at this location

        return best_heap.pop()

    def units_available(self, blood_type, location):
        """Returns how many units of a specific type are on hand at a
        location, without removing anything. O(1) average."""
        heap = self._pools.get((blood_type, location))
        return len(heap) if heap else 0


if __name__ == "__main__":
    # Small end-to-end demonstration.
    inventory = BloodBankInventory()

    sample_units = [
        BloodUnit(date(2026, 7, 20), "U001", "O-",  "OKC"),
        BloodUnit(date(2026, 7, 15), "U002", "O-",  "OKC"),
        BloodUnit(date(2026, 7, 25), "U003", "O+",  "OKC"),
        BloodUnit(date(2026, 7, 18), "U004", "A+",  "OKC"),
        BloodUnit(date(2026, 7, 22), "U005", "AB+", "OKC"),
    ]
    for unit in sample_units:
        inventory.add_unit(unit)

    print("O- units available at OKC:", inventory.units_available("O-", "OKC"))

    # An A+ patient at OKC can receive from O-, O+, A-, or A+.
    # Among what's in stock, U002 (O-, expiring 7/15) is the soonest
    # to expire, so it should be the one issued.
    issued = inventory.fulfill_request("A+", "OKC")
    print(f"Issued for A+ request: {issued.unit_id} "
          f"({issued.blood_type}, expires {issued.expiration_date})")

    assert issued.unit_id == "U002"
    print("Integration sanity check passed.")
