"""Hub server: receives RSSI from the anchors, decides the room, speaks it.

Run:   py hub_server.py
Anchors POST JSON to  http://<laptop-ip>:5000/reading
       {"anchor": "kitchen", "tag": "KEYS", "rssi": -67}
Ask:   http://localhost:5000/where?tag=KEYS   (or run ask.py)
"""
import queue
import threading  

import pyttsx3
from flask import Flask, jsonify, request

from localizer import Localizer

app = Flask(__name__)
loc = Localizer()
speech_q = queue.Queue()


def speech_worker():
    """One thread owns the speech engine so replies never overlap."""
    engine = pyttsx3.init()
    while True:
        text = speech_q.get()
        engine.say(text)
        engine.runAndWait()


def speak(text):
    print("SPEAK:", text)
    speech_q.put(text)


def describe(tag):
    info = loc.where(tag)
    name = tag.lower()
    if info is None:
        return f"I have not heard from your {name} yet."
    if info["stale"]:
        secs = int(info["age"])
        return (f"I have not heard from your {name} for {secs} seconds. "
                f"The last known room is the {info['room']}. "
                f"The tag battery may be dead.")
    verb = "are" if name.endswith("s") else "is"
    return f"Your {name} {verb} in the {info['room']}."


@app.post("/reading")
def reading():
    data = request.get_json(force=True)
    tag = str(data["tag"]).upper()
    anchor = str(data["anchor"]).lower()
    rssi = float(data["rssi"])
    room = loc.add_reading(tag, anchor, rssi)
    return jsonify(ok=True, room=room)


@app.get("/where")
def where():
    tag = request.args.get("tag", "KEYS").upper()
    text = describe(tag)
    speak(text)
    return jsonify(answer=text)


@app.get("/status")
def status():
    return jsonify({tag: loc.where(tag) for tag in loc.tags})


if __name__ == "__main__":
    threading.Thread(target=speech_worker, daemon=True).start()
    app.run(host="0.0.0.0", port=5000)
