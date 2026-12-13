import hashlib
import json
import pathlib
import sys
import time

import httpx

base = "http://127.0.0.1:8138/api/"
file = pathlib.Path(".work/snapshot.json")
for _ in range(60):
    try:
        data = httpx.get(base + "library").json()
        break
    except httpx.HTTPError:
        time.sleep(0.4)
summary = []
for d in data["sessions"]:
    s = httpx.get(base + "sessions/" + d["id"]).json()
    summary.append(
        (
            s["id"],
            len(s["done"]),
            len(s["changes"]),
            len(s["results"]),
            s["ended"],
            hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest(),
        )
    )
print(
    "courses, sessions, results, changes:",
    len(data["courses"]),
    len(summary),
    sum(x[3] for x in summary),
    sum(x[2] for x in summary),
)
assert len(data["courses"]) >= 2 and any(x[2] for x in summary) and any(x[3] for x in summary)
if sys.argv[1] == "before":
    file.write_text(json.dumps(summary))
else:
    assert file.read_text() == json.dumps(summary)
    print("full session checksums match")
