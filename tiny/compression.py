"""File compression, with Huffman's method: it is inside ZIP, PNG and MP3.

The idea: use few bits for what appears often and more for what is rare. Join the
two rarest bytes, again and again, until there is one tree left. The path to each
byte is its code, and no code is the start of another: no separator needed.
"""
import heapq
from collections import Counter


def codes(counts):
    """{65: '0', 66: '10', ...}"""
    heap = [(count, byte, byte) for byte, count in sorted(counts.items())]
    heapq.heapify(heap)
    if len(heap) == 1:
        return {heap[0][2]: "0"}
    n = 256  # a unique number, so that two equal counts never compare trees
    while len(heap) > 1:
        a, b = heapq.heappop(heap), heapq.heappop(heap)
        heapq.heappush(heap, (a[0] + b[0], n, (a[2], b[2])))
        n += 1
    found = {}

    def walk(tree, path):
        if isinstance(tree, tuple):
            walk(tree[0], path + "0")
            walk(tree[1], path + "1")
        else:
            found[tree] = path

    if heap:
        walk(heap[0][2], "")
    return found


def compress(data):
    counts = Counter(data)
    code = codes(counts)
    bits = "".join(code[byte] for byte in data)
    bits += "0" * (-len(bits) % 8)
    # The counts go first: whoever decompresses rebuilds the same tree.
    head = len(counts).to_bytes(2, "big")
    for byte, count in sorted(counts.items()):
        head += bytes([byte]) + count.to_bytes(4, "big")
    return head + int("1" + bits, 2).to_bytes(len(bits) // 8 + 1, "big")[1:]


def decompress(packed):
    kinds = int.from_bytes(packed[:2], "big")
    counts = {packed[i]: int.from_bytes(packed[i + 1:i + 5], "big") for i in range(2, 2 + kinds * 5, 5)}
    byte_of = {path: byte for byte, path in codes(counts).items()}
    left, path, out = sum(counts.values()), "", bytearray()
    for packed_byte in packed[2 + kinds * 5:]:
        for bit in f"{packed_byte:08b}":
            path += bit
            if left and path in byte_of:
                out.append(byte_of[path])
                path, left = "", left - 1
    return bytes(out)


if __name__ == "__main__":
    text = open(__file__, "rb").read()
    packed = compress(text)
    print(f"{len(text)} bytes -> {len(packed)} bytes, same after unpacking: {decompress(packed) == text}")
