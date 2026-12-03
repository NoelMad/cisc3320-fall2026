import sys
import argparse
import copy

class Process:
    def __init__(self, pid, arrival_time, burst_time, priority=0):
        self.pid = pid
        self.arrival_time = arrival_time
        self.burst_time = burst_time
        self.priority = priority
        self.remaining_time = burst_time
        self.start_time = -1
        self.completion_time = 0
        self.waiting_time = 0
        self.turnaround_time = 0
        self.response_time = -1

    def clone(self):
        return Process(self.pid, self.arrival_time, self.burst_time, self.priority)

def calculate_metrics(processes):
    total_waiting = 0
    total_turnaround = 0
    total_response = 0
    n = len(processes)

    for p in processes:
        p.turnaround_time = p.completion_time - p.arrival_time
        p.waiting_time = p.turnaround_time - p.burst_time
        total_waiting += p.waiting_time
        total_turnaround += p.turnaround_time
        total_response += p.response_time if p.response_time != -1 else p.waiting_time

    return {
        "avg_waiting": total_waiting / n if n > 0 else 0,
        "avg_turnaround": total_turnaround / n if n > 0 else 0,
        "avg_response": total_response / n if n > 0 else 0
    }

def run_fcfs(procs):
    procs = sorted(procs, key=lambda x: (x.arrival_time, x.pid))
    time = 0
    for p in procs:
        if time < p.arrival_time:
            time = p.arrival_time
        if p.start_time == -1:
            p.response_time = time - p.arrival_time
            p.start_time = time
        time += p.burst_time
        p.completion_time = time
    return procs

def run_sjf(procs):
    """Preemptive SJF (Shortest Remaining Time First - SRTF)"""
    time = 0
    completed = 0
    n = len(procs)
    active_procs = [p.clone() for p in procs]
    
    while completed < n:
        # Find all arrived, uncompleted processes
        ready = [p for p in active_procs if p.arrival_time <= time and p.completion_time == 0]
        
        if ready:
            # Pick process with shortest remaining time (tie-break by arrival time, then PID)
            ready.sort(key=lambda x: (x.remaining_time, x.arrival_time, x.pid))
            p = ready[0]
            
            if p.start_time == -1:
                p.response_time = time - p.arrival_time
                p.start_time = time
            
            p.remaining_time -= 1
            time += 1
            
            if p.remaining_time == 0:
                p.completion_time = time
                completed += 1
        else:
            time += 1
            
    return active_procs

def run_round_robin(procs, quantum=2):
    time = 0
    queue = []
    completed = 0
    n = len(procs)
    procs_sorted = sorted(procs, key=lambda x: (x.arrival_time, x.pid))
    idx = 0
    
    while completed < n:
        while idx < n and procs_sorted[idx].arrival_time <= time:
            queue.append(procs_sorted[idx])
            idx += 1
            
        if queue:
            p = queue.pop(0)
            if p.start_time == -1:
                p.response_time = time - p.arrival_time
                p.start_time = time
            
            exec_time = min(quantum, p.remaining_time)
            p.remaining_time -= exec_time
            time += exec_time
            
            while idx < n and procs_sorted[idx].arrival_time <= time:
                queue.append(procs_sorted[idx])
                idx += 1
                
            if p.remaining_time > 0:
                queue.append(p)
            else:
                p.completion_time = time
                completed += 1
        else:
            time = procs_sorted[idx].arrival_time
    return procs

def run_priority(procs):
    """Non-preemptive Priority Scheduling"""
    time = 0
    completed = 0
    n = len(procs)
    ready_queue = []
    
    while completed < n:
        for p in procs:
            if p.arrival_time <= time and p not in ready_queue and p.completion_time == 0:
                ready_queue.append(p)
        
        if ready_queue:
            ready_queue.sort(key=lambda x: (x.priority, x.arrival_time, x.pid))
            p = ready_queue.pop(0)
            if p.start_time == -1:
                p.response_time = time - p.arrival_time
                p.start_time = time
            time += p.burst_time
            p.completion_time = time
            completed += 1
        else:
            time += 1
    return procs

def run_mlfq(procs):
    """
    True Multi-Level Feedback Queue (MLFQ) Simulation:
    - Queue 0: Quantum = 4 (Highest priority)
    - Queue 1: Quantum = 8 (Medium priority)
    - Queue 2: FCFS (Lowest priority)
    """
    time = 0
    completed = 0
    n = len(procs)
    active_procs = [p.clone() for p in procs]
    
    q0 = []
    q1 = []
    q2 = []
    
    # Track which processes have arrived
    arrived_pids = set()
    
    print(f"\nTime\tPID\tQueue\tAction")
    print("-" * 50)

    while completed < n:
        # Check for newly arriving processes and add to Q0
        newly_arrived = sorted([p for p in active_procs if p.arrival_time <= time and p.pid not in arrived_pids and p.completion_time == 0], key=lambda x: (x.arrival_time, x.pid))
        for p in newly_arrived:
            q0.append(p)
            arrived_pids.add(p.pid)

        # Select from highest non-empty queue
        current_queue_name = ""
        q_target = None
        quantum = 0
        
        if q0:
            q_target = q0
            current_queue_name = "Q0"
            quantum = 4
        elif q1:
            q_target = q1
            current_queue_name = "Q1"
            quantum = 8
        elif q2:
            q_target = q2
            current_queue_name = "Q2"
            quantum = float('inf') # FCFS
        else:
            time += 1
            continue

        p = q_target.pop(0)
        
        if p.start_time == -1:
            p.response_time = time - p.arrival_time
            p.start_time = time

        exec_time = min(quantum, p.remaining_time)
        print(f"{time}\t{p.pid}\t{current_queue_name}\tRuns for {exec_time} units")
        
        p.remaining_time -= exec_time
        time += exec_time

        # Check for any arrivals during execution window
        newly_arrived_mid = sorted([proc for proc in active_procs if proc.arrival_time <= time and proc.pid not in arrived_pids and proc.completion_time == 0], key=lambda x: (x.arrival_time, x.pid))
        for proc in newly_arrived_mid:
            q0.append(proc)
            arrived_pids.add(proc.pid)

        if p.remaining_time == 0:
            p.completion_time = time
            completed += 1
            print(f"{time}\t{p.pid}\t{current_queue_name}\tFinishes at t={time}")
        else:
            # Demote to lower queue if quantum expired
            if current_queue_name == "Q0":
                q1.append(p)
                print(f"{time}\t{p.pid}\tQ0\tDemoted to Q1")
            elif current_queue_name == "Q1":
                q2.append(p)
                print(f"{time}\t{p.pid}\tQ1\tDemoted to Q2 (FCFS)")
            else:
                q2.append(p)

    return active_procs

def load_workload(filename):
    procs = [
        Process("P1", 0, 6, 1),
        Process("P2", 0, 2, 3),
        Process("P3", 0, 8, 2),
        Process("P4", 0, 3, 3)
    ]
    try:
        with open(filename, 'r') as f:
            lines = f.readlines()
            loaded = []
            for line in lines[1:]:
                parts = line.strip().split(',')
                if len(parts) >= 3 and parts[0].strip():
                    loaded.append(Process(
                        parts[0].strip(),
                        int(parts[1].strip()),
                        int(parts[2].strip()),
                        int(parts[3].strip()) if len(parts) > 3 and parts[3].strip() else 0
                    ))
            if loaded:
                procs = loaded
    except FileNotFoundError:
        pass
    return procs

def main():
    parser = argparse.ArgumentParser(description="CPU Scheduler Simulator")
    parser.add_argument("--workload", type=str, default="sample.csv", help="Path to workload CSV file")
    parser.add_argument("--algo", type=str, default="fcfs", help="Scheduling algorithm (fcfs, sjf, rr, priority, mlfq)")
    parser.add_argument("--compare", action="store_true", help="Compare all algorithms side-by-side")
    args = parser.parse_args()

    base_procs = load_workload(args.workload)

    if args.compare:
        print(f"\nAlgorithm\tAvg Waiting\tAvg Turnaround\tAvg Response")
        print("-" * 55)
        
        algos = {
            "FCFS": run_fcfs,
            "SJF (SRTF)": run_sjf,
            "Round Robin": run_round_robin,
            "Priority": run_priority,
            "MLFQ": run_mlfq
        }
        
        for name, func in algos.items():
            p_copy = [p.clone() for p in base_procs]
            res = func(p_copy)
            m = calculate_metrics(res)
            print(f"{name:<12}\t{m['avg_waiting']:<12.2f}\t{m['avg_turnaround']:<14.2f}\t{m['avg_response']:<12.2f}")
        print()
    else:
        algo = args.algo.lower()
        procs = [p.clone() for p in base_procs]
        
        if algo == "fcfs":
            procs = run_fcfs(procs)
        elif algo == "sjf":
            procs = run_sjf(procs)
        elif algo == "rr":
            procs = run_round_robin(procs)
        elif algo == "priority":
            procs = run_priority(procs)
        elif algo == "mlfq":
            procs = run_mlfq(procs)
        else:
            procs = run_fcfs(procs)

        if algo != "mlfq":
            print(f"\nPID\tArrival\tBurst\tPriority\tStart\tCompletion\tWaiting\tTurnaround")
            print("-" * 75)
            for p in procs:
                print(f"{p.pid}\t{p.arrival_time}\t{p.burst_time}\t{p.priority}\t\t{p.start_time}\t{p.completion_time}\t\t{p.waiting_time}\t{p.turnaround_time}")

        metrics = calculate_metrics(procs)
        print(f"\nAverage Waiting Time:    {metrics['avg_waiting']:.2f}")
        print(f"Average Turnaround Time: {metrics['avg_turnaround']:.2f}\n")

if __name__ == "__main__":
    main()