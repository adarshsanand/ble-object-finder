"""Pretend to be the two anchors: sends fake RSSI to the running hub.

Run hub_server.py in one CMD window, then this in another:  py send_fake.py
The tag starts in the kitchen, hovers near the boundary, then moves to the
bedroom. Afterwards, run ask.py (or open /where) to hear the answer.
"""
import json
import math
import random
import time
import urllib.request

HUB = "http://127.0.0.1:5000/reading"
ANCHOR_POS = {"kitchen": 0.0, "bedroom": 10.0}
TX_POWER, PATH_LOSS, NOISE_SD = -59, 2.5, 4.0


def rssi(d):
    return TX_POWER - 10 * PATH_LOSS * math.log10(max(d, 0.5)) + random.gauss(0, NOISE_SD)


def send(anchor, value):
    body = json.dumps({"anchor": anchor, "tag": "KEYS", "rssi": value}).encode()
    req = urllib.request.Request(HUB, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)["room"]


def main():
    path = [2.0] * 40 + [4.6] * 40 + [8.0] * 40
    last = None
    for i, pos in enumerate(path):
        for anchor, apos in ANCHOR_POS.items():
            room = send(anchor, round(rssi(abs(pos - apos)), 1))
        if room != last:
            print(f"reading {i}: hub says tag is in the {room}")
            last = room
        time.sleep(0.1)
    print("Done. Now run ask.py")


if __name__ == "__main__":
    main()
