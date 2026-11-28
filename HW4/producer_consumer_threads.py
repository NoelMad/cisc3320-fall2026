import threading
import queue
import time
import random

# Configuration Constants
BUFFER_SIZE = 3
NUM_PRODUCERS = 2
NUM_CONSUMERS = 2
ITEMS_PER_PRODUCER = 4

q = queue.Queue(maxsize=BUFFER_SIZE)
print_lock = threading.Lock()

def producer(producer_id):
    """
    DESIGN QUESTION MAPPING:
    - Q1 (Buffer & Access): Only producers touch the buffer via thread-safe .put().
    - Q2 (Producer Wait/Wake): Blocks when the buffer is FULL. Logs waiting/resumed status.
    """
    for i in range(ITEMS_PER_PRODUCER):
        # Check if full to log the waiting message matching slide output
        if q.full():
            with print_lock:
                print(f"[producer {producer_id}] buffer full - waiting")
        
        # Blocks if buffer is FULL (Question 2)
        q.put(i) 
        
        with print_lock:
            print(f"[producer {producer_id}] produced item {i}    buffer size: {q.qsize()}")
        
        time.sleep(random.uniform(0.1, 0.2))

def consumer(consumer_id):
    """
    DESIGN QUESTION MAPPING:
    - Q1 (Buffer & Access): Only consumers touch the buffer via thread-safe .get().
    - Q3 (Consumer Wait/Wake): Blocks when the buffer is EMPTY until a producer adds an item.
    - Q4 (Clean Shutdown): Listens for the stop signal (None) to exit gracefully.
    """
    while True:
        # Blocks if buffer is EMPTY (Question 3)
        item = q.get() 
        
        # Clean shutdown stop signal received (Question 4)
        if item is None: 
            with print_lock:
                print(f"[consumer {consumer_id}] received stop signal - exiting")
            q.task_done()
            break
            
        with print_lock:
            print(f"[consumer {consumer_id}] consumed item {item}    buffer size: {q.qsize()}")
        
        time.sleep(random.uniform(0.2, 0.4))
        
        # Signals task completion, freeing up space and waking producers (Question 2)
        q.task_done()

def main():
    """
    DESIGN QUESTION MAPPING:
    - Orchestrates thread creation, execution joining, and clean shutdown signaling.
    """
    producers = []
    consumers = []

    # Start producers (1-indexed to match slide output style)
    for i in range(1, NUM_PRODUCERS + 1):
        p = threading.Thread(target=producer, args=(i,))
        producers.append(p)
        p.start()

    # Start consumers (1-indexed to match slide output style)
    for i in range(1, NUM_CONSUMERS + 1):
        c = threading.Thread(target=consumer, args=(i,))
        consumers.append(c)
        c.start()

    # Wait for all producers to finish generating items
    for p in producers:
        p.join()

    # Send shutdown stop signals to consumers (Question 4)
    for _ in range(NUM_CONSUMERS):
        q.put(None)

    # Wait for all consumers to finish processing remaining items
    for c in consumers:
        c.join()

    with print_lock:
        print(f"all producers finished, all consumers finished, {q.qsize()} items left")

if __name__ == "__main__":
    main()