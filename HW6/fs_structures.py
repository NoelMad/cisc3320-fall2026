# Struct definitions for Superblock, Inodes, and Directory entries using `struct`[cite: 1]

BLOCK_SIZE = 512
INODE_SIZE = 64  # bytes per inode
INODES_PER_BLOCK = BLOCK_SIZE // INODE_SIZE
NUM_INODE_BLOCKS = 16
NUM_INODES = INODES_PER_BLOCK * NUM_INODE_BLOCKS  # 128 inodes

# Adding '<' forces standard size and disables native alignment padding so it totals exactly 64 bytes
INODE_FORMAT = '<B I 12I 11x'

# Directory entry format: inode_num (4 bytes), filename (28 bytes) = 32 bytes
DIRENT_FORMAT = '<I 28s'
DIRENT_SIZE = 32
DIRENT_PER_BLOCK = BLOCK_SIZE // DIRENT_SIZE