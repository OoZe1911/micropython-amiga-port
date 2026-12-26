# Test of time.ticks_ms(), ticks_us() and ticks_cpu() (E-Clock, amiga_mphal.c).
#
# Run under WinUAE or on real hardware:
#     micropython samples/test_ticks.py

import time

failures = 0


def check(label, ok, info=""):
    global failures
    print("{}: {} {}".format(label, "ok" if ok else "FAIL", info))
    failures += not ok


# Never goes backwards, and is much finer than the 20 ms of DateStamp().
last = time.ticks_us()
backwards = 0
steps = []
for _ in range(500):
    now = time.ticks_us()
    d = time.ticks_diff(now, last)
    if d < 0:
        backwards += 1
    elif d > 0:
        steps.append(d)
    last = now
check("never goes backwards", backwards == 0)
check("resolution", steps and min(steps) < 10000, "(shortest step: {} us)".format(min(steps) if steps else None))

# Agrees with sleep_ms(), which works in 20 ms steps.
for ms in (100, 500, 1000):
    t = time.ticks_ms()
    time.sleep_ms(ms)
    d = time.ticks_diff(time.ticks_ms(), t)
    check("sleep_ms({})".format(ms), ms - 40 <= d <= ms + 200, "(measured: {} ms)".format(d))

# ticks_ms() and ticks_us() run at the same speed.
m, u = time.ticks_ms(), time.ticks_us()
time.sleep_ms(300)
dm, du = time.ticks_diff(time.ticks_ms(), m), time.ticks_diff(time.ticks_us(), u)
check("ms and us agree", abs(du - dm * 1000) < 20000, "({} ms, {} us)".format(dm, du))

c = time.ticks_cpu()
time.sleep_ms(100)
check("ticks_cpu advances", time.ticks_diff(time.ticks_cpu(), c) > 0)

print("ALL OK" if failures == 0 else "{} FAILURE(S)".format(failures))
