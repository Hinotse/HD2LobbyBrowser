"""Synthetic, explicitly non-joinable rows for screenshots and offline checks."""

import time

from .discovery import core


def sample(planet=None):
    cases = [
        ("Spread Democracy", "Terminids", 9, 2, "AS", 26, 61, True, "Northstar"),
        ("Evacuate High-Value Assets", "Automatons", 10, 3, "AS", 26, 229, False, ""),
        ("Retrieve Valuable Data", "Illuminate", 7, 1, "AS", 26, 324, False, "Satellite"),
        ("Conduct Geological Survey", "Terminids", 6, 2, "AS", 26, 434, False, ""),
        ("Blitz: Search and Destroy", "Automatons", 8, 3, "AS", 26, 539, True, "Polaris"),
        ("Emergency Evacuation", "Illuminate", 10, 2, "AS", 26, 852, False, ""),
        ("Activate Oil Pumps", "Terminids", 5, 2, "OC", 105, 242, False, ""),
        ("Sink the Fleet Carrier", "Automatons", 8, 1, "NA", 162, 429, False, ""),
        ("Retrieve Recon Craft Intel", "Illuminate", 9, 2, "EU", None, 203, False, "Kepler"),
        ("Launch ICBM", "Automatons", 7, 4, "EU", 204, 430, True, "Echo"),
    ]
    worlds = [66, 269, 92, 111, 268, 140, 110, 213, 89, 94]
    rows = []
    for i, (name, faction, d, n, region, ping, age, sos, host) in enumerate(cases):
        m = next((k for k, v in core.MISSION_HASH_EN.items() if v == name), "")
        world = worlds[i] if planet is None else planet
        rows.append(
            {
                "lobby": f"sample-{i}",
                "host": "",
                "host_name": host,
                "mission_name_en": name,
                "mission_name": core.MISSION_HASH.get(m, ""),
                "mission_hash": m,
                "faction": faction,
                "planet": world,
                "planet_name": core.PLANET_NAME[world],
                "diff": d,
                "members": n,
                "limit": 4,
                "region": region,
                "ping": ping,
                "age": age,
                "sos": sos,
                "privacy": 0,
                "session": True,
                "kind": "steam" if host else "cross",
                "map_types": [1 + i % 3],
                "variants": [],
            }
        )
    return {"rooms": rows, "user": "", "at": time.time(), "planets": worlds, "hk": 26}
