import random

class MemoryAllocator:
    def __init__(self, size=1000, policy="first-fit", align=False):
        self.size = size
        self.policy = policy
        self.align = align
        self.last_alloc_idx = 0  # For Next-fit
        self.blocks = [{"start": 0, "size": size, "allocated": False, "name": None, "internal_waste": 0}]

    def _adjust_size(self, req_size: int) -> tuple[int, int]:
        """Returns (aligned_size, internal_waste) if alignment is enabled."""
        if self.align:
            aligned_size = ((req_size + 7) // 8) * 8
            waste = aligned_size - req_size
            return aligned_size, waste
        return req_size, 0

    def alloc(self, name: str, req_size: int) -> bool:
        if req_size <= 0:
            print("Error: Allocation size must be greater than zero.")
            return False
        
        for b in self.blocks:
            if b["allocated"] and b["name"] == name:
                print(f"Error: Block with name '{name}' already exists.")
                return False

        alloc_size, waste = self._adjust_size(req_size)
        candidate_idx = -1

        if self.policy == "first-fit":
            for i, b in enumerate(self.blocks):
                if not b["allocated"] and b["size"] >= alloc_size:
                    candidate_idx = i
                    break
        elif self.policy == "best-fit":
            best_size = self.size + 1
            for i, b in enumerate(self.blocks):
                if not b["allocated"] and b["size"] >= alloc_size:
                    if b["size"] < best_size:
                        best_size = b["size"]
                        candidate_idx = i
        elif self.policy == "worst-fit":
            worst_size = -1
            for i, b in enumerate(self.blocks):
                if not b["allocated"] and b["size"] >= alloc_size:
                    if b["size"] > worst_size:
                        worst_size = b["size"]
                        candidate_idx = i
        elif self.policy == "next-fit":
            n = len(self.blocks)
            for step in range(n):
                i = (self.last_alloc_idx + step) % n
                b = self.blocks[i]
                if not b["allocated"] and b["size"] >= alloc_size:
                    candidate_idx = i
                    self.last_alloc_idx = i
                    break

        if candidate_idx == -1:
            print("Error: Out of memory / No suitable block found.")
            return False

        block = self.blocks[candidate_idx]
        start = block["start"]
        block_size = block["size"]

        if block_size == alloc_size:
            block["allocated"] = True
            block["name"] = name
            block["internal_waste"] = waste
        else:
            self.blocks[candidate_idx] = {
                "start": start,
                "size": alloc_size,
                "allocated": True,
                "name": name,
                "internal_waste": waste
            }
            new_free_block = {
                "start": start + alloc_size,
                "size": block_size - alloc_size,
                "allocated": False,
                "name": None,
                "internal_waste": 0
            }
            self.blocks.insert(candidate_idx + 1, new_free_block)
            if self.policy == "next-fit":
                self.last_alloc_idx = candidate_idx + 1

        print(f"{name}: {req_size} bytes (allocated {alloc_size}) at [{start}-{start + alloc_size})")
        if waste > 0:
            print(f"  (Internal waste: {waste} bytes due to 8-byte alignment)")
        return True

    def free(self, name: str) -> bool:
        target_idx = -1
        for i, b in enumerate(self.blocks):
            if b["allocated"] and b["name"] == name:
                target_idx = i
                break

        if target_idx == -1:
            print(f"Error: Unknown name '{name}' (Double free or non-existent).")
            return False

        b = self.blocks[target_idx]
        b_size = b["size"]
        b_start = b["start"]
        b["allocated"] = False
        b["name"] = None
        b["internal_waste"] = 0
        print(f"{name} freed (hole [{b_start}-{b_start + b_size}) {b_size} bytes)")

        self._coalesce()
        return True

    def _coalesce(self):
        new_blocks = []
        for b in self.blocks:
            if new_blocks and not new_blocks[-1]["allocated"] and not b["allocated"]:
                new_blocks[-1]["size"] += b["size"]
            else:
                new_blocks.append(b.copy())
        self.blocks = new_blocks
        # Reset last_alloc_idx if needed
        self.last_alloc_idx = 0

    def compaction(self):
        """Compacts memory by sliding all allocated blocks down and merging all holes into one at the end."""
        allocated_blocks = [b for b in self.blocks if b["allocated"]]
        bytes_moved = 0
        current_addr = 0

        new_blocks = []
        for b in allocated_blocks:
            if b["start"] != current_addr:
                bytes_moved += b["size"]
            b_copy = b.copy()
            b_copy["start"] = current_addr
            current_addr += b_copy["size"]
            new_blocks.append(b_copy)

        free_size = self.size - current_addr
        if free_size > 0:
            new_blocks.append({
                "start": current_addr,
                "size": free_size,
                "allocated": False,
                "name": None,
                "internal_waste": 0
            })

        self.blocks = new_blocks
        self.last_alloc_idx = 0
        print(f"Compaction complete. Total bytes moved: {bytes_moved}")

    def visualize(self):
        """Prints a bar chart where one character represents 10 bytes."""
        chars_per_block = self.size // 10
        bar = ["."] * chars_per_block
        
        for b in self.blocks:
            start_char = b["start"] // 10
            end_char = (b["start"] + b["size"]) // 10
            char_sym = '.' if not b["allocated"] else (b["name"][0].upper() if b["name"] else "X")
            for c in range(start_char, min(end_char, chars_per_block)):
                bar[c] = char_sym
                
        print("Visual Map (1 char = 10 bytes):")
        print("[" + "".join(bar) + "]")

    def stats(self):
        used_bytes = sum(b["size"] for b in self.blocks if b["allocated"])
        internal_waste_total = sum(b["internal_waste"] for b in self.blocks if b["allocated"])
        free_bytes = sum(b["size"] for b in self.blocks if not b["allocated"])
        free_blocks = [b for b in self.blocks if not b["allocated"]]
        num_holes = len(free_blocks)
        largest_hole = max((b["size"] for b in free_blocks), default=0)
        
        if free_bytes > 0:
            external_frag = (1.0 - (largest_hole / free_bytes)) * 100
        else:
            external_frag = 0.0

        print(f"pool {self.size} used {used_bytes} (waste {internal_waste_total}) free {free_bytes} holes {num_holes}")
        print(f"largest hole {largest_hole} fragmentation {external_frag:.1f}%")
        
        free_list_str = " ".join([f"[{b['start']}-{b['start'] + b['size']}]" for b in free_blocks])
        print(f"free list: {free_list_str}")

    def map(self):
        for b in self.blocks:
            status = f"ALLOCATED ('{b['name']}', waste: {b['internal_waste']}b)" if b["allocated"] else "FREE"
            print(f"[{b['start']} - {b['start'] + b['size']}] ({b['size']} bytes) -> {status}")


def workload_driver():
    """Runs a random workload simulation and compares policies."""
    print("\n--- Workload Driver Simulation ---")
    policies = ["first-fit", "best-fit", "worst-fit", "next-fit"]
    for pol in policies:
        sim = MemoryAllocator(size=1000, policy=pol)
        allocated_names = []
        random.seed(42)
        for i in range(20):
            if random.random() < 0.6 or not allocated_names:
                name = f"obj{i}"
                size = random.randint(20, 120)
                if sim.alloc(name, size):
                    allocated_names.append(name)
            else:
                if allocated_names:
                    name = random.choice(allocated_names)
                    sim.free(name)
                    allocated_names.remove(name)
        
        free_bytes = sum(b["size"] for b in sim.blocks if not b["allocated"])
        free_blocks = [b for b in sim.blocks if not b["allocated"]]
        largest = max((b["size"] for b in free_blocks), default=0)
        frag = (1.0 - (largest / free_bytes)) * 100 if free_bytes > 0 else 0.0
        print(f"Policy [{pol}] -> Final Free: {free_bytes}b, Holes: {len(free_blocks)}, External Frag: {frag:.1f}%")
    print("----------------------------------\n")


def main():
    allocator = MemoryAllocator(size=1000, policy="first-fit")
    print("PyShell OS Toy Allocator with Extensions (HW5)")
    print("Commands: alloc <name> <size>, free <name>, policy <first|best|worst|next>, align <on|off>, compact, visualize, stats, map, driver, exit")

    while True:
        try:
            line = input("alloc> ").strip()
            if not line:
                continue
            parts = line.split()
            cmd = parts[0].lower()

            if cmd == "exit":
                break
            elif cmd == "policy":
                if len(parts) != 2:
                    print("Usage: policy <first|best|worst|next>")
                    continue
                pol = parts[1].lower()
                if pol in ["first", "first-fit"]:
                    allocator.policy = "first-fit"
                elif pol in ["best", "best-fit"]:
                    allocator.policy = "best-fit"
                elif pol in ["worst", "worst-fit"]:
                    allocator.policy = "worst-fit"
                elif pol in ["next", "next-fit"]:
                    allocator.policy = "next-fit"
                print(f"policy: {allocator.policy}")
            elif cmd == "align":
                if len(parts) != 2 or parts[1].lower() not in ["on", "off"]:
                    print("Usage: align <on|off>")
                    continue
                allocator.align = (parts[1].lower() == "on")
                print(f"alignment (8-byte): {allocator.align}")
            elif cmd == "alloc":
                if len(parts) != 3:
                    print("Usage: alloc <name> <size>")
                    continue
                allocator.alloc(parts[1], int(parts[2]))
            elif cmd == "free":
                if len(parts) != 2:
                    print("Usage: free <name>")
                    continue
                allocator.free(parts[1])
            elif cmd == "compact":
                allocator.compaction()
            elif cmd == "visualize":
                allocator.visualize()
            elif cmd == "stats":
                allocator.stats()
            elif cmd == "map":
                allocator.map()
            elif cmd == "driver":
                workload_driver()
            else:
                print(f"Unknown command: {cmd}")
        except (KeyboardInterrupt, EOFError):
            break

if __name__ == "__main__":
    main()
