# Patches for upstream MicroPython files

These patches modify files outside `ports/amiga/` and must be reapplied
after any rebase on upstream MicroPython.

## mpstate_alignment.patch

Adds a `uint16_t _gc_lock_pad` field after `gc_lock_depth` in
`mp_state_thread_t` (file `py/mpstate.h`).

### Why this patch is needed

On m68k (and any architecture using `MICROPY_OBJ_REPR_A` without
`MICROPY_STACK_CHECK`), the struct layout of `mp_state_thread_t` is:

    char *stack_top;        // offset 0, 4 bytes
    uint16_t gc_lock_depth; // offset 4, 2 bytes
    // ROOT POINTER SECTION starts here at offset 6

Offset 6 is not aligned to 4 bytes. This causes two critical bugs:

1. **GC root scan corruption**: `gc_collect_start()` scans root pointers
   as an array of `void *` (4-byte aligned). Starting at offset 6 means
   every pointer is read from a 2-byte-shifted position, producing
   garbage values that mark random heap blocks as live or miss real
   pointers. This triggers the `gc.c:952` assertion in `gc_free()` and
   can silently corrupt the heap.

2. **sys.argv misidentified as qstr**: `mp_sys_argv_obj` (an inline
   `mp_obj_list_t` in `MP_STATE_VM`) ends up at an address where
   bits 1:0 != 0. In `MICROPY_OBJ_REPR_A`, the tag bits classify it
   as a qstr instead of an object pointer, so `sys.argv` returns
   `True`, `None`, or crashes.

The 2-byte pad after `gc_lock_depth` pushes the root pointer section
to offset 8 (aligned to 4), fixing both issues.

### How to apply

```sh
cd ../..   # from ports/amiga/ to repo root
git apply ports/amiga/patches/mpstate_alignment.patch
```

### When to reapply

After any `git rebase`, `git merge`, or `git pull` that updates
upstream MicroPython, check if `py/mpstate.h` was modified and
reapply if the patch was lost.

## gc_scan_halfwords.patch

Adds the `MICROPY_GC_SCAN_HALFWORDS` option (`py/mpconfig.h`, off by default) and
uses it in `gc_collect_root()` and `gc_mark_subtree()` (`py/gc.c`). It is enabled in
`ports/amiga/mpconfigport.h`.

### Why this patch is needed

GCC aligns pointers to 2 bytes on m68k, in stack frames and in structs
(`mp_emit_common_t`, `scope_t`, `mp_lexer_t`...). The GC only looked at 4-byte
offsets, missed those pointers and freed blocks still in use.

### How to apply

```sh
cd ../..   # from ports/amiga/ to repo root
git apply ports/amiga/patches/gc_scan_halfwords.patch
```

## gc_split_heap.patch

Two fixes in `py/gc.c` for `MICROPY_GC_SPLIT_HEAP_AUTO`, the option behind the growing
heap. Both problems are in the official MicroPython 1.29.

### Why this patch is needed

1. After a collection, an area was given back to the system if its last used block was
   number 0. This is also the case when block 0 is the only one in use: a live object was
   freed, and AmigaOS could give its memory to another program.
2. The size of a new area did not count the table of the weak references: a large object
   could raise `MemoryError` with plenty of free memory.

Test: `samples/test_heap.py`.

### How to apply

After `gc_scan_halfwords.patch`:

```sh
cd ../..   # from ports/amiga/ to repo root
git apply ports/amiga/patches/gc_split_heap.patch
```

## str_encodings.patch

Adds the `MICROPY_PY_BUILTINS_STR_LATIN1` option (`py/mpconfig.h`, off by default), used
in `py/objstr.c` and `py/unicode.h`, and enabled in `ports/amiga/mpconfigport.h`.

### Why this patch is needed

Since 1.29, MicroPython raises `LookupError` for any encoding other than "utf-8", "utf8"
and "ascii". Latin-1 is the native character set of AmigaOS, and many scripts write
"UTF-8". The patch adds Latin-1 and its aliases, ignores the case, and supports the
"replace" and "ignore" error handlers in `str.encode()`.

### How to apply

```sh
cd ../..   # from ports/amiga/ to repo root
git apply ports/amiga/patches/str_encodings.patch
```

## patch_iter_buf_heap.py

Python script that patches 7 files in `py/` to force heap allocation for
iterator buffers instead of using the C stack.

### Why this patch is needed

On m68k, `mp_obj_iter_buf_t` allocated on the C stack can be misaligned,
causing the VM to fail to recognize the iterator object. This manifests as
`TypeError: 'X' object isn't an iterator` on `for` loops, `in` operator,
`all()`, `any()`, `sum()`, `min()`, `max()`, sequence unpacking, and
`str.join()`.

The fix passes `NULL` instead of `&iter_buf` to `mp_getiter()`, which
forces MicroPython to allocate the iterator on the GC heap (always
properly aligned) instead of the C stack.

### Files patched

- `py/vm.c` — `MP_BC_GET_ITER_STACK` opcode
- `py/runtime.c` — `in` operator, star args unpacking, sequence unpacking
- `py/modbuiltins.c` — `all()`, `any()`, `min()`/`max()`, `sum()`
- `py/objdeque.c` — `deque.extend()`
- `py/objdict.c` — dict view printing
- `py/objset.c` — `set.isdisjoint()`, `set.issubset()`
- `py/objstr.c` — `bytes()` constructor

### How to apply

```sh
cd ../..   # from ports/amiga/ to repo root
python3 ports/amiga/patches/patch_iter_buf_heap.py
```

### When to reapply

After any `git rebase`, `git merge`, or `git pull` that updates upstream
MicroPython. The script is idempotent — safe to run multiple times.

## patch_vfs_posix_latin1.py

Python script that adds `MICROPY_VFS_POSIX_CONVERT_PATH` hooks in the VFS
POSIX layer for Latin-1 filename conversion on AmigaOS.

### Why this patch is needed

AmigaOS uses Latin-1 (ISO-8859-1) for filenames, but MicroPython stores
strings internally as UTF-8. Without conversion, `open()` and `import` fail
on filenames containing non-ASCII characters (é, ñ, ü, etc.) because
the VFS POSIX layer passes raw UTF-8 bytes to libnix which passes them to
AmigaOS, which doesn't understand multi-byte UTF-8 sequences.

### Files patched

- `extmod/vfs_posix_file.c` — hook before `open()` call in `mp_vfs_posix_file_open()`
- `extmod/vfs_posix.c` — hook in `vfs_posix_get_path_str()` (stat, rename, mkdir, etc.)
  and `mp_vfs_posix_import_stat()` (import resolution)

The hooks are `#ifdef MICROPY_VFS_POSIX_CONVERT_PATH` guarded, so they have
zero impact on ports that don't define the macro.

### How to apply

```sh
cd ../..   # from ports/amiga/ to repo root
python3 ports/amiga/patches/patch_vfs_posix_latin1.py
```

### When to reapply

After any `git rebase`, `git merge`, or `git pull` that updates upstream
MicroPython. The script is idempotent — safe to run multiple times.
