"""
Min-Heap
--------
A binary min-heap built from scratch (not Python's heapq) to show the
underlying mechanics: sift-up on insert, sift-down on removal. Used here
to keep blood units ordered by expiration date, so the unit closest to
expiring is always the cheapest item to retrieve: O(1) to look at,
O(log n) to remove.

This is the data structure behind First-Expired-First-Out (FEFO)
issuing, which the blood banking literature identifies as central to
minimizing wastage from time-expired units (Stanger et al., 2012).
"""


class MinHeap:
    def __init__(self):
        # Backing array. Index 0 is unused conceptually simple version:
        # we just use 0-indexing directly, where for node i, children
        # live at 2i+1 and 2i+2, and the parent lives at (i-1)//2.
        self._data = []

    def __len__(self):
        return len(self._data)

    def is_empty(self):
        return len(self._data) == 0

    def peek(self):
        """Returns the smallest item without removing it. O(1)."""
        if self.is_empty():
            raise IndexError("peek from an empty heap")
        return self._data[0]

    def push(self, item):
        """
        Inserts an item and restores the heap property. O(log n).
        'item' must support comparison (<) against other items already
        in the heap, since ordering is defined however the caller's
        item type defines __lt__.
        """
        self._data.append(item)
        self._sift_up(len(self._data) - 1)

    def pop(self):
        """
        Removes and returns the smallest item. O(log n).
        Swaps the root with the last leaf, shrinks the array, then
        sifts the new root down until the heap property holds again.
        """
        if self.is_empty():
            raise IndexError("pop from an empty heap")

        smallest = self._data[0]
        last = self._data.pop()

        if self._data:
            self._data[0] = last
            self._sift_down(0)

        return smallest

    def _sift_up(self, index):
        # Bubble the item at 'index' up while it is smaller than its
        # parent, restoring the min-heap property after an insertion.
        while index > 0:
            parent = (index - 1) // 2
            if self._data[index] < self._data[parent]:
                self._data[index], self._data[parent] = (
                    self._data[parent],
                    self._data[index],
                )
                index = parent
            else:
                break

    def _sift_down(self, index):
        # Push the item at 'index' down toward whichever child is
        # smaller, restoring the min-heap property after a removal.
        size = len(self._data)
        while True:
            left = 2 * index + 1
            right = 2 * index + 2
            smallest = index

            if left < size and self._data[left] < self._data[smallest]:
                smallest = left
            if right < size and self._data[right] < self._data[smallest]:
                smallest = right

            if smallest == index:
                break

            self._data[index], self._data[smallest] = (
                self._data[smallest],
                self._data[index],
            )
            index = smallest


if __name__ == "__main__":
    # Quick sanity check when running this file directly.
    heap = MinHeap()
    for value in [5, 2, 9, 1, 5, 6, 3]:
        heap.push(value)

    popped = []
    while not heap.is_empty():
        popped.append(heap.pop())

    print("Popped in order:", popped)
    assert popped == sorted([5, 2, 9, 1, 5, 6, 3])
    print("MinHeap sanity check passed.")
