"""Pass fixed-width schedule data to Rust, with a portable source-run fallback."""

import ctypes as ct
from pathlib import Path


class Slot(ct.Structure):
    _fields_ = [(k, ct.c_int64) for k in ("person", "start", "finish")]


path = Path(__file__).with_name("matchmaking.dll")
native = None
if path.exists():
    native = ct.CDLL(str(path)).conflicts
    native.argtypes = [
        ct.POINTER(Slot),
        ct.c_size_t,
        ct.POINTER(Slot),
        ct.c_size_t,
        ct.POINTER(ct.c_ubyte),
    ]
    native.restype = None


def conflicts(games, busy):
    if not games or not busy:
        return bytes(len(games))
    if native is None:
        return bytes(
            any(
                person == g["person"] and start < g["finish"] and end > g["start"]
                for person, start, end in busy
            )
            for g in games
        )
    candidates = (Slot * len(games))(
        *(Slot(g["person"], g["start"], g["finish"]) for g in games)
    )
    bookings = (Slot * len(busy))(*(Slot(*row) for row in busy))
    result = (ct.c_ubyte * len(games))()
    native(candidates, len(candidates), bookings, len(bookings), result)
    return bytes(result)
