# backend/app/utils_merkle.py
import hashlib
from typing import List


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_merkle_root(hashes_hex: List[str]) -> str:
    if not hashes_hex:
        return ""

    level = hashes_hex
    while len(level) > 1:
        new_level = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i+1] if i + 1 < len(level) else left
            combined = (left + right).encode("utf-8")
            new_level.append(sha256_hex(combined))
        level = new_level

    return level[0]
