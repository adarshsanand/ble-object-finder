"""Room decision logic: moving average + hysteresis, per tag.

Used by hub_server.py. Same idea as simulate.py, but works on live readings
and handles anchors that go quiet and tags that stop transmitting.
"""
import time
from collections import deque

WINDOW = 8             # moving-average length (readings per anchor)
MARGIN_DB = 4.0        # new room must be this much louder to take over
CONFIRM = 3            # ...for this many readings in a row
ANCHOR_TIMEOUT = 15    # ignore an anchor not heard from for this long (s)
TAG_TIMEOUT = 30       # tag counts as "not heard recently" after this (s)


class Hysteresis:
    """Switch rooms only if another room is clearly louder, repeatedly."""

    def __init__(self):
        self.room = None
        self.pending = None
        self.count = 0

    def update(self, smoothed):
        best = max(smoothed, key=smoothed.get)
        # First reading, or the current room's anchor went quiet.
        if self.room is None or self.room not in smoothed:
            self.room, self.pending, self.count = best, None, 0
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


class TagState:
    def __init__(self):
        self.windows = {}      # anchor -> deque of recent RSSI
        self.last_heard = {}   # anchor -> timestamp
        self.hyst = Hysteresis()
        self.last_seen = None
        self.room = None


class Localizer:
    def __init__(self):
        self.tags = {}

    def add_reading(self, tag, anchor, rssi, now=None):
        """Store one reading and return the current room for that tag."""
        now = time.time() if now is None else now
        st = self.tags.setdefault(tag, TagState())
        win = st.windows.setdefault(anchor, deque(maxlen=WINDOW))
        win.append(rssi)
        st.last_heard[anchor] = now
        st.last_seen = now
        smoothed = {
            a: sum(w) / len(w)
            for a, w in st.windows.items()
            if now - st.last_heard[a] <= ANCHOR_TIMEOUT
        }
        st.room = st.hyst.update(smoothed)
        return st.room

    def where(self, tag, now=None):
        """Return {room, age, stale} or None if the tag was never heard."""
        now = time.time() if now is None else now
        st = self.tags.get(tag)
        if st is None or st.room is None:
            return None
        age = now - st.last_seen
        return {"room": st.room, "age": round(age, 1), "stale": age > TAG_TIMEOUT}
