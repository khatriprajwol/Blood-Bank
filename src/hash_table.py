"""
Hash Table (separate chaining)
-------------------------------
A hash table built from scratch to show the underlying mechanics:
bucket indexing via a hash function, and collision handling via
chaining. Used here to map a (blood_type, location) key to a MinHeap
of BloodUnit objects at that type and location, giving O(1) average
lookup of "which units of this type do we have at this site" before
the heap is even touched.

Proximity- and type-based lookup like this is exactly the first step
in the matching pipelines described for blood transfusion systems
(Belfarsi et al., 2025): before you can rank candidates by anything,
you need to find the right candidate pool quickly.
"""


class HashTable:
    def __init__(self, bucket_count=16):
        # Each bucket is a list of (key, value) pairs. A list-based
        # bucket is the simplest correct way to handle collisions:
        # if two keys hash to the same bucket, they just live
        # side by side in that bucket's list.
        self._bucket_count = bucket_count
        self._buckets = [[] for _ in range(bucket_count)]
        self._size = 0

    def __len__(self):
        return self._size

    def _hash(self, key):
        # Python's built-in hash() gives a good general-purpose hash
        # for tuples like (blood_type, location); modulo maps it into
        # our fixed number of buckets.
        return hash(key) % self._bucket_count

    def set(self, key, value):
        """Inserts or updates the value for a key. O(1) average."""
        bucket = self._buckets[self._hash(key)]
        for i, (existing_key, _) in enumerate(bucket):
            if existing_key == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1

    def get(self, key, default=None):
        """Looks up the value for a key. O(1) average, O(n) worst case
        if every key collides into the same bucket."""
        bucket = self._buckets[self._hash(key)]
        for existing_key, value in bucket:
            if existing_key == key:
                return value
        return default

    def contains(self, key):
        return self.get(key, _MISSING) is not _MISSING

    def keys(self):
        for bucket in self._buckets:
            for key, _ in bucket:
                yield key

    def items(self):
        for bucket in self._buckets:
            for key, value in bucket:
                yield key, value


_MISSING = object()  # sentinel so None can be a valid stored value


if __name__ == "__main__":
    # Quick sanity check when running this file directly.
    table = HashTable(bucket_count=4)
    table.set(("O-", "OKC"), "heap_placeholder_1")
    table.set(("A+", "Tulsa"), "heap_placeholder_2")
    table.set(("O-", "OKC"), "heap_placeholder_1_updated")  # update, not new

    assert table.get(("O-", "OKC")) == "heap_placeholder_1_updated"
    assert table.get(("B+", "Norman")) is None
    assert len(table) == 2  # only 2 distinct keys, despite 3 set() calls

    print("HashTable sanity check passed.")
