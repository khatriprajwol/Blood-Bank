# Blood Bank Inventory & Compatibility Matching System

A data structures project modeling a core operational challenge for nonprofit
community blood centers: issuing the right unit of blood to the right patient
before it expires, as fast as possible. Built for Project Phase 1 (Data
Structure Design and Implementation), carried forward unchanged for Phase 2
(Proof of Concept Implementation), and optimized for Phase 3 (Optimization,
Scaling, and Final Evaluation) with a resizing hash table, a cached
compatibility graph, and expired-unit purging. The longer-term goal is
eventually sharing a working version with Oklahoma Blood Institute.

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
  As of Phase 3, it doubles its bucket count and rehashes once the load
  factor crosses 0.75, keeping that O(1) average bounded as the inventory
  grows instead of degrading toward O(n).
- **`src/compatibility_graph.py`** — ABO/Rh blood type compatibility
  modeled as a directed graph (donor type → recipient types), traversed
  with BFS, instead of a wall of if/elif rules. As of Phase 3, every
  traversal result is cached at construction, so lookups after that are
  O(1) dictionary reads rather than a fresh BFS on every call.
- **`src/blood_bank_inventory.py`** — Ties the three together. The core
  operation, `fulfill_request`, asks the graph which donor types are
  compatible, checks the hash table for each compatible type's pool at
  the requested location, and issues whichever available unit expires
  soonest among all compatible options. As of Phase 3, it also exposes
  `purge_expired`, which removes expired units by popping the front of
  each heap while it's expired, an O(r log n) operation (r = units
  removed) rather than a full O(n) scan.

## Running it

```bash
# Each module has a standalone sanity check
python3 src/min_heap.py
python3 src/hash_table.py
python3 src/compatibility_graph.py
python3 src/blood_bank_inventory.py

# Full test suite (24 tests)
python3 tests/test_bloodbank.py
# or: pytest tests/

# Phase 3 benchmarks: compares the Phase 2 baseline against the Phase 3
# optimizations directly (hash table resizing, compatibility caching,
# purge_expired vs. a naive rebuild)
python3 bench/benchmark.py
```

## Project phases

- **Phase 1 (Deliverable 1)** — design and implementation.
- **Phase 2 (Deliverable 2)** — proof of concept, documenting the same
  code above plus test results and next steps toward Phase 3.
- **Phase 3 (Deliverable 3)** — optimization, scaling, and final
  evaluation: hash table resizing, compatibility graph caching,
  `purge_expired`, a test suite grown from 15 to 24 tests including a
  20,000-unit stress test against a brute-force reference, and real
  benchmark comparisons against the Phase 2 baseline.

Written reports for each deliverable are submitted separately and are not
part of this repository.

## Sources

Design rationale is grounded in peer-reviewed sources (cited in full APA
form in the Phase 1, Phase 2, and Phase 3 reports):

1. Stanger et al. (2012), *Transfusion Medicine Reviews* — FEFO issuing
   as the primary lever against blood wastage.
2. Belfarsi et al. (2025), BIOSTEC/HEALTHINF 2025 — proximity- and
   type-based matching pipelines for blood transfusion systems.
3. Roth, Sönmez, & Ünver (2004), *Quarterly Journal of Economics* — the
   foundational compatibility-graph approach to medical resource matching
   (originally applied to kidney exchange).
4. Yusuf, Abdullahi, Boukar, & Yusuf (2021), *International Journal of
   Advanced Computer Science and Applications* — collision resolution
   trade-offs that shaped the hash table's chaining and resizing strategy.
5. Rafique & Mišić (2013), *IEEE Transactions on Software Engineering* —
   the case for the fifteen-test suite validating each structure before
   integration.
6. Tarjan (1985), *SIAM Journal on Algebraic and Discrete Methods* — the
   amortized-analysis basis for the hash table's doubling resize strategy.
7. Meloca & Nunes (2022), *Empirical Software Engineering* — the
   memory-for-speed trade-off behind caching the compatibility graph's
   traversal results.
8. Avritzer & Weyuker (1995), *IEEE Transactions on Software Engineering*
   — the load/stress testing approach behind the 20,000-unit scale test.

## Known limitations

- Models ABO/Rh compatibility only; real cross-matching also considers
  antigen systems like Kell, Duffy, and Kidd. The compatibility graph's
  cached-traversal design (Phase 3) is meant to support this extension
  without a rewrite, but the extension itself hasn't been built yet.
- Treats all blood products the same way; real shelf lives vary
  significantly (red cells ~42 days, platelets ~5-7 days).
- Uses synthetic data; does not model real donor arrival patterns or
  demand variability.
- A decision-support prototype for a class project, not validated
  software. Phase 3 added stress testing at 20,000+ units, but real
  deployment would still require production-scale testing, regulatory
  review, and integration with existing laboratory information systems.
