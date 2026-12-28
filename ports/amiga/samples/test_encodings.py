# Test of str.encode() and bytes.decode(): Latin-1 is an addition of the Amiga port,
# MicroPython 1.29 itself only knows "utf-8", "utf8" and "ascii".
#
#     micropython samples/test_encodings.py

failures = 0


def check(label, func, expected):
    global failures
    try:
        result = func()
    except Exception as e:
        result = type(e)
    if result != expected:
        failures += 1
        print("FAIL", label, "got", repr(result), "expected", repr(expected))


ALL = bytes(range(256))
E_ACUTE = "caf\u00e9"
EURO = "\u20ac5"

for name in ("latin-1", "latin1", "iso-8859-1", "ISO-8859-1", "Latin_1", "iso8859-1"):
    check(name, lambda: b"caf\xe9".decode(name), E_ACUTE)
    check(name, lambda: E_ACUTE.encode(name), b"caf\xe9")
for name in ("utf-8", "utf8", "UTF-8", "Utf_8", "UTF8"):
    check(name, lambda: b"caf\xc3\xa9".decode(name), E_ACUTE)
    check(name, lambda: E_ACUTE.encode(name), b"caf\xc3\xa9")
for name in ("ascii", "ASCII", "us-ascii"):
    check(name, lambda: b"abc".decode(name), "abc")
    check(name, lambda: E_ACUTE.encode(name), UnicodeError)
    check(name, lambda: b"\xe9".decode(name), UnicodeError)

check("all bytes", lambda: ALL.decode("latin-1").encode("latin-1"), ALL)
check("all chars", lambda: [ord(c) for c in ALL.decode("latin-1")], list(range(256)))
check("empty", lambda: b"".decode("latin-1") + "", "")
check("empty encode", lambda: "".encode("latin-1"), b"")
check("str()", lambda: str(b"\xe9", "latin-1"), "\u00e9")
check("bytes()", lambda: bytes("\u00e9", "latin-1"), b"\xe9")
check("bytearray", lambda: bytearray(b"\xe9").decode("latin-1"), "\u00e9")
check("too large", lambda: EURO.encode("latin-1"), UnicodeError)
check("replace", lambda: EURO.encode("latin-1", "replace"), b"?5")
check("ignore", lambda: EURO.encode("latin-1", "ignore"), b"5")
check("strict", lambda: EURO.encode("latin-1", "strict"), UnicodeError)
check("ascii replace", lambda: E_ACUTE.encode("ascii", "replace"), b"caf?")
check("decode replace", lambda: b"a\xe9".decode("ascii", "replace"), "a\ufffd")
check("decode ignore", lambda: b"a\xe9b".decode("utf-8", "ignore"), "ab")
for name in ("cp1252", "latin", "latin-11", "utf-16", "", "utf-8 "):
    check("unknown " + name, lambda: b"abc".decode(name), LookupError)
    check("unknown " + name, lambda: "abc".encode(name), LookupError)

print("ALL OK" if failures == 0 else "{} FAILURE(S)".format(failures))
