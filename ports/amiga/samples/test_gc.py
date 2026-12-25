# Garbage collector stress test (MICROPY_GC_SCAN_HALFWORDS in mpconfigport.h).
#
# Run under WinUAE or on real hardware, with the default heap:
#     micropython samples/test_gc.py
#
# gc.threshold() forces very frequent collections, including while code is being
# compiled. If the GC misses a live pointer, this ends in a wrong result, an
# absurd NameError or an assertion failure in qstr.c. Also checks the alignment of
# the VM state on the stack (alloca() in mpconfigport.h).

import gc

N = 12
src = []
for i in range(N):
    src.append(
        "def func_{0}(arg_{0}, other_{0}=({0}, 'const_{0}')):\n"
        "    local_{0} = [arg_{0} + k_{0} for k_{0} in range(5)]\n"
        "    def inner_{0}(): return local_{0}, other_{0}, 'text_{0}', {0}.5\n"
        "    return inner_{0}()\n".format(i))
src = "".join(src)

failures = 0
for threshold in (64, 256, 1000, 4000):
    gc.collect()
    gc.threshold(threshold)
    env = {}
    try:
        exec(src, env)
        junk = [[j] * 4 for j in range(300)]
        ok = True
        for i in range(N):
            want = ([10 + i + k - i for k in range(5)], (i, "const_%d" % i), "text_%d" % i, i + 0.5)
            if env["func_%d" % i](10) != want:
                ok = False
    except Exception as e:
        print("  ", type(e).__name__, e)
        ok = False
    gc.threshold(-1)
    print("threshold {}: {}".format(threshold, "ok" if ok else "FAIL"))
    failures += not ok



# VM state alignment: these crashed when alloca() left the stack misaligned.
class CM:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def with_break():
    n = 0
    for i in range(5):
        with CM():
            n += 1
            if i == 2:
                break
    return n


def reraise():
    try:
        raise ValueError("val", 3)
    except ValueError:
        raise


def nested(depth):
    if depth:
        return nested(depth - 1)
    try:
        reraise()
    except ValueError as e:
        return with_break(), e.args


ok = all(nested(d) == (3, ("val", 3)) for d in range(6))
print("with/raise at various depths: {}".format("ok" if ok else "FAIL"))
failures += not ok

print("ALL OK" if failures == 0 else "{} FAILURE(S)".format(failures))
