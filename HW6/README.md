```markdown
# PyShell OS — Homework 6

A custom, robust file system implemented in Python that simulates Unix-like disk operations, inode allocation, bitmaps, direct block pointers, and absolute path navigation.

## Project Structure

* **`filesystem.py`**: Core file system logic handling inodes, data blocks, bitmaps, path resolution, directory expansion, file reuse, and consistency checking (`fsck`).
* **`disk.py`**: Manages block-level reading, writing, and persistence to the local disk image (`disk.img`).
* **`fs_structures.py`**: Defines layout structures, sizes, and formats for inodes and directory entries.
* **`shell.py`**: Interactive command-line shell interface for users to interact with the file system.

---

## Prerequisites

* Python 3.x installed on your system.

---

## How to Run

1. Open your terminal in the project directory.
2. Launch the interactive shell:
   ```bash
   python3 shell.py

```

---

## Supported Commands

* `mkdir <path>` — Create a new directory.
* `ls <path>` — List contents of a directory.
* `write <path> <content>` — Create a file or overwrite an existing file.
* `append <path> <text>` — Append text to the end of an existing file without rewriting previous blocks.
* `cat <path>` — Display the contents of a file.
* `rm <path>` — Remove a file or an empty directory.
* `stat <path>` — Display metadata (type, inode number, size, blocks used) for a file or directory.
* `fsstat` — Show overall file system statistics (total blocks, used/free blocks, inodes used).
* `fsck` — Run a consistency check verifying that allocated blocks match the bitmap.
* `save` — Manually save the disk image state.
* `exit` — Save the disk image and exit the shell.

