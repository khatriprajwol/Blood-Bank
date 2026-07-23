"""
Hash Table (separate chaining, with dynamic resizing)
-------------------------------------------------------
A hash table built from scratch to show the underlying mechanics:
bucket indexing via a hash function, and collision handling via
chaining. Used here to map a (blood_type, location) key to a MinHeap
of BloodUnit objects at that type and location, giving O(1) average
lookup of "which units of this type do we have at this site" before
the heap is even touched.

Phase 2 used a fixed bucket count. Yusuf et al. (2021) found that
every collision resolution technique, chaining included, degrades
toward non-constant access time as the load factor climbs, since a
fixed number of buckets means chains keep growing as more keys are
added. Phase 3 fixes that by doubling the bucket count and rehashing
whenever the load factor crosses a threshold, so the average chain
length stays bounded no matter how large the inventory grows.

Proximity- and type-based lookup like this is exactly the first step
in the matching pipelines described for blood transfusion systems
(Belfarsi et al., 2025): before you can rank candidates by anything,
you need to find the right candidate pool quickly.
"""

MAX_LOAD_FACTOR = 0.75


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

    def _hash(self, key, bucket_count=None):
        # Python's built-in hash() gives a good general-purpose hash
        # for tuples like (blood_type, location); modulo maps it into
        # the current number of buckets.
        return hash(key) % (bucket_count or self._bucket_count)

    def set(self, key, value):
        """Inserts or updates the value for a key. O(1) average,
        amortized O(1) even counting occasional resizes, the same way
        a dynamic array's append is amortized O(1) despite occasional
        full-array copies."""
        bucket = self._buckets[self._hash(key)]
        for i, (existing_key, _) in enumerate(bucket):
            if existing_key == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1
        if self._size / self._bucket_count > MAX_LOAD_FACTOR:
            self._resize(self._bucket_count * 2)

    def _resize(self, new_bucket_count):
        """Rebuilds the table at a larger bucket count and rehashes
        every existing entry into it. O(n) for the resize itself, but
        doubling the size each time means resizes become exponentially
        rarer, so the amortized cost per insert stays O(1)."""
        new_buckets = [[] for _ in range(new_bucket_count)]
        for bucket in self._buckets:
            for key, value in bucket:
                new_buckets[self._hash(key, new_bucket_count)].append((key, value))
        self._buckets = new_buckets
        self._bucket_count = new_bucket_count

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

    def load_factor(self):
        return self._size / self._bucket_count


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

    # Force enough inserts to trigger a resize and confirm nothing breaks.
    big_table = HashTable(bucket_count=4)
    for i in range(1000):
        big_table.set(f"key{i}", i)
    assert len(big_table) == 1000
    assert all(big_table.get(f"key{i}") == i for i in range(1000))
    assert big_table._bucket_count > 4

    print("HashTable sanity check passed.")
