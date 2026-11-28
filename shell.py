from disk import Disk
from filesystem import FileSystem

def main():
    disk = Disk("disk.img")
    fs = FileSystem(disk)
    
    print("Welcome to PyShell OS! Type commands or 'exit' to quit.")
    
    while True:
        try:
            cmd_line = input("pyshell> ").strip()
            if not cmd_line:
                continue
            
            parts = cmd_line.split(" ", 1)
            cmd = parts[0]
            args = parts[1] if len(parts) > 1 else ""
            
            if cmd == "exit":
                disk.save()
                print("Disk saved. Goodbye!")
                break
            elif cmd == "fsstat":
                fs.fsstat()
            elif cmd == "fsck":
                fs.fsck()
            elif cmd == "mkdir":
                fs.mkdir(args)
            elif cmd == "ls":
                fs.ls(args if args else "/")
            elif cmd == "stat":
                fs.stat(args)
            elif cmd == "cat":
                fs.cat(args)
            elif cmd == "rm":
                fs.rm(args)
            elif cmd == "write":
                sub_parts = args.split(" ", 1)
                if len(sub_parts) == 2:
                    fs.write(sub_parts[0], sub_parts[1])
                else:
                    print("Usage: write <path> <content>")
            elif cmd == "append":
                sub_parts = args.split(" ", 1)
                if len(sub_parts) == 2:
                    path = sub_parts[0]
                    text = sub_parts[1]
                    # Strip outer quotes if provided
                    if text.startswith('"') and text.endswith('"'):
                        text = text[1:-1]
                    fs.append(path, text)
                else:
                    print("Usage: append <path> <text>")
            elif cmd == "save":
                disk.save()
                print("Disk image saved successfully.")
            else:
                print(f"Unknown command: {cmd}")
        except Exception as e:
            # Prints the exact error message requested by the assignment (e.g., "exists", "not found", "disk full")
            print(e)

if __name__ == "__main__":
    main()