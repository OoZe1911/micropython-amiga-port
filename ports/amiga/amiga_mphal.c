#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <proto/dos.h>
#include <proto/exec.h>
#include <proto/locale.h>
#include <dos/dos.h>
#include <devices/timer.h>
#include <stabs.h>

// timer.device is only used for ReadEClock(), so no message port is needed.
static struct timerequest timer_req;
static int timer_state = 0; // 0 = not tried yet, 1 = open, -1 = not available
#define TIMER_BASE_NAME timer_req.tr_node.io_Device
#include <inline/timer.h>

// usleep() is provided by libnix but not declared under -std=c99
extern int usleep(unsigned long);

#include "py/mpconfig.h"
#include "py/mphal.h"
#include "py/runtime.h"

// CSI translation state: AmigaOS sends CSI (155) + letter for cursor keys,
// but MicroPython readline expects ESC (27) + '[' (91) + letter.
static int csi_pending = 0;

// Read a single character from stdin (raw mode).
// Translates AmigaOS CSI sequences to ANSI escape sequences.
int mp_hal_stdin_rx_chr(void) {
    // If we have a pending '[' from a CSI translation, return it now
    if (csi_pending) {
        csi_pending = 0;
        return '[';
    }

    unsigned char c;
    LONG n = Read(Input(), &c, 1);
    if (n <= 0) {
        return 0;
    }

    // In raw mode, AmigaOS sends CR (13) for Enter.
    // readline.c expects CR, so do NOT convert to LF here.

    // AmigaOS CSI (155) → translate to ESC (27), queue '[' for next call
    if (c == 155) {
        csi_pending = 1;
        return 27;
    }

    return c;
}

// Write a string to stdout, converting UTF-8 to Latin-1 for the AmigaOS terminal.
// Fast path: pure ASCII is written directly without copying.
mp_uint_t mp_hal_stdout_tx_strn(const char *str, mp_uint_t len) {
    // Fast path: check for non-ASCII bytes
    int needs_conversion = 0;
    for (mp_uint_t i = 0; i < len; i++) {
        if ((unsigned char)str[i] > 0x7F) {
            needs_conversion = 1;
            break;
        }
    }
    if (!needs_conversion) {
        return (mp_uint_t)Write(Output(), (APTR)str, len);
    }
    // Convert UTF-8 to Latin-1, flushing in chunks
    char buf[256];
    mp_uint_t total = 0;
    mp_uint_t j = 0;
    for (mp_uint_t i = 0; i < len; i++) {
        unsigned char c = (unsigned char)str[i];
        if (c < 0x80) {
            buf[j++] = c;
        } else if ((c & 0xE0) == 0xC0 && i + 1 < len
                   && ((unsigned char)str[i + 1] & 0xC0) == 0x80) {
            unsigned int cp = ((c & 0x1F) << 6) | ((unsigned char)str[i + 1] & 0x3F);
            buf[j++] = (cp <= 0xFF) ? (char)cp : '?';
            i++;
        } else if ((c & 0xF0) == 0xE0 && i + 2 < len) {
            buf[j++] = '?';
            i += 2;
        } else if ((c & 0xF8) == 0xF0 && i + 3 < len) {
            buf[j++] = '?';
            i += 3;
        } else {
            buf[j++] = c;
        }
        if (j >= sizeof(buf) - 4) {
            total += (mp_uint_t)Write(Output(), (APTR)buf, j);
            j = 0;
        }
    }
    if (j > 0) {
        total += (mp_uint_t)Write(Output(), (APTR)buf, j);
    }
    return total;
}

// Convert a UTF-8 C string to Latin-1 for passing to AmigaOS.
// Returns s directly if pure ASCII (fast path, no copy).
const char *amiga_utf8_to_latin1(const char *s, char *buf, size_t bufsize) {
    const char *p = s;
    while (*p) {
        if ((unsigned char)*p > 0x7F) goto convert;
        p++;
    }
    return s;
convert:;
    size_t j = 0;
    for (size_t i = 0; s[i] && j < bufsize - 1; i++) {
        unsigned char c = (unsigned char)s[i];
        if (c < 0x80) {
            buf[j++] = c;
        } else if ((c & 0xE0) == 0xC0 && s[i + 1]
                   && ((unsigned char)s[i + 1] & 0xC0) == 0x80) {
            unsigned int cp = ((c & 0x1F) << 6) | ((unsigned char)s[i + 1] & 0x3F);
            buf[j++] = (cp <= 0xFF) ? (char)cp : '?';
            i++;
        } else if ((c & 0xF0) == 0xE0 && s[i + 1] && s[i + 2]) {
            buf[j++] = '?';
            i += 2;
        } else if ((c & 0xF8) == 0xF0 && s[i + 1] && s[i + 2] && s[i + 3]) {
            buf[j++] = '?';
            i += 3;
        } else {
            buf[j++] = c;
        }
    }
    buf[j] = '\0';
    return buf;
}

// Switch console to raw mode (character-by-character, no buffering)
void mp_hal_stdio_mode_raw(void) {
    SetMode(Input(), 1);  // MODE_RAW
}

// Restore console to cooked mode (line-buffered)
void mp_hal_stdio_mode_orig(void) {
    SetMode(Input(), 0);  // MODE_CON
}

// Timezone offset in seconds (local = utc + offset).
// Uses AmigaOS locale.library: loc_GMTOffset is in minutes, negative = east.
int32_t mp_hal_timezone_offset_s(void) {
    struct Locale *locale = OpenLocale(NULL);
    if (locale) {
        int32_t offset = -(locale->loc_GMTOffset) * 60;
        CloseLocale(locale);
        return offset;
    }
    return 0;
}

// Check for Ctrl-C (SIGBREAKF_CTRL_C) and raise KeyboardInterrupt.
// Called periodically from the VM bytecode loop via MICROPY_VM_HOOK_POLL.
void mp_amiga_check_signals(void) {
    ULONG signals = SetSignal(0, SIGBREAKF_CTRL_C);
    if (signals & SIGBREAKF_CTRL_C) {
        mp_sched_keyboard_interrupt();
    }
}

void mp_amiga_raise_if_break(void) {
    if (SetSignal(0, SIGBREAKF_CTRL_C) & SIGBREAKF_CTRL_C) {
        mp_raise_type(&mp_type_KeyboardInterrupt);
    }
}

// Interruptible delay using AmigaOS Delay() (1 tick = 20ms).
// Sleeps in 100ms chunks, checking Ctrl-C between each.
// KeyboardInterrupt is raised at once: if it were only scheduled, it would be lost when
// the sleep is the last statement, or missed by a try/except around it.
void mp_hal_delay_ms(mp_uint_t ms) {
    while (ms > 0) {
        mp_uint_t chunk = (ms > 100) ? 100 : ms;
        LONG ticks = (chunk + 19) / 20;
        if (ticks > 0) {
            Delay(ticks);
        }
        ms -= chunk;
        mp_amiga_raise_if_break();
    }
}

// Microsecond delay, also checking Ctrl-C every 100 ms.
void mp_hal_delay_us(mp_uint_t us) {
    while (us > 100000) {
        usleep(100000);
        us -= 100000;
        mp_amiga_raise_if_break();
    }
    usleep(us);
}

// Close timer.device. Registered in libnix's exit list, which runs whatever the way
// out: end of script, exception, Ctrl-C, _exit(), exit(), abort(), crash handlers.
// Not static: the exit list refers to it by symbol name.
void amiga_timer_close(void) {
    if (timer_state == 1) {
        CloseDevice((struct IORequest *)&timer_req);
    }
    timer_state = -1;
}
#define asm __asm__ // ADD2EXIT() uses asm, which is not a keyword with -std=c99
ADD2EXIT(amiga_timer_close, -20);
#undef asm

// Read the E-Clock (about 700 kHz, 1.4 us per tick) and return its frequency.
// timer.device is opened on first use. Without it, use DateStamp() (50 Hz).
static uint32_t read_clock(uint64_t *count) {
    if (timer_state == 0) {
        BYTE err = OpenDevice((CONST_STRPTR)"timer.device", UNIT_ECLOCK,
            (struct IORequest *)&timer_req, 0);
        timer_state = (err == 0) ? 1 : -1;
    }
    if (timer_state == 1) {
        struct EClockVal ev;
        uint32_t freq = ReadEClock(&ev);
        *count = ((uint64_t)ev.ev_hi << 32) | ev.ev_lo;
        return freq;
    }
    struct DateStamp ds;
    DateStamp(&ds);
    *count = ((uint64_t)ds.ds_Days * 1440 + ds.ds_Minute) * 3000 + ds.ds_Tick;
    return TICKS_PER_SECOND;
}

// Convert to units per second. Splitting whole seconds avoids a 64-bit overflow. The
// result wraps at 2**32, which time.ticks_diff() handles.
static mp_uint_t read_ticks(uint32_t units) {
    uint64_t count;
    uint32_t freq = read_clock(&count);
    uint32_t secs = count / freq;
    uint32_t rem = count - (uint64_t)secs * freq;
    return secs * units + (uint32_t)((uint64_t)rem * units / freq);
}

mp_uint_t mp_hal_ticks_ms(void) {
    return read_ticks(1000);
}

mp_uint_t mp_hal_ticks_us(void) {
    return read_ticks(1000000);
}

// Raw clock value, at the E-Clock frequency.
mp_uint_t mp_hal_ticks_cpu(void) {
    uint64_t count;
    read_clock(&count);
    return (mp_uint_t)count;
}
