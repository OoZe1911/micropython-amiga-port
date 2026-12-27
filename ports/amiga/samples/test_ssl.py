# Test of the certificate verification done by the ssl module (modssl.c).
#
# Needs a network connection, AmiSSL 6.1 or later and a correct Amiga clock:
#     micropython -m 1024 samples/test_ssl.py
#
# badssl.com provides sites with deliberately invalid certificates.

import socket
import ssl

failures = 0


def connect(host, **kw):
    s = socket.socket()
    try:
        s.connect(socket.getaddrinfo(host, 443)[0][-1])
        ssl.wrap_socket(s, **kw).close()
        return None
    except (OSError, ValueError) as e:
        s.close()
        return e


def check(label, host, accepted, reason="", **kw):
    global failures
    err = connect(host, **kw)
    ok = (err is None) if accepted else (err is not None and reason in str(err))
    print("{}: {} ({})".format(label, "ok" if ok else "FAIL", "accepted" if err is None else err))
    failures += not ok


BAD = ".badssl.com"
check("valid certificate", "example.com", True, server_hostname="example.com")
check("numeric address", "1.1.1.1", True, server_hostname="1.1.1.1")
check("expired", "expired" + BAD, False, "expired", server_hostname="expired" + BAD)
check("wrong name", "wrong.host" + BAD, False, "hostname mismatch", server_hostname="wrong.host" + BAD)
check("self-signed", "self-signed" + BAD, False, "self-signed", server_hostname="self-signed" + BAD)
check("unknown authority", "untrusted-root" + BAD, False, "self-signed", server_hostname="untrusted-root" + BAD)
check("no name given", "example.com", False, "server_hostname")
check("CERT_NONE", "self-signed" + BAD, True, server_hostname="self-signed" + BAD, cert_reqs=ssl.CERT_NONE)

print("ALL OK" if failures == 0 else "{} FAILURE(S)".format(failures))
