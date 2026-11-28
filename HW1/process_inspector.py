import os
import sys

def inspect_process():
    """
    HW1 Process Inspector: Inspects the running process using the os module and /proc.
    Avoids common pitfalls: uses real OS calls, handles errors gracefully, and 
    uses /proc/self/fd to look up open file descriptors dynamically[cite: 21, 22, 23].
    """
    print("=" * 50)
    print(f"{'CISC 3320 - HW1 Process Inspector':^50}")
    print("=" * 50)

    # 1. Print PID and PPID using real os system calls (Step 2)
    pid = os.getpid()
    ppid = os.getppid()
    print(f"\n[Process IDs]")
    print(f"  PID  (Process ID):        {pid}")
    print(f"  PPID (Parent Process ID): {ppid}")

    # 2. List Environment Variables (Step 3)
    print(f"\n[Environment Variables (os.environ)]")
    for key, value in sorted(os.environ.items()):
        print(f"  {key} = {value}")

    # 3. List Open File Descriptors via /proc/self/fd (Step 4 & Pitfall #4)
    print(f"\n[Open File Descriptors (/proc/self/fd)]")
    fd_path = "/proc/self/fd"
    try:
        # Check if /proc is available (Linux environments)
        if os.path.exists(fd_path):
            fds = os.listdir(fd_path)
            for fd in sorted(fds, key=int):
                symlink_target = os.readlink(os.path.join(fd_path, fd))
                print(f"  FD {fd} -> {symlink_target}")
        else:
            print("  Note: /proc filesystem not available on this OS (macOS/Windows).")
            print("  Showing standard stream file descriptors instead:")
            print(f"  FD 0 (stdin):  {sys.stdin.fileno()}")
            print(f"  FD 1 (stdout): {sys.stdout.fileno()}")
            print(f"  FD 2 (stderr): {sys.stderr.fileno()}")
    except Exception as e:
        # Graceful error handling (Pitfall #2)
        print(f"  Could not read open file descriptors: {e}")

    print("\n" + "=" * 50)

if __name__ == "__main__":
    inspect_process()