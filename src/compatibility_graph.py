"""
Compatibility Graph (with memoized traversal)
------------------------------------------------
Models ABO/Rh blood type compatibility as a directed graph: an edge
from type X to type Y means a donor of type X can safely donate to a
recipient of type Y. This replaces a wall of if/elif compatibility
rules with a graph the system can traverse, which is easier to verify,
extend, and reason about.

Phase 2 ran a fresh breadth-first search on every call to
compatible_recipients or compatible_donors. That is correct but
wasteful: the graph's edges are fixed once DONATE_TO_EDGES is defined
and never change afterward, so the BFS result for a given start node
is the same every time it is asked. Phase 3 trades a small, fixed
amount of memory, eight cached entries in each direction, for turning
every lookup after construction into a dictionary read instead of a
graph traversal. This is the caching trade-off from Task 1 directly:
recompute once, reuse forever, in exchange for O(V + E) of memory set
aside up front. It also matters more once Phase 3's larger, extended
graphs (see Scaling Strategy) make each individual BFS more expensive.

The graph-based framing of medical compatibility matching follows the
approach introduced for kidney exchange by Roth, Sonmez, and Unver
(2004), who modeled patient-donor compatibility as a graph so that
matching could be solved with graph algorithms instead of ad hoc rules.
The same idea applies directly to blood type compatibility, just with
fixed, well-known edges instead of the case-by-case immunological
compatibility used in organ exchange.
"""

from collections import deque

# Standard ABO/Rh compatibility rules: which donor types can give to
# which recipient types. O- is the universal donor (can give to
# everyone); AB+ is the universal recipient (can receive from anyone).
DONATE_TO_EDGES = {
    "O-":  ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"],
    "O+":  ["O+", "A+", "B+", "AB+"],
    "A-":  ["A-", "A+", "AB-", "AB+"],
    "A+":  ["A+", "AB+"],
    "B-":  ["B-", "B+", "AB-", "AB+"],
    "B+":  ["B+", "AB+"],
    "AB-": ["AB-", "AB+"],
    "AB+": ["AB+"],
}


class CompatibilityGraph:
    def __init__(self):
        # Adjacency list: donor_type -> list of recipient_types they
        # can donate to. Built once at construction since the ABO/Rh
        # rules themselves do not change at runtime.
        self._donor_to_recipients = {
            donor: list(recipients) for donor, recipients in DONATE_TO_EDGES.items()
        }

        # Reverse adjacency list, built by inverting every edge, so
        # "who can donate to this recipient type" is also a direct
        # lookup rather than a scan over every donor type.
        self._recipient_to_donors = {blood_type: [] for blood_type in DONATE_TO_EDGES}
        for donor, recipients in DONATE_TO_EDGES.items():
            for recipient in recipients:
                self._recipient_to_donors[recipient].append(donor)

        # Run the BFS exactly once per node, in each direction, and
        # cache the results. Every call to compatible_recipients or
        # compatible_donors after this is a dict lookup, O(1), instead
        # of a fresh traversal, O(V + E).
        self._recipients_cache = {
            donor: self._bfs(donor, self._donor_to_recipients)
            for donor in self._donor_to_recipients
        }
        self._donors_cache = {
            recipient: self._bfs(recipient, self._recipient_to_donors)
            for recipient in self._recipient_to_donors
        }

    def compatible_recipients(self, donor_type):
        """O(1) cached lookup of every recipient type reachable from
        donor_type. Raises ValueError for an unrecognized type, same
        as the Phase 2 behavior, since a silently empty result could
        be misread as 'no compatible recipients' rather than 'invalid
        input.'"""
        if donor_type not in self._recipients_cache:
            raise ValueError(f"Unknown blood type: {donor_type}")
        return self._recipients_cache[donor_type]

    def compatible_donors(self, recipient_type):
        """Same idea as compatible_recipients, but over the reverse
        graph, and also an O(1) cached lookup."""
        if recipient_type not in self._donors_cache:
            raise ValueError(f"Unknown blood type: {recipient_type}")
        return self._donors_cache[recipient_type]

    def _bfs(self, start, adjacency):
        # Breadth-first traversal from start, written generally so it
        # still works correctly once Phase 3 or later work extends the
        # graph with additional antigen systems that introduce
        # indirect, multi-hop compatibility paths.
        if start not in adjacency:
            raise ValueError(f"Unknown blood type: {start}")

        discovered = set()
        enqueued = {start}
        queue = deque([start])
        reachable = []

        while queue:
            current = queue.popleft()
            for neighbor in adjacency[current]:
                if neighbor not in discovered:
                    discovered.add(neighbor)
                    reachable.append(neighbor)
                if neighbor not in enqueued:
                    enqueued.add(neighbor)
                    queue.append(neighbor)

        return reachable


if __name__ == "__main__":
    # Quick sanity check when running this file directly.
    graph = CompatibilityGraph()

    # O- is the universal donor: should reach all 8 types.
    assert set(graph.compatible_recipients("O-")) == set(DONATE_TO_EDGES.keys())

    # AB+ is the universal recipient: should be reachable from all donors.
    assert set(graph.compatible_donors("AB+")) == set(DONATE_TO_EDGES.keys())

    # AB+ as a donor can only give to other AB+ patients.
    assert graph.compatible_recipients("AB+") == ["AB+"]

    # Unknown type still raises, same as Phase 2.
    try:
        graph.compatible_recipients("Z+")
        assert False, "expected ValueError"
    except ValueError:
        pass

    print("CompatibilityGraph sanity check passed.")
