#!/usr/bin/env python3
# Rewrite an Android sparse image so that FILL chunks of zeros become DONT_CARE chunks.
#   sparse-zero-dontcare.py <in.simg> <out.simg>
# Why: img2simg turns the empty space of the LVM image (about 15 GiB of the 16 GiB root
# volume) into FILL chunks of zeros. The Pro1-X's bootloader (ABL) answers OKAY to each
# sparse part at once and then writes those zeros to flash itself, which takes hours, and
# /home comes last. A phone started from the fastboot menu before that ends has no ext4 on
# the home volume (seen 2026-12-16: connman, the lock screen and the session wait for
# /home). DONT_CARE chunks are skipped; userdata is erased before the flash, and ext4 does
# not read blocks it has not allocated. simg2img unpacks DONT_CARE as zeros, so the round
# trip against the raw image still holds.
import struct
import sys

RAW, FILL, DONT_CARE, CRC = 0xCAC1, 0xCAC2, 0xCAC3, 0xCAC4

src, dst = sys.argv[1], sys.argv[2]
f = open(src, "rb")
magic, major, minor, fhs, chs, bs, total_blocks, total_chunks, _ = struct.unpack("<IHHHHIIII", f.read(28))
if magic != 0xED26FF3A:
    sys.exit(f"{src}: not an Android sparse image")
f.seek(fhs)
chunks = []  # (type, blocks, data): data is (offset, length) for RAW, 4 bytes for FILL
zero_blocks = 0
for _ in range(total_chunks):
    ctype, _, blocks, size = struct.unpack("<HHII", f.read(chs))
    length = size - chs
    if ctype == RAW:
        chunks.append((RAW, blocks, (f.tell(), length)))
        f.seek(length, 1)
    elif ctype == FILL:
        value = f.read(4)
        if value == b"\0\0\0\0":
            zero_blocks += blocks
            ctype = DONT_CARE
        chunks.append((ctype, blocks, value))
    elif ctype == DONT_CARE:
        chunks.append((DONT_CARE, blocks, None))
    else:
        f.seek(length, 1)  # CRC chunks are optional; dropped
merged = []
for c in chunks:
    if merged and c[0] == DONT_CARE and merged[-1][0] == DONT_CARE:
        merged[-1] = (DONT_CARE, merged[-1][1] + c[1], None)
    else:
        merged.append(c)
if sum(c[1] for c in merged) != total_blocks:
    sys.exit("block count mismatch")
with open(dst, "wb") as g:
    g.write(struct.pack("<IHHHHIIII", magic, major, minor, 28, 12, bs, total_blocks, len(merged), 0))
    for ctype, blocks, data in merged:
        if ctype == RAW:
            offset, length = data
            g.write(struct.pack("<HHII", RAW, 0, blocks, 12 + length))
            f.seek(offset)
            while length:
                buf = f.read(min(length, 1 << 24))
                g.write(buf)
                length -= len(buf)
        elif ctype == FILL:
            g.write(struct.pack("<HHII", FILL, 0, blocks, 16) + data)
        else:
            g.write(struct.pack("<HHII", DONT_CARE, 0, blocks, 12))
print(f"zero FILL to DONT_CARE: {zero_blocks * bs >> 20} MiB; chunks {total_chunks} -> {len(merged)}")
