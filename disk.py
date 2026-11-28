import os

BLOCK_SIZE = 512
TOTAL_BLOCKS = 2048  # 1 MB virtual disk

class Disk:
    def __init__(self, filename="disk.img"):
        self.filename = filename
        self.size = BLOCK_SIZE * TOTAL_BLOCKS
        self.data = bytearray(self.size)
        
        if os.path.exists(self.filename):
            self.load()
        else:
            self.format()

    def format(self):
        """Zero out the entire disk."""
        self.data = bytearray(self.size)
        self.save()

    def read_block(self, block_num):
        if block_num < 0 or block_num >= TOTAL_BLOCKS:
            raise ValueError(f"Invalid block number: {block_num}")
        start = block_num * BLOCK_SIZE
        return bytearray(self.data[start:start + BLOCK_SIZE])

    def write_block(self, block_num, block_data):
        if block_num < 0 or block_num >= TOTAL_BLOCKS:
            raise ValueError(f"Invalid block number: {block_num}")
        
        start = block_num * BLOCK_SIZE
        
        # Ensure block_data is exactly BLOCK_SIZE bytes by slicing or padding
        if len(block_data) < BLOCK_SIZE:
            block_data = block_data + bytearray(BLOCK_SIZE - len(block_data))
        elif len(block_data) > BLOCK_SIZE:
            block_data = block_data[:BLOCK_SIZE]
            
        self.data[start:start + BLOCK_SIZE] = block_data

    def save(self):
        """Persist disk image to a host file."""
        with open(self.filename, "wb") as f:
            f.write(self.data)

    def load(self):
        """Load disk image from a host file."""
        with open(self.filename, "rb") as f:
            self.data = bytearray(f.read())