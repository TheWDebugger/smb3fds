#!/usr/bin/env python3
"""Validate the FDS boot files and BIOS approval-screen payload."""
from pathlib import Path
import struct
import sys

path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/smb3_1-1.fds")
image = path.read_bytes()
assert image[:4] == b"FDS\x1a", "missing .fds header"
assert image[4] == 1, "expected one disk side"
side = image[16:]
assert side[0] == 1 and side[1:15] == b"*NINTENDO-HVC*", "bad disk info block"
boot_limit = side[25]
assert side[56] == 2, "missing file-count block"
count = side[57]
offset = 58
files = []
for _ in range(count):
    assert side[offset] == 3, f"expected file-header block at {offset:#x}"
    file_id = side[offset + 2]
    name = side[offset + 3:offset + 11]
    address, size = struct.unpack_from("<HH", side, offset + 11)
    file_type = side[offset + 15]
    assert side[offset + 16] == 4, f"expected file-data block for {name!r}"
    data = side[offset + 17:offset + 17 + size]
    assert len(data) == size, f"truncated file {name!r}"
    files.append((file_id, name, address, file_type, data))
    offset += 17 + size

assert len(files) == count
assert files[0][1] == b"KYODAKU-", "KYODAKU- must be the first disk file"
assert files[0][0] <= boot_limit, "KYODAKU- is not loaded at boot"
assert files[0][2] == 0x2800 and files[0][3] == 2, "wrong KYODAKU destination/type"
assert len(files[0][4]) == 224, "KYODAKU payload must be exactly 224 bytes"
assert [f[0] for f in files] == list(range(count)), "file IDs must be sequential"
assert all(f[0] <= boot_limit for f in files), "all required boot files must load"
assert files[1][1].startswith(b"SM3PRG") and files[1][2] == 0x6000
assert files[2][1].startswith(b"SM3CHR") and files[2][2] == 0x0000
assert files[3][1].startswith(b"SM3VECT") and files[3][2] == 0xDFF6
print(f"OK: {count} files; KYODAKU- is first, 224 bytes at PPU $2800; boot limit={boot_limit}")
