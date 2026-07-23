# Blood Bank Inventory & Compatibility Matching System

A data structures project modeling a core operational challenge for nonprofit
community blood centers: issuing the right unit of blood to the right patient
before it expires, as fast as possible. Originally built for Project Phase 1
(Data Structure Design and Implementation) and carried forward unchanged for
Phase 2 (Proof of Concept Implementation), since the Phase 1 implementation
already covers the full three-structure design and passes its own test suite.
The longer-term goal is eventually sharing a working version with Oklahoma
Blood Institute.

## The problem

A blood bank's hardest problem isn't running out of blood, it's wasting
blood that already arrived. Every unit has a hard expiration date, and every
unit that expires unused is a donor's contribution that never reached a
patient. At the same time, an emergency request for a rare type needs an
answer in seconds.

## The design

Three data structures, each built from scratch (not Python's `dict` or
`heapq`) to demonstrate the underlying mechanics:

- **`src/min_heap.py`** — A binary min-heap ordering blood units by
  expiration date, enforcing First-Expired-First-Out (FEFO) issuing.
  O(1) to check the soonest-expiring unit, O(log n) to issue it.
- **`src/hash_table.py`** — A hash table with separate chaining, keyed on
  (blood type, location), giving O(1) average lookup of "what do we have
  of this type at this site" before anything gets ranked by expiration.
- **`src/compatibility_graph.py`** — ABO/Rh blood type compatibility
  modeled as a directed graph (donor type → recipient types), traversed
  with BFS, instead of a wall of if/elif rules.
- **`src/blood_bank_inventory.py`** — Ties the three together. The core
  operation, `fulfill_request`, asks the graph which donor types are
  compatible, checks the hash table for each compatible type's pool at
  the requested location, and issues whichever available unit expires
  soonest among all compatible options.

## Running it

```bash
# Each module has a standalone sanity check
python3 src/min_heap.py
python3 src/hash_table.py
python3 src/compatibility_graph.py
python3 src/blood_bank_inventory.py

# Full test suite (15 tests)
python3 tests/test_bloodbank.py
# or: pytest tests/
```

## Project phases

- **Phase 1 (Deliverable 1)** — design and implementation.
- **Phase 2 (Deliverable 2)** — proof of concept, documenting the same
  code above plus test results and next steps toward Phase 3.

Written reports for each deliverable are submitted separately and are not
part of this repository.

## Sources

Design rationale is grounded in peer-reviewed sources (cited in full APA
form in the Phase 1 and Phase 2 reports):

1. Stanger et al. (2012), *Transfusion Medicine Reviews* — FEFO issuing
   as the primary lever against blood wastage.
2. Belfarsi et al. (2025), BIOSTEC/HEALTHINF 2025 — proximity- and
   type-based matching pipelines for blood transfusion systems.
3. Roth, Sönmez, & Ünver (2004), *Quarterly Journal of Economics* — the
   foundational compatibility-graph approach to medical resource matching
   (originally applied to kidney exchange).
4. Yusuf, Abdullahi, Boukar, & Yusuf (2021), *International Journal of
   Advanced Computer Science and Applications* — collision resolution
   trade-offs that shaped the hash table's chaining strategy.
5. Rafique & Mišić (2013), *IEEE Transactions on Software Engineering* —
   the case for the fifteen-test suite validating each structure before
   integration.

## Known limitations

- Models ABO/Rh compatibility only; real cross-matching also considers
  antigen systems like Kell, Duffy, and Kidd.
- Treats all blood products the same way; real shelf lives vary
  significantly (red cells ~42 days, platelets ~5-7 days).
- Uses synthetic data; does not model real donor arrival patterns or
  demand variability.
- A decision-support prototype for a class project, not validated
  software. Real deployment would require extensive testing, regulatory
  review, and integration with existing laboratory information systems.
