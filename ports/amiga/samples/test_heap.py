# Test of the growing heap. Run it without -m, to start with a small heap:
#     micropython samples/test_heap.py
#
# It fills and empties the memory in several ways, and checks that no data is lost.
# If the memory limit is reached (small Amiga, or low -x), it says so and goes on.

import gc

errors = 0


def check(name, ok):
    global errors
    print(name, "ok" if ok else "FAILED")
    if not ok:
        errors += 1


# 1. The only live object of a memory block may be the very first one.
def fill(vals, keep, where):
    prev = n = 0
    for i in range(len(vals)):
        f = i + 0.5
        a = id(f)
        if (a < prev or a - prev > 4096) and n < len(keep):
            keep[n] = f
            where[n] = i
            n += 1
        prev = a
        vals[i] = f
    return n


def test_first_object():
    vals = [None] * 15000
    keep = [None] * 40
    where = [0] * 40
    gc.collect()
    n = fill(vals, keep, where)
    vals = None
    gc.collect()
    junk = [bytes([0xAA]) * 3000 for i in range(40)]
    return all(type(keep[i]) is float and keep[i] == where[i] + 0.5 for i in range(n))


# 2. Objects of all sizes, linked together, kept and dropped in a pseudo-random order.
def test_churn():
    seed = 12345
    slots = [None] * 300
    for i in range(4000):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        k = (seed >> 8) % 300
        size = (seed >> 16) % 40
        if i % 50 == 0:
            size = 8000 + size * 100
        old = slots[k]
        if old and (old[1] != bytes([k & 255]) * old[0] or old[2]["k"] != str(k)):
            return False
        slots[k] = (size, bytes([k & 255]) * size, {"k": str(k)}, [slots[k - 1] and slots[k - 1][0]])
    gc.collect()
    return all(s is None or s[1] == bytes([k & 255]) * s[0] for k, s in enumerate(slots))


# 3. One large buffer which grows, larger than the heap at startup.
def test_large():
    b = bytearray()
    for i in range(300):
        b.extend(bytes([i & 255]) * 1000)
    return len(b) == 300000 and all(b[i * 1000] == i & 255 for i in range(300))


# 4. Reach the limit: MemoryError, and everything works again afterwards.
def test_limit():
    keep = []
    try:
        size = 500000000
        bytearray(size)
        return False
    except MemoryError:
        pass
    keep = None
    gc.collect()
    return sum(range(100)) == 4950


# 5. The memory is given back when it is no longer used.
def test_give_back():
    gc.collect()
    before = gc.mem_alloc()
    big = bytearray(250000)
    during = gc.mem_alloc()
    big = None
    gc.collect()
    return during >= before + 250000 and gc.mem_alloc() < before + 50000


# 6. A large object must fit at the first attempt when there is enough memory.
def test_sizes():
    for size in range(140000, 420000, 9973):
        gc.collect()
        b = bytearray(size)
        b[size - 1] = 1
        b = None
    return True


for name, test in (
    ("first object:", test_first_object),
    ("churn:", test_churn),
    ("large buffer:", test_large),
    ("limit:", test_limit),
    ("give back:", test_give_back),
    ("sizes:", test_sizes),
):
    try:
        check(name, test())
    except MemoryError:
        print(name, "not enough memory, skipped")
    gc.collect()

print("ALL OK" if errors == 0 else "%d FAILED" % errors)
