# Memory Allocator Simulator (HW5)

This repository contains a Python implementation of a fixed-size heap memory allocator simulator for **CISC 3320 (Operating Systems)**.

---

## Design Questions & Answers

### 1. Representation
* **How will you store blocks?** 
  We store memory blocks as an ordered list of dictionaries (`self.blocks`), where each entry tracks its start address, size, allocation status (`allocated`), and block identifier name (`name`).
* **What does each entry hold?**
  * `start` (int): Starting memory address.
  * `size` (int): Size of the block in bytes.
  * `allocated` (bool): `True` if occupied, `False` if it is a free hole.
  * `name` (str or None): Identifier tag assigned when allocated.

### 2. Search
* **How does each policy scan?**
  * **First-Fit**: Iterates sequentially through the block list from the beginning and selects the first free block whose size is $\ge$ requested size.
  * **Best-Fit**: Scans all free holes in the memory pool and selects the smallest free block that can satisfy the request.
  * **Worst-Fit**: Scans all free holes and picks the largest available free block.
* **Tie-break rule**: In the event of equal-sized holes, the allocator selects the lowest memory address (first encountered in the list scan).

### 3. Coalescing
* **On free, how do you find the neighbors?**
  Because our memory blocks are maintained in contiguous address order within the list, adjacent neighbors are directly adjacent in the list.
* **What if the freed block touches both a hole before it and one after it?**
  Our `_coalesce()` pass iterates through the list and merges any contiguous sequence of free holes into a single larger free hole, seamlessly handling left, right, or dual-sided adjacent coalescing.

### 4. Edge Cases
* **A hole that is exactly the right size (no remainder)?**
  Marks the block as allocated directly without inserting any zero-size free blocks.
* **A zero-byte or oversized request?**
  * Zero/negative sizes are rejected with an error.
  * Requests exceeding available free memory trigger an `Out of Memory` error.
* **Freeing a name twice?**
  Scans for the name; if not found among allocated blocks, it flags a double-free / unknown name error.

### 5. Invariant
* **What should always be true?**
  1. Blocks never overlap in address space.
  2. The sum of all block sizes (allocated + free) always equals the total memory pool size (`1000` bytes).
  3. Contiguous free holes are never adjacent without being coalesced.

---

## Commands Supported
* `policy <first|best|worst>` — Set placement policy.
* `alloc <name> <size>` — Allocate a named block of specified bytes.
* `free <name>` — Free an allocated block and coalesce neighbors.
* `stats` — Report pool size, used/free bytes, number of holes, largest hole, and external fragmentation.
* `map` — Print a detailed layout of all memory blocks.
* `exit` — Quit the simulator.