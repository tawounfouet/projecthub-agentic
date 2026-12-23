"""Identifiants : UUID version 7, triables par date de création (RFC 9562)."""

import os
import time
import uuid


def new_id() -> uuid.UUID:
    """Renvoie un UUID v7 : 48 bits d'horodatage en millisecondes, puis 74 bits aléatoires."""
    timestamp_ms = time.time_ns() // 1_000_000
    rand = int.from_bytes(os.urandom(10), "big")  # 80 bits, dont 74 utilisés

    value = (timestamp_ms & 0xFFFF_FFFF_FFFF) << 80
    value |= 0x7 << 76  # version 7
    value |= ((rand >> 62) & 0x0FFF) << 64  # rand_a : 12 bits
    value |= 0b10 << 62  # variante RFC 9562
    value |= rand & 0x3FFF_FFFF_FFFF_FFFF  # rand_b : 62 bits
    return uuid.UUID(int=value)
