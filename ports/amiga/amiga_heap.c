// Memory of the Python heap: a first block, then more blocks from AmigaOS when the
// garbage collector cannot find enough room (MICROPY_GC_SPLIT_HEAP_AUTO).
//
// AmigaOS does not take memory back when a program ends, so every block is in a list,
// and amiga_heap_close() must run on every way out.

#include "py/mpconfig.h"
#include "py/misc.h"
#include "py/gc.h"
#include "amiga_heap.h"

#include <exec/memory.h>
#include <proto/exec.h>

// The heap never grows into the last free memory: AmigaOS, the other programs and the
// libraries we use (AmiSSL, bsdsocket) need some.
#define HEAP_RESERVE (512 * 1024)

// Default maximum: half of the memory free at startup, but no more than this. It stops a
// runaway script early enough.
#define HEAP_DEFAULT_MAX (64 * 1024 * 1024)

// Placed before each block. 16 bytes, to keep the GC blocks aligned.
typedef struct _heap_block_t {
    struct _heap_block_t *next;
    size_t size; // including this header
    ULONG pad[2];
} heap_block_t;

_Static_assert(sizeof(heap_block_t) == 16, "heap_block_t must be 16 bytes");

static heap_block_t *heap_blocks = NULL;
static size_t heap_total = 0;
static size_t heap_max = 0;
static bool heap_closing = false;

static void *block_alloc(size_t size, ULONG flags) {
    size += sizeof(heap_block_t);
    heap_block_t *block = AllocMem(size, flags | MEMF_CLEAR);
    if (block == NULL) {
        return NULL;
    }
    block->next = heap_blocks;
    block->size = size;
    heap_blocks = block;
    heap_total += size - sizeof(heap_block_t);
    return block + 1;
}

void *amiga_heap_open(size_t initial, size_t max) {
    if (max == 0) {
        max = MIN(AvailMem(MEMF_ANY) / 2, HEAP_DEFAULT_MAX);
    }
    heap_max = MAX(max, initial);
    return block_alloc(initial, MEMF_ANY);
}

size_t amiga_heap_max(void) {
    return heap_max;
}

void amiga_heap_closing(void) {
    heap_closing = true;
}

void amiga_heap_close(void) {
    while (heap_blocks != NULL) {
        heap_block_t *block = heap_blocks;
        heap_blocks = block->next;
        FreeMem(block, block->size);
    }
    heap_total = 0;
}

#if MICROPY_GC_SPLIT_HEAP_AUTO

// Grow in Fast memory only, if the Amiga has some: the display needs Chip memory.
static ULONG growth_flags(void) {
    return AvailMem(MEMF_FAST | MEMF_TOTAL) != 0 ? MEMF_FAST : MEMF_ANY;
}

// Called by the GC to know how much it may ask for.
size_t gc_get_max_new_split(void) {
    ULONG flags = growth_flags();
    size_t avail = AvailMem(flags);
    if (heap_closing || heap_total >= heap_max || avail <= HEAP_RESERVE) {
        return 0;
    }
    size_t size = MIN(avail - HEAP_RESERVE, AvailMem(flags | MEMF_LARGEST));
    if (size <= sizeof(heap_block_t)) {
        return 0;
    }
    size = MIN(size - sizeof(heap_block_t), heap_max - heap_total);
    return size & ~(size_t)15;
}

void *amiga_heap_alloc(size_t size) {
    return block_alloc(size, growth_flags());
}

void amiga_heap_free(void *ptr) {
    if (heap_closing) {
        // Something may still point into the heap until amiga_heap_close().
        return;
    }
    heap_block_t *block = (heap_block_t *)ptr - 1;
    for (heap_block_t **p = &heap_blocks; *p != NULL; p = &(*p)->next) {
        if (*p == block) {
            *p = block->next;
            heap_total -= block->size - sizeof(heap_block_t);
            FreeMem(block, block->size);
            return;
        }
    }
    // Not one of our blocks: freeing it would crash AmigaOS.
}

#endif // MICROPY_GC_SPLIT_HEAP_AUTO
