## Sample Scripts

A set of example scripts is provided in `ports/amiga/samples/` to demonstrate
what MicroPython on AmigaOS can do. They are designed both as ready-to-use
tools and as educational material showing how to combine the available modules.

### wget.py — HTTP/HTTPS file downloader

A minimal `wget` clone that downloads a file from an HTTP or HTTPS URL with a
text progress bar (percentage, speed, ETA). It follows redirects up to 5 levels
and uses AmiSSL transparently for HTTPS.

```
micropython samples/wget.py http://aminet.net/dev/lang/micropython.lha
micropython samples/wget.py https://micropython.org/ -O index.html
```

Demonstrates: `socket`, `ssl`, low-level HTTP/1.1 protocol, buffered stream
reading over BSD sockets. Runs fine with the default 128 KB heap for HTTP.
HTTPS uses more memory due to the TLS handshake — if you hit memory errors,
relaunch with `-m 256` or higher.

### webserver.py — Single-threaded HTTP file server

A minimal web server that serves either a directory (with a clickable HTML
index, like `ls -la` in your browser) or a single file (with sibling files
reachable via relative links). Path traversal (`..`) is rejected, directory
listings are streamed to keep memory usage low, and common MIME types are
recognized so HTML/text/images render inline while binaries trigger a download.

```
micropython -m 4096 samples/webserver.py 8080 DH0:Work/site
micropython -m 4096 samples/webserver.py 8080 DH0:doc/manual.html
```

Then open `http://<your-amiga-ip>:8080/` from any browser on the network.

Demonstrates: `socket` server-side, HTTP request parsing, streaming responses,
URL encoding/decoding, MIME type detection, AmigaOS path handling.
**A larger heap is required** (`-m 4096` recommended) because each request
allocates buffers and the GC needs headroom to keep up with concurrent
browser connections.

### launch_ibrowse.py — Drive IBrowse via ARexx

Launches IBrowse (if not already running), waits for its ARexx port to become
available, then asks it to open the Aminet MicroPython page. A small but
complete demonstration of inter-process scripting on AmigaOS.

```
micropython samples/launch_ibrowse.py Work:IBrowse/IBrowse
```

Demonstrates: the `arexx` module (`arexx.exists()`, `arexx.Port()`, `.send()`),
launching external programs with `os.system()` and `Run >NIL:`, polling
patterns. Runs fine with the default heap — no `-m` needed.

### arexx_IBrowse.py — Use an ARexx port, step by step

Non-interactive. Sends a few commands to IBrowse, which must already be running,
and prints the URL and title of the current page. Shows the ways to release a
port: `close()`, the `with` statement, and the garbage collector as a safety net.
Without IBrowse, each test is skipped.

```
micropython samples/arexx_IBrowse.py
```

Demonstrates: the `arexx` module (`arexx.exists()`, `arexx.Port()`, `.send()`
with `result=True`, `.close()`), several commands sent through one port.

### arexx_Workbench.py — Drive the Workbench via ARexx

A tour of the ARexx commands of the Workbench: create, rename and delete a
drawer in `RAM:`, open and move the window of `Work:`, invoke menus, select and
open icons, read the Workbench version and screen name, count the open windows.

```
micropython samples/arexx_Workbench.py
```

It expects volumes named `Work:` and `Workbench`: change the names in the script
to suit your system. It really acts on your Workbench, and the custom menu item
that it adds at the end ("My Arexx script") is not removed.

Demonstrates: the `arexx` module with the `WORKBENCH` port, `GETATTR` results.

### diff_view.py — Side-by-side colored diff viewer

A WinMerge-style diff viewer that displays two text files side-by-side with
ANSI color highlighting (yellow = modified, red = deleted, green = added),
line numbers on both sides, and a paginated reader. Implements the classic
LCS (Longest Common Subsequence) algorithm via dynamic programming.

```
micropython -m 4096 samples/diff_view.py file1.txt file2.txt
micropython -m 4096 samples/diff_view.py -w 132 file1.py file2.py
micropython -m 4096 samples/diff_view.py -w 160 -l 30 a.txt b.txt
```

Navigation inside the viewer: `Enter` for next page, `b`+`Enter` to go back,
`q`+`Enter` to quit. Use `-w` to set the terminal width (default 80) and
`-l` to set the number of diff rows per page (default 18).

Demonstrates: dynamic programming, ANSI escape codes on the AmigaOS shell,
text layout, interactive paging.
**A larger heap is required** (`-m 4096` strongly recommended) because the
LCS table grows as N×M where N and M are the line counts of the two files.
For files of a few hundred lines this comfortably fits; for very large files
you may need `-m 8192` or more.

### chat_claude.py — Talk to Claude from your Amiga shell

An interactive chat client for Anthropic's Claude AI, running directly in
your AmigaOS shell. Sends your messages to the Anthropic Messages API over
HTTPS (via AmiSSL and `urequests`) and displays Claude's replies with proper
word-wrapping. Maintains the conversation history across turns, and
automatically detects code blocks in Claude's responses so you can save them
as files with a single command — perfect for asking Claude to write Amiga
scripts and getting them straight onto your disk.

```
setenv ANTHROPIC_API_KEY sk-ant-...
micropython -m 512 samples/chat_claude.py
micropython -m 512 samples/chat_claude.py -m claude-sonnet-4-6
micropython -m 512 samples/chat_claude.py -k sk-ant-... -s "You are a helpful AmigaOS expert."
```

Options: `-k` to pass the API key inline (overrides the environment variable),
`-m` to choose a model (default `claude-haiku-4-5`, fastest and cheapest),
`-s` to provide a custom system prompt.

In-chat commands:
- `/quit` — exit the chat
- `/clear` — reset conversation history
- `/save <file>` — save the full conversation to a text file
- `/blocks` — list code blocks from Claude's last reply
- `/save-code <N> [filename]` — save code block N as a file (default name
  based on the language: `code1.py`, `code2.c`, etc.)
- `/tokens` — show cumulative token usage
- `/help` — list commands

You will need an Anthropic API key, which you can create for free at
[console.anthropic.com](https://console.anthropic.com/). The key starts with
`sk-ant-...` and is set via the `ANTHROPIC_API_KEY` environment variable or
the `-k` option. API usage is billed per token directly to your Anthropic
account; with the default Haiku model, casual conversation costs fractions
of a cent per exchange.

Demonstrates: `urequests` HTTPS POST with JSON payload, the Anthropic Messages
API protocol, multi-turn conversation state management, parsing fenced code
blocks, environment variable access via `os.getenv()`. A modest heap bump
(`-m 512`) is recommended because the conversation history grows with each
turn and the JSON payload is sent in full on every request.

### aminet_tools.py — Interactive Aminet browser

An Aminet client that runs straight from the AmigaOS shell. Three modes:
list today's recent uploads, browse the full 14-day recent history grouped
by date, or search the whole archive. Results are rendered as a formatted
table (name, version, path, downloads, size, date, description) with
hanging-indent wrapping tuned to the terminal width. Search mode is
interactive with pagination and direct download from the result list.

```
micropython -m 1024 samples/aminet_tools.py              ; today's recent uploads
micropython -m 1024 samples/aminet_tools.py -2           ; uploads from 2 days ago
micropython -m 1024 samples/aminet_tools.py -all         ; all 14 days, grouped
micropython -m 1024 samples/aminet_tools.py "mui"        ; search for "mui"
micropython -m 1024 samples/aminet_tools.py -- "-lha"    ; query starts with "-"
```

Options: `-N` (0..14) shows uploads from N days ago; `-all` dumps every day
Aminet keeps; `-w N` sets the display width (default 77, min 40); `-l N`
sets the screen height in lines for search pagination (default 23, min 5);
`--` ends option parsing so a query can start with `-`; `-h` shows help.

Interactive search flow: each screen fits within the `-l` budget; prompts
offer `n`/Enter (next), `p` (prev), `q` (quit), `<number>` to download the
matching package, `?` for help. Next/prev stays inside the current Aminet
page when more results fit, otherwise fetches the next/previous Aminet
page. Downloads reuse the same cached result page so the listing stays put
when you return to the prompt. Ctrl-C at any input exits cleanly.

Requires `http_util.py` in the same directory (shared with `wget.py`;
provides HTTP GET with redirect handling, streamed download-to-file with
progress bar, and `wrap_text()` used by the table renderer).

Demonstrates: `socket` HTTP/1.1 client over `http_util`, lightweight HTML
parsing without `re` (tag stripping, entity decoding, `<tr>`/`<td>`
extraction), multi-column text layout with priority-based shrinking,
paginated interactive UI built on `input()`. A larger heap is
required (`-m 1024`): the page of recent packages is about 250 KB.

### test_message.py, test_auto_request.py, test_easyrequest.py — Exercise the requesters

Three interactive test scripts, one per function of the `amiga.intuition` module.
Each case opens a real requester: click a button to go to the next one. The
result is printed in the shell.

- `test_message.py` — `message()`: one button, returns `None`
- `test_auto_request.py` — `auto_request()`: two buttons, returns `True` for the
  left one and `False` for the right one
- `test_easyrequest.py` — `easy_request()`: any number of buttons, returns the
  index of the button, from 0 at the left

```
micropython samples/test_message.py
micropython samples/test_auto_request.py
micropython samples/test_easyrequest.py
```

They also check custom button labels, accents, multi-line text, and that `%s` or
`%d` in the text is shown as is. The last case of the last two scripts is about
Ctrl-C, which Intuition does not pass on while a requester is open: click a
button to finish.

### test_asl.py — Exercise the ASL file requester

Menu-driven test harness for `amiga.asl.file_request()` covering the seven
modes of the wrapper: simple open, pattern filter (`#?.py`), save mode,
multi-select, drawers-only directory picker, an explicit Cancel probe that
asserts `None` is returned, and a Latin-1 accented title to verify the
UTF-8 → Latin-1 conversion all the way to the ASL gadget labels.

```
micropython samples/test_asl.py
```

Pick a scenario at the menu prompt; the requester pops as a real ASL
window. Returned values are printed in `repr()` form, lists are unpacked
one path per line. `q` at the menu exits. Ctrl-C at the prompt exits
cleanly; Ctrl-C while a requester has focus is *not* propagated (asl.library
does not surface `SIGBREAKF_CTRL_C` until the requester is dismissed,
same caveat as `amiga.intuition`).

Demonstrates: the `amiga.asl` module, every supported keyword argument,
cancel handling, list-valued multi-select results, path joining via
`AddPart()` on the C side.

### test_encodings.py — Check encode() and decode()

Non-interactive. Checks "utf-8", "ascii" and "latin-1", their aliases and the error
handlers.

```
micropython samples/test_encodings.py
```

### test_gc.py — Stress the garbage collector

Non-interactive. Forces very frequent collections, including during compilation,
and checks `with` / `raise` at various call depths. Prints `ALL OK` on success.
Run it with the default 128 KB heap.

```
micropython samples/test_gc.py
```

### test_heap.py — Check the growing heap

Non-interactive, takes from a few seconds to a few minutes. Fills and empties the
memory in several ways and checks that no data is lost. Prints `ALL OK` on success.
Run it without `-m`, so that the heap has to grow.

```
micropython samples/test_heap.py
```

### test_pow.py — Check the accuracy of float powers

Non-interactive. Checks `x ** 0.5`, `math.pow()`, integer powers, decimal
literals and `round(x, n)` against exact values. Prints `ALL OK` on success.

```
micropython samples/test_pow.py
```

### test_ssl.py — Check the verification of TLS certificates

Non-interactive, needs a network connection and AmiSSL 6. Connects to valid sites and
to badssl.com, whose certificates are deliberately invalid, and checks that the latter
are refused.

```
micropython -m 1024 samples/test_ssl.py
```

### test_ticks.py — Check the high-resolution clock

Non-interactive, takes about two seconds. Checks that `time.ticks_ms()` and
`time.ticks_us()` advance, agree with `time.sleep_ms()` and with each other.

```
micropython samples/test_ticks.py
```

### test_smtplib_offline.py — Exercise the email package locally

Standalone smoke test for the frozen `email` package — no network, no
SMTP. Builds a representative `MIMEMultipart` with a UTF-8 `MIMEText`
body (accents) and a binary `MIMEApplication` attachment (full byte
range `0x00–0xFF`), serializes it via `as_string()`, and asserts the
expected structure: `MIME-Version: 1.0`, outer `multipart/mixed`
boundary, RFC 2047 encoded Subject, `Content-Transfer-Encoding: base64`
on the binary part, both boundary openers and the closing
`--boundary--`, `walk()` yielding the right part tree, and the
`text/plain` ASCII-vs-UTF-8 encoding selection.

```
micropython samples/test_smtplib_offline.py
```

Demonstrates: `email.utils`, `email.header.Header` (RFC 2047 encoded
words), `email.message.Message` mapping interface, `MIMEText` /
`MIMEMultipart` / `MIMEApplication` composition, `as_string()`
serialization with CRLF line endings. Default 128 KB heap is plenty.

### test_smtplib_online.py — Send a real email over SMTP

Network test that actually delivers a message through `smtp.gmail.com`
(or any other server you point it at). Two scenarios:

- **A** — `smtplib.SMTP(host, 587)` with explicit `ehlo()` /
  `starttls()` / `login()` / `send_message()` (STARTTLS upgrade)
- **B** — `smtplib.SMTP_SSL(host, 465)` with implicit TLS from the
  first byte

```
micropython -m 1024 samples/test_smtplib_online.py A      ; STARTTLS:587
micropython -m 1024 samples/test_smtplib_online.py B      ; SMTP_SSL:465
micropython -m 1024 samples/test_smtplib_online.py BOTH   ; both
```

Credentials are read from `mail_credentials.txt` in the current
directory (gitignored — do NOT commit) with three lines:

```
user=monadresse@gmail.com
pass=xxxxxxxxxxxxxxxx
to=destinataire@example.com
```

…or from `MAIL_USER` / `MAIL_PASS` / `MAIL_TO` environment variables.
For Gmail you need an **app password** (16 chars), generated at
Google Account → Security → App passwords; the regular account
password is rejected.

The script enables `set_debuglevel(1)` so the full SMTP exchange
(EHLO → STARTTLS → EHLO → AUTH PLAIN → MAIL FROM / RCPT TO → DATA →
QUIT) is printed line by line. The composed message has an UTF-8
body with French accents and a `€` symbol (outside Latin-1) to
verify the full Unicode range survives the pipeline, plus a small
binary attachment to exercise base64 encoding end-to-end.

**A larger heap is required** (`-m 1024` minimum) for the TLS
handshake. If you hit `MemoryError` during handshake, bump to
`-m 2048`. The body itself is small and does not need extra heap.

Demonstrates: `smtplib` (both STARTTLS and SMTP_SSL paths),
`AUTH PLAIN`, ESMTP capability parsing, EHLO refresh after STARTTLS
(Gmail only advertises `AUTH …` after TLS is established), the full
`email` composition chain producing a multipart UTF-8 message with
PJ that lands in any IMAP/Gmail client correctly.