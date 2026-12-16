"""Posting times (stdlib only): ASTRA_PER_DAY posts (default 6) at random times inside windows (IST hours); same plan for every run of the day."""
import os
import random

WINDOWS = {6: [(9.0, 10.5), (11.5, 13.0), (13.5, 15.0), (16.0, 17.5), (18.5, 20.0), (20.5, 22.0)],
           1: [(18.5, 20.5)], 2: [(12.0, 14.0), (19.0, 21.5)], 3: [(9.5, 11.0), (13.0, 15.0), (19.0, 21.5)]}


def per_day():
    try:
        n = int(os.getenv("ASTRA_PER_DAY") or 6)
    except ValueError:
        return 6
    return n if n in WINDOWS else 6


def times(today):
    rng = random.Random("astra-" + today)
    out = []
    for a0, a1 in WINDOWS[per_day()]:
        m = int(rng.uniform(a0, a1) * 60)
        out.append(f"{m // 60:02d}:{m % 60:02d}")
    return out
