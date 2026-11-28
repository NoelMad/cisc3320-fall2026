import multiprocessing
import time
import random

# Configuration Constants (Matching your testing checklist: small buffer & multiple workers)
BUFFER_SIZE = 2
NUM_PRODUCERS = 3
NUM_CONSUMERS = 3
ITEMS_PER_PRODUCER = 4

def producer(producer_id, q, items_per_producer):
    """
    DESIGN QUESTION MAPPING:
    - Q1 (Buffer & Access): Only producer processes touch the buffer via process-safe q.put().
    - Q2 (Producer Wait/Wake): Blocks when the shared buffer is FULL.
    """
    for i in range(items_per_producer):
        if q.full():
            print(f"[producer {producer_id}] buffer full - waiting")
        
        # Blocks if buffer is FULL (Question 2)
        q.put(i)
        print(f"[producer {producer_id}] produced item {i}    buffer size: {q.qsize()}")
        
        time.sleep(random.uniform(0.1, 0.2))

def consumer(consumer_id, q, num_sentinels_expected):
    """
    DESIGN QUESTION MAPPING:
    - Q1 (Buffer & Access): Only consumer processes touch the buffer via process-safe q.get().
    - Q3 (Consumer Wait/Wake): Blocks when the buffer is EMPTY until a producer adds an item.
    - Q4 (Clean Shutdown): Tracks incoming stop signals (None) to exit cleanly without hanging.
    """
    sentinels_received = 0
    while True:
        # Blocks if buffer is EMPTY (Question 3)
        item = q.get()
        
        # Clean shutdown stop signal received (Question 4)
        if item is None:
            sentinels_received += 1
            if sentinels_received >= num_sentinels_expected:
                print(f"[consumer {consumer_id}] received stop signal - exiting")
                break
            continue
            
        print(f"[consumer {consumer_id}] consumed item {item}    buffer size: {q.qsize()}")
        time.sleep(random.uniform(0.2, 0.4))

def main():
    """
    DESIGN QUESTION MAPPING:
    - Orchestrates process creation, execution joining, and clean sentinel broadcasting 
      to ensure no orphaned processes remain (matching the debugging checklist).
    """
    # Using Manager Queue for cross-process safety and bounded capacity
    manager = multiprocessing.Manager()
    q = manager.Queue(maxsize=BUFFER_SIZE)

    producers = []
    consumers = []

    # Start producer processes (1-indexed)
    for i in range(1, NUM_PRODUCERS + 1):
        p = multiprocessing.Process(target=producer, args=(i, q, ITEMS_PER_PRODUCER))
        producers.append(p)
        p.start()

    # Start consumer processes (1-indexed)
    for i in range(1, NUM_CONSUMERS + 1):
        c = multiprocessing.Process(target=consumer, args=(i, q, NUM_PRODUCERS))
        consumers.append(c)
        c.start()

    # Wait for all producers to finish generating items
    for p in producers:
        p.join()

    # Send shutdown stop signals (one set of pills from each producer to each consumer) (Question 4)
    for _ in range(NUM_PRODUCERS):
        for _ in range(NUM_CONSUMERS):
            q.put(None)

    # Wait for all consumers to finish processing remaining items
    for c in consumers:
        c.join()

    print(f"all producers finished, all consumers finished, {q.qsize()} items left")

if __name__ == "__main__":
    # Required start method for cross-platform process safety on macOS/Linux
    multiprocessing.set_start_method("spawn", force=True)
    main()