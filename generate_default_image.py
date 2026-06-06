#!/usr/bin/env python3
"""Generate a simple placeholder image (PNG) for offers without photos.
Usage: python3 generate_default_image.py [output_path]
"""
import struct
import zlib
import sys
import base64

WIDTH, HEIGHT = 1200, 630
BG = (45, 55, 72)      # dark gray-blue
FG = (226, 232, 240)   # light gray

def _chunk(chunk_type, data):
    c = chunk_type + data
    crc = struct.pack('>I', zlib.crc32(c) & 0xffffffff)
    return struct.pack('>I', len(data)) + c + crc

def make_png():
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = _chunk(b'IHDR', struct.pack('>IIBBBBB', WIDTH, HEIGHT, 8, 2, 0, 0, 0))
    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)
        for x in range(WIDTH):
            # simple diagonal gradient
            dist = abs(x - WIDTH // 2) + abs(y - HEIGHT // 2)
            factor = max(0, min(255, dist // 2))
            r = max(0, BG[0] - factor // 4)
            g = max(0, BG[1] - factor // 4)
            b = max(0, BG[2] - factor // 4)
            raw.extend([r, g, b])
    idat = _chunk(b'IDAT', zlib.compress(bytes(raw)))
    iend = _chunk(b'IEND', b'')
    return sig + ihdr + idat + iend

if __name__ == '__main__':
    png = make_png()
    path = sys.argv[1] if len(sys.argv) > 1 else 'default-offer.png'
    with open(path, 'wb') as f:
        f.write(png)
    b64 = base64.b64encode(png).decode()
    print(f"Image saved: {path} ({len(png)} bytes)")
    print(f"\nBase64 (first 80 chars): {b64[:80]}...")
    print(f"\nCurl to upload to WordPress:")
    print(f'  curl -s -X POST https://logiogio.click/wp-json/wp/v2/media \\')
    print(f'    -H "Authorization: Bearer <TOKEN>" \\')
    print(f'    -H "Content-Disposition: attachment; filename=default-offer.png" \\')
    print(f'    -H "Content-Type: image/png" \\')
    print(f'    --data-binary @{path}')
