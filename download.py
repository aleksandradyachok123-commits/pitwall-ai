import requests
import json
import time
import os

BASE_URL = "https://api.openf1.org/v1"

os.makedirs("data", exist_ok=True)

def get_data(endpoint, params):
    for attempt in range(4):
        response = requests.get(
            f"{BASE_URL}/{endpoint}",
            params=params,
            timeout=60
        )

        if response.status_code == 429:
            time.sleep(5)
            continue

        response.raise_for_status()
        return response.json()

    raise RuntimeError("API rate limit exceeded")


print("Searching for Monza 2024...")

sessions = get_data("sessions", {
    "year": 2024,
    "country_name": "Italy",
    "session_name": "Race"
})

race = next(
    s for s in sessions
    if "monza" in s["circuit_short_name"].lower()
)

session_key = race["session_key"]

print("Race found:", race["circuit_short_name"])
print("Session ID:", session_key)

endpoints = [
    "drivers",
    "laps",
    "position",
    "pit",
    "stints",
    "intervals",
    "weather",
    "race_control"
]

for endpoint in endpoints:
    print(f"Downloading {endpoint}...")

    data = get_data(endpoint, {
        "session_key": session_key
    })

    with open(f"data/{endpoint}.json", "w") as file:
        json.dump(data, file, indent=2)

    print(f"Saved {len(data)} records")

    time.sleep(2)

print("ALL DATA DOWNLOADED SUCCESSFULLY!")