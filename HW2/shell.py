import os
import sys
import signal

# Data structure to track background jobs: {job_id: {'pid': pid, 'cmd': command_string}}
jobs = {}
job_counter = 1

def sigchld_handler(signum, frame):
    """Reaps zombie processes asynchronously when background jobs terminate (Pitfall #1 fix)."""
    global jobs
    try:
        while True:
            pid, status = os.waitpid(-1, os.WNOHANG)
            if pid <= 0:
                break
            for jid, info in list(jobs.items()):
                if info['pid'] == pid:
                    # Check exit status
                    if os.WIFEXITED(status) or os.WIFSIGNALED(status):
                        print(f"\n[{jid}] Done    {info['cmd']}")
                        del jobs[jid]
                    break
    except ChildProcessError:
        pass

# Register SIGCHLD signal handler for non-blocking background reaping
signal.signal(signal.SIGCHLD, sigchld_handler)

def shell_loop():
    global job_counter
    
    while True:
        try:
            # Match lecture slide prompt format exactly
            prompt = "myshell> "
            cmd_line = input(prompt).strip()
            
            if not cmd_line:
                continue
                
            if cmd_line == "exit":
                break
                
            # Built-in: jobs
            if cmd_line == "jobs":
                # Reap any finished jobs before listing
                try:
                    while True:
                        pid, status = os.waitpid(-1, os.WNOHANG)
                        if pid <= 0:
                            break
                        for jid, info in list(jobs.items()):
                            if info['pid'] == pid:
                                print(f"[{jid}] Done    {info['cmd']}")
                                del jobs[jid]
                except ChildProcessError:
                    pass

                if not jobs:
                    pass
                else:
                    for jid, info in jobs.items():
                        print(f"[{jid}] Running    {info['cmd']}")
                continue

            # Check if background job (&)
            is_background = False
            if cmd_line.endswith("&"):
                is_background = True
                cmd_line = cmd_line[:-1].strip()

            parts = cmd_line.split()
            if not parts:
                continue
                
            # Built-in: cd (Must run in shell process itself - Pitfall #3 fix)
            if parts[0] == "cd":
                try:
                    target_dir = parts[1] if len(parts) > 1 else os.path.expanduser("~")
                    os.chdir(target_dir)
                except Exception as e:
                    print(f"cd: {e}")
                continue

            # Built-in: fg %job_id
            if parts[0] == "fg":
                if len(parts) < 2 or not parts[1].startswith("%"):
                    print("Usage: fg %<job_id>")
                    continue
                try:
                    jid = int(parts[1][1:])
                    if jid in jobs:
                        target_pid = jobs[jid]['pid']
                        target_cmd = jobs[jid]['cmd']
                        print(target_cmd)
                        
                        # Bring to foreground and wait for it
                        del jobs[jid]
                        try:
                            os.waitpid(target_pid, 0)
                        except ChildProcessError:
                            pass
                    else:
                        print(f"Job %{jid} not found.")
                except ValueError:
                    print("Invalid job ID format.")
                continue

            # Built-in: kill %job_id
            if parts[0] == "kill":
                if len(parts) < 2 or not parts[1].startswith("%"):
                    print("Usage: kill %<job_id>")
                    continue
                try:
                    jid = int(parts[1][1:])
                    if jid in jobs:
                        target_pid = jobs[jid]['pid']
                        target_cmd = jobs[jid]['cmd']
                        os.kill(target_pid, signal.SIGKILL)
                        print(f"[{jid}] Terminated    {target_cmd}")
                        del jobs[jid]
                    else:
                        print(f"Job %{jid} not found.")
                except ValueError:
                    print("Invalid job ID format.")
                continue

            # Fork a child process for external commands (Pitfall #2 fix)
            pid = os.fork()
            
            if pid == 0:
                # Child process
                try:
                    os.execvp(parts[0], parts)
                except FileNotFoundError:
                    print(f"myshell: {parts[0]}: command not found")
                    sys.exit(1) # Exit child immediately on exec failure (Pitfall #4 fix)
            else:
                # Parent process
                if is_background:
                    jobs[job_counter] = {'pid': pid, 'cmd': cmd_line}
                    print(f"[{job_counter}] {pid} {cmd_line}")
                    job_counter += 1
                else:
                    # Foreground job: block until it completes
                    try:
                        os.waitpid(pid, 0)
                    except ChildProcessError:
                        pass

        except (KeyboardInterrupt, EOFError):
            print()
            continue

if __name__ == "__main__":
    shell_loop()