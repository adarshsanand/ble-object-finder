"""Type a question, hear and read the answer.  Run:  py ask.py"""
import json
import urllib.request

URL = "http://127.0.0.1:5000/where?tag="
TAGS = {"keys": "KEYS", "wallet": "WALLET", "phone": "PHONE",
        "medicine": "MEDS", "meds": "MEDS"}

while True:
    q = input("Ask (e.g. 'where are my keys', or 'quit'): ").lower().strip()
    if q in ("quit", "exit"):
        break
    tag = next((t for word, t in TAGS.items() if word in q), None)
    if tag is None:
        print("Which item? keys, wallet, phone or medicine.")
        continue
    with urllib.request.urlopen(URL + tag) as r:
        print(json.load(r)["answer"])
