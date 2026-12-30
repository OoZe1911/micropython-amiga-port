#ifndef MICROPY_INCLUDED_AMIGA_HEAP_H
#define MICROPY_INCLUDED_AMIGA_HEAP_H

#include <stdbool.h>
#include <stddef.h>

// Set the limits and allocate the first block. max == 0 selects the default maximum.
// Returns NULL if AmigaOS refuses the memory.
void *amiga_heap_open(size_t initial, size_t max);

// Largest size the heap may reach, all blocks included.
size_t amiga_heap_max(void);

// Called before the last sweep: blocks are then kept until amiga_heap_close().
void amiga_heap_closing(void);

// Give every block back to AmigaOS. Safe to call twice.
void amiga_heap_close(void);

// Used by py/gc.c to add and remove blocks.
void *amiga_heap_alloc(size_t size);
void amiga_heap_free(void *ptr);

#endif
