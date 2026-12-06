"""Simulated RSSI for two rooms.

Tests the moving average + hysteresis logic before the ESP32 boards arrive.
Put this file in hub/ and run:  python simulate.py
It prints how often each method flips rooms and saves a graph to data/.
"""
import math 
import os
import random
from collections import deque

import matplotlib.pyplot as plt

random.seed(1)

ROOMS = ["kitchen", "bedroom"]
ANCHOR_POS = {"kitchen": 0.0, "bedroom": 10.0}  # metres along a line
TX_POWER = -59      # RSSI at 1 m
PATH_LOSS = 2.5     # indoor path-loss exponent
NOISE_SD = 4.0      # dB; real BLE RSSI is this noisy or worse

WINDOW = 8          # moving-average length (readings)
MARGIN_DB = 4.0     # new room must be this much louder to take over
CONFIRM = 3         # ...for this many readings in a row


def rssi(distance_m):
    """One noisy RSSI reading at a given distance."""
    d = max(distance_m, 0.5)
    return TX_POWER - 10 * PATH_LOSS * math.log10(d) + random.gauss(0, NOISE_SD)


def tag_path():
    """Tag position over time: clearly kitchen, near the boundary, bedroom."""
    return [2.0] * 60 + [4.6] * 60 + [8.0] * 60


class Hysteresis:
    """Switch rooms only if another room is clearly louder, repeatedly."""

    def __init__(self):
        self.room = None
        self.pending = None
        self.count = 0

    def update(self, smoothed):
        best = max(smoothed, key=smoothed.get)
        if self.room is None:
            self.room = best
            return self.room
        if best != self.room and smoothed[best] - smoothed[self.room] >= MARGIN_DB:
            if best == self.pending:
                self.count += 1
            else:
                self.pending, self.count = best, 1
            if self.count >= CONFIRM:
                self.room, self.pending, self.count = best, None, 0
        else:
            self.pending, self.count = None, 0
        return self.room


def switches(decisions):
    return sum(1 for a, b in zip(decisions, decisions[1:]) if a != b)


def accuracy(decisions, truth):
    return 100.0 * sum(d == t for d, t in zip(decisions, truth)) / len(truth)


def main():
    path = tag_path()
    truth = ["kitchen"] * 120 + ["bedroom"] * 60

    windows = {r: deque(maxlen=WINDOW) for r in ROOMS}
    hyst = Hysteresis()
    raw_room, smooth_room, hyst_room = [], [], []
    raw_log = {r: [] for r in ROOMS}
    smooth_log = {r: [] for r in ROOMS}

    for pos in path:
        raw = {r: rssi(abs(pos - ANCHOR_POS[r])) for r in ROOMS}
        smoothed = {}
        for r in ROOMS:
            windows[r].append(raw[r])
            smoothed[r] = sum(windows[r]) / len(windows[r])
            raw_log[r].append(raw[r])
            smooth_log[r].append(smoothed[r])
        raw_room.append(max(raw, key=raw.get))
        smooth_room.append(max(smoothed, key=smoothed.get))
        hyst_room.append(hyst.update(smoothed))

    print("Method              room switches   accuracy")
    for name, dec in [("Raw RSSI", raw_room),
                      ("Moving average", smooth_room),
                      ("Average + hysteresis", hyst_room)]:
        print(f"{name:<20}{switches(dec):>8}{accuracy(dec, truth):>14.1f}%")

    # ---- graph ----
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    colors = {"kitchen": "tab:orange", "bedroom": "tab:blue"}
    for r in ROOMS:
        ax1.plot(raw_log[r], color=colors[r], alpha=0.25)
        ax1.plot(smooth_log[r], color=colors[r], label=f"{r} (smoothed)")
    ax1.set_ylabel("RSSI (dBm)")
    ax1.set_title("Raw (faint) vs smoothed RSSI at each anchor")
    ax1.legend()

    idx = {r: i for i, r in enumerate(ROOMS)}
    ax2.step(range(len(truth)), [idx[t] + 0.0 for t in truth], "k", label="truth", where="post")
    ax2.step(range(len(raw_room)), [idx[x] + 0.06 for x in raw_room], label="raw", alpha=0.5, where="post")
    ax2.step(range(len(hyst_room)), [idx[x] + 0.12 for x in hyst_room], label="average + hysteresis", where="post")
    ax2.set_yticks([0, 1])
    ax2.set_yticklabels(ROOMS)
    ax2.set_xlabel("reading number")
    ax2.set_title("Room decision over time")
    ax2.legend()

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "simulation.png")
    fig.tight_layout()
    fig.savefig(out, dpi=120)
    print("Saved graph to", os.path.normpath(out))


if __name__ == "__main__":
    main()
