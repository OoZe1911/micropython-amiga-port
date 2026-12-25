# Accuracy test for float powers (reset_fpcr() in main.c, powf() in amiga_mphal.c).
#
# Run under WinUAE or on real hardware:
#     micropython samples/test_pow.py
#
# Every expected value is exact in single precision, or is computed with a
# single correctly rounded division, so results are compared with ==.

import math

failures = 0


def check(label, cases):
    global failures
    bad = [c for c in cases if c[1] != c[2]]
    print("{}: {}/{} ok".format(label, len(cases) - len(bad), len(cases)))
    for name, got, want in bad[:5]:
        print("   FAIL {} -> {} (expected {})".format(name, got, want))
    failures += len(bad)


# All squares below 2**24. Only failures are stored, to fit in the default heap.
bad = 0
for n in range(1, 4096):
    r = (n * n) ** 0.5
    if r != n:
        bad += 1
        if bad <= 5:
            print("   FAIL {}**0.5 -> {} (expected {})".format(n * n, r, n))
print("perfect squares ** 0.5: {}/4095 ok".format(4095 - bad))
failures += bad

check("math.pow(square, 0.5)",
      [("pow({},0.5)".format(n * n), math.pow(n * n, 0.5), n) for n in range(1, 101)])

powers = []
for b in range(2, 13):
    e = 1
    while b ** e < 16777216:
        powers.append(("{}.0**{}".format(b, e), float(b) ** e, b ** e))
        e += 1
check("integer powers", powers)

check("decimal literals",
      [(s, float(s), n / d) for s, n, d in (
          ("0.1", 1, 10), ("0.01", 1, 100), ("0.001", 1, 1000),
          ("0.0001", 1, 10000), ("0.015", 15, 1000), ("3.14159", 314159, 100000))])

check("round()",
      [("round(1234.567, 2)", round(1234.567, 2), 123457 / 100),
       ("round(3.14159, 3)", round(3.14159, 3), 3142 / 1000),
       ("round(0.126, 2)", round(0.126, 2), 13 / 100)])

# The original failure: squares of primes were counted as primes.
total = 0
for n in range(2, 1000):
    for d in range(2, int(n ** 0.5) + 1):
        if n % d == 0:
            break
    else:
        total += n
check("sum of primes < 1000", [("sum", total, 76127)])

print("ALL OK" if failures == 0 else "{} FAILURE(S)".format(failures))
