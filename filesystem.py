import struct
from disk import BLOCK_SIZE, TOTAL_BLOCKS
from fs_structures import (
    INODE_SIZE, INODES_PER_BLOCK, NUM_INODE_BLOCKS, 
    NUM_INODES, INODE_FORMAT, DIRENT_FORMAT, DIRENT_SIZE, DIRENT_PER_BLOCK
)

BITMAP_BLOCK = 1
INODE_START_BLOCK = 2
DATA_START_BLOCK = INODE_START_BLOCK + NUM_INODE_BLOCKS  # Block 18
MAX_FILE_SIZE = 12 * BLOCK_SIZE  # 12 direct blocks max

class FileSystem:
    def __init__(self, disk):
        self.disk = disk
        self._init_superblock()

    def _init_superblock(self):
        block = self.disk.read_block(INODE_START_BLOCK)
        inode_type = block[0]
        if inode_type == 0:
            self._write_inode(0, file_type=2, size=0, blocks=[])

    def _read_inode(self, inode_num):
        block_idx = INODE_START_BLOCK + (inode_num // INODES_PER_BLOCK)
        offset = (inode_num % INODES_PER_BLOCK) * INODE_SIZE
        block_data = self.disk.read_block(block_idx)
        
        inode_bytes = block_data[offset:offset + INODE_SIZE]
        unpacked = struct.unpack(INODE_FORMAT, inode_bytes)
        return {
            'type': unpacked[0],       # 0: free, 1: file, 2: dir
            'size': unpacked[1],
            'blocks': list(unpacked[2:14])
        }

    def _write_inode(self, inode_num, file_type, size, blocks):
        block_idx = INODE_START_BLOCK + (inode_num // INODES_PER_BLOCK)
        offset = (inode_num % INODES_PER_BLOCK) * INODE_SIZE
        
        # Strictly clip blocks to a maximum of 12 direct pointers
        blocks_clipped = blocks[:12]
        padded_blocks = blocks_clipped + [0] * (12 - len(blocks_clipped))
        
        packed_data = struct.pack(INODE_FORMAT, file_type, size, *padded_blocks)
        
        block_data = self.disk.read_block(block_idx)
        block_data[offset:offset + INODE_SIZE] = packed_data
        self.disk.write_block(block_idx, block_data)

    def _allocate_block(self):
        """First-fit free block search[cite: 1]."""
        bitmap_block = self.disk.read_block(BITMAP_BLOCK)
        for b in range(DATA_START_BLOCK, TOTAL_BLOCKS):
            byte_idx = b // 8
            bit_idx = b % 8
            if not (bitmap_block[byte_idx] & (1 << bit_idx)):
                bitmap_block[byte_idx] |= (1 << bit_idx)
                self.disk.write_block(BITMAP_BLOCK, bitmap_block)
                return b
        raise Exception("disk full")  # Matches requirement

    def _free_block(self, block_num):
        bitmap_block = self.disk.read_block(BITMAP_BLOCK)
        byte_idx = block_num // 8
        bit_idx = block_num % 8
        bitmap_block[byte_idx] &= ~(1 << bit_idx)
        self.disk.write_block(BITMAP_BLOCK, bitmap_block)

    def _allocate_inode(self):
        for i in range(1, NUM_INODES):
            inode = self._read_inode(i)
            if inode['type'] == 0:
                return i
        raise Exception("no free inodes")  # Matches requirement

    def _resolve_path(self, path):
        """Resolves an absolute path with strict error checking."""
        if not path.startswith('/'):
            raise Exception("not found")
        
        if path == '/':
            return None, "", 0

        parts = [p for p in path.split('/') if p]
        curr_inode_num = 0
        
        for i, part in enumerate(parts):
            curr_inode = self._read_inode(curr_inode_num)
            
            # Check: Path through a file (trying to treat a file as a directory)
            if curr_inode['type'] != 2:
                raise Exception("not a directory")
            
            found_child = None
            for b_idx in curr_inode['blocks']:
                if b_idx == 0:
                    continue
                block_data = self.disk.read_block(b_idx)
                for d in range(DIRENT_PER_BLOCK):
                    offset = d * DIRENT_SIZE
                    entry_bytes = block_data[offset:offset + DIRENT_SIZE]
                    child_inode_num, fname_bytes = struct.unpack(DIRENT_FORMAT, entry_bytes)
                    fname = fname_bytes.rstrip(b'\x00').decode('utf-8')
                    
                    if child_inode_num != 0 and fname == part:
                        found_child = child_inode_num
                        break
                if found_child is not None:
                    break
            
            if i == len(parts) - 1:
                return curr_inode_num, part, found_child
            
            # Check: Path component missing
            if found_child is None:
                raise Exception("not found")
            curr_inode_num = found_child

    def _add_dir_entry(self, dir_inode_num, child_inode_num, name):
        dir_inode = self._read_inode(dir_inode_num)
        name_bytes = name.encode('utf-8')
        if len(name_bytes) > 28:
            raise Exception("filename too long")
        
        entry_bytes = struct.pack(DIRENT_FORMAT, child_inode_num, name_bytes)
        
        for b_idx in dir_inode['blocks']:
            if b_idx == 0:
                continue
            block_data = self.disk.read_block(b_idx)
            for d in range(DIRENT_PER_BLOCK):
                offset = d * DIRENT_SIZE
                if struct.unpack('I', block_data[offset:offset+4])[0] == 0:
                    block_data[offset:offset + DIRENT_SIZE] = entry_bytes
                    self.disk.write_block(b_idx, block_data)
                    return
        
        # Allocate a new block and place it in the first available slot (0)
        new_block = self._allocate_block()
        block_data = bytearray(BLOCK_SIZE)
        block_data[0:DIRENT_SIZE] = entry_bytes
        self.disk.write_block(new_block, block_data)
        
        placed = False
        for idx, b_val in enumerate(dir_inode['blocks']):
            if b_val == 0:
                dir_inode['blocks'][idx] = new_block
                placed = True
                break
        if not placed:
            raise Exception("directory full")
            
        dir_inode['size'] += BLOCK_SIZE
        self._write_inode(dir_inode_num, dir_inode['type'], dir_inode['size'], dir_inode['blocks'])

    # --- Required Commands & Error Handling ---

    def mkdir(self, path):
        parent_num, name, existing = self._resolve_path(path)
        # Check: mkdir on an existing name
        if existing is not None:
            raise Exception("exists")
        
        new_inode = self._allocate_inode()
        self._write_inode(new_inode, file_type=2, size=0, blocks=[])
        self._add_dir_entry(parent_num, new_inode, name)
        print(f"Directory created: {path}")

    def ls(self, path):
        _, _, inode_num = self._resolve_path(path)
        if inode_num is None:
            raise Exception("not found")
        
        inode = self._read_inode(inode_num)
        if inode['type'] != 2:
            raise Exception("not a directory")
        
        print(f"Contents of {path}:")
        for b_idx in inode['blocks']:
            if b_idx == 0:
                continue
            block_data = self.disk.read_block(b_idx)
            for d in range(DIRENT_PER_BLOCK):
                offset = d * DIRENT_SIZE
                child_num, fname_bytes = struct.unpack(DIRENT_FORMAT, block_data[offset:offset + DIRENT_SIZE])
                if child_num != 0:
                    fname = fname_bytes.rstrip(b'\x00').decode('utf-8')
                    child_inode = self._read_inode(child_num)
                    if child_inode['type'] == 2:
                        print(f"  {fname}/ (dir)")
                    else:
                        print(f"  {fname} ({child_inode['size']} bytes)")

    def write(self, path, text):
        """Create the file, or replace its contents. Allocates inode and blocks[cite: 2]."""
        data_bytes = text.encode('utf-8')
        # Check: File larger than maximum
        if len(data_bytes) > MAX_FILE_SIZE:
            raise Exception("file too large")

        parent_num, name, existing = self._resolve_path(path)
        
        blocks_needed = (len(data_bytes) + BLOCK_SIZE - 1) // BLOCK_SIZE
        
        # Verify free blocks *before* allocating anything (ensures atomicity / unchanged state)
        bitmap_block = self.disk.read_block(BITMAP_BLOCK)
        free_count = 0
        for b in range(DATA_START_BLOCK, TOTAL_BLOCKS):
            if not (bitmap_block[b // 8] & (1 << (b % 8))):
                free_count += 1
        if free_count < blocks_needed:
            raise Exception("disk full")  #

        if existing is not None:
            inode_num = existing
            inode = self._read_inode(inode_num)
            if inode['type'] != 1:
                raise Exception("not a file")
            for b in inode['blocks']:
                if b != 0:
                    self._free_block(b)
            blocks = []
        else:
            inode_num = self._allocate_inode()
            blocks = []
            self._add_dir_entry(parent_num, inode_num, name)

        for i in range(blocks_needed):
            chunk = data_bytes[i * BLOCK_SIZE : (i + 1) * BLOCK_SIZE]
            block_num = self._allocate_block()
            self.disk.write_block(block_num, chunk)
            blocks.append(block_num)

        self._write_inode(inode_num, file_type=1, size=len(data_bytes), blocks=blocks)
        print(f"File written successfully: {path}")

    def append(self, path, text):
        """Appends text to the end of an existing file without rewriting previous blocks."""
        data_bytes = text.encode('utf-8')
        parent_num, name, inode_num = self._resolve_path(path)
        
        if inode_num is None:
            raise Exception("not found")
        
        inode = self._read_inode(inode_num)
        if inode['type'] != 1:
            raise Exception("not a file")
        
        if inode['size'] + len(data_bytes) > MAX_FILE_SIZE:
            raise Exception("file too large")
            
        blocks = [b for b in inode['blocks'] if b != 0]
        current_size = inode['size']
        
        remainder = current_size % BLOCK_SIZE
        space_in_last_block = BLOCK_SIZE - remainder if remainder > 0 else 0
        
        data_index = 0
        
        if space_in_last_block > 0 and blocks:
            last_block_num = blocks[-1]
            block_data = bytearray(self.disk.read_block(last_block_num))
            
            bytes_to_write = min(len(data_bytes), space_in_last_block)
            start_offset = remainder
            block_data[start_offset:start_offset + bytes_to_write] = data_bytes[:bytes_to_write]
            self.disk.write_block(last_block_num, block_data)
            
            data_index += bytes_to_write

        remaining_bytes = data_bytes[data_index:]
        while len(remaining_bytes) > 0:
            if len(blocks) >= 12:
                raise Exception("file too large")
                
            chunk = remaining_bytes[:BLOCK_SIZE]
            block_num = self._allocate_block()
            
            full_chunk = chunk + bytearray(BLOCK_SIZE - len(chunk))
            self.disk.write_block(block_num, full_chunk)
            
            blocks.append(block_num)
            remaining_bytes = remaining_bytes[BLOCK_SIZE:]

        new_size = current_size + len(data_bytes)
        self._write_inode(inode_num, file_type=1, size=new_size, blocks=blocks)
        print(f"Appended successfully to: {path}")

    def cat(self, path):
        _, _, inode_num = self._resolve_path(path)
        if inode_num is None:
            raise Exception("not found")
        
        inode = self._read_inode(inode_num)
        if inode['type'] != 1:
            raise Exception("not a file")
        
        content = bytearray()
        remaining = inode['size']
        for b_idx in inode['blocks']:
            if b_idx == 0:
                continue
            block_data = self.disk.read_block(b_idx)
            chunk = block_data[:min(remaining, BLOCK_SIZE)]
            content.extend(chunk)
            remaining -= len(chunk)
        
        print(content.decode('utf-8'))

    def rm(self, path):
        parent_num, name, inode_num = self._resolve_path(path)
        if inode_num is None:
            raise Exception("not found")
        
        inode = self._read_inode(inode_num)
        if inode['type'] == 2:
            # Check: rm of a non-empty directory
            for b_idx in inode['blocks']:
                if b_idx == 0:
                    continue
                block_data = self.disk.read_block(b_idx)
                for d in range(DIRENT_PER_BLOCK):
                    if struct.unpack('I', block_data[d*DIRENT_SIZE : d*DIRENT_SIZE+4])[0] != 0:
                        raise Exception("directory not empty")  #

        for b in inode['blocks']:
            if b != 0:
                self._free_block(b)
        
        self._write_inode(inode_num, file_type=0, size=0, blocks=[])

        parent_inode = self._read_inode(parent_num)
        for b_idx in parent_inode['blocks']:
            if b_idx == 0:
                continue
            block_data = self.disk.read_block(b_idx)
            for d in range(DIRENT_PER_BLOCK):
                offset = d * DIRENT_SIZE
                child_num = struct.unpack('I', block_data[offset:offset+4])[0]
                if child_num == inode_num:
                    block_data[offset:offset + DIRENT_SIZE] = bytearray(DIRENT_SIZE)
                    self.disk.write_block(b_idx, block_data)
                    break

        print(f"Removed successfully: {path}")

    def stat(self, path):
        _, _, inode_num = self._resolve_path(path)
        if inode_num is None:
            raise Exception("not found")
        
        inode = self._read_inode(inode_num)
        t_str = "Directory" if inode['type'] == 2 else "File"
        active_blocks = [b for b in inode['blocks'] if b != 0]
        
        print(f"--- Stat: {path} ---")
        print(f"Type: {t_str}")
        print(f"Inode Number: {inode_num}")
        print(f"Size: {inode['size']} bytes")
        print(f"Blocks Used: {active_blocks}")

    def fsstat(self):
        bitmap_block = self.disk.read_block(BITMAP_BLOCK)
        free_blocks = 0
        for b in range(DATA_START_BLOCK, TOTAL_BLOCKS):
            if not (bitmap_block[b // 8] & (1 << (b % 8))):
                free_blocks += 1
        
        used_blocks = (TOTAL_BLOCKS - DATA_START_BLOCK) - free_blocks
        used_inodes = 0
        file_count = 0
        dir_count = 0
        
        for i in range(NUM_INODES):
            inode = self._read_inode(i)
            if inode['type'] != 0:
                used_inodes += 1
                if inode['type'] == 1:
                    file_count += 1
                elif inode['type'] == 2:
                    dir_count += 1

        print("--- File System Statistics ---")
        print(f"Total Blocks: {TOTAL_BLOCKS} (Data region starts at block {DATA_START_BLOCK})")
        print(f"Data Blocks Used: {used_blocks} | Free: {free_blocks}")
        print(f"Inodes Used: {used_inodes} / {NUM_INODES}")
        print(f"Files: {file_count} | Directories: {dir_count}")

    def fsck(self):
        """Consistency check: verifies that all allocated blocks match the bitmap."""
        bitmap_block = self.disk.read_block(BITMAP_BLOCK)
        bitmap_used_blocks = set()
        for b in range(DATA_START_BLOCK, TOTAL_BLOCKS):
            if bitmap_block[b // 8] & (1 << (b % 8)):
                bitmap_used_blocks.add(b)

        inode_reachable_blocks = set()
        for i in range(NUM_INODES):
            inode = self._read_inode(i)
            if inode['type'] != 0:
                for b in inode['blocks']:
                    if b != 0:
                        inode_reachable_blocks.add(b)

        if bitmap_used_blocks != inode_reachable_blocks:
            print("FSCK ERROR: Inconsistency detected between inodes and bitmap!")
            print(f"  Bitmap says used: {sorted(list(bitmap_used_blocks))}")
            print(f"  Inodes point to:  {sorted(list(inode_reachable_blocks))}")
            return False
        else:
            print("FSCK OK: File system structure is fully consistent.")
            return True