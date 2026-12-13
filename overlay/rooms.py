"""Display labels, matching and sort order. No Qt dependency."""

import ctypes
from functools import lru_cache

from .discovery import can_join, core

FRONTS = {"Terminids": "#ffc663", "Automatons": "#ff8176", "Illuminate": "#b5a2ff"}
REGIONS = ["first", "all", "AS", "NA", "EU", "OC", "SA", "ME", "AF"]
SORTS = ["best", "recent", "ping", "hard", "seats", "sos"]
TIMERS = [0, 20, 30, 60, 120]
LANGS = ["en", "tw", "zh"]


@lru_cache(4096)
def traditional(text):
    if not text:
        return ""
    buf = ctypes.create_unicode_buffer(2 * len(text) + 4)
    ok = ctypes.windll.kernel32.LCMapStringW(0x404, 0x4000000, text, -1, buf, len(buf))
    return buf.value if ok else text


class Labels:
    def __init__(self, language):
        self.language = language

    def __call__(self, english, chinese):
        if self.language == "en":
            return english
        return traditional(chinese) if self.language == "tw" else chinese

    def region(self, k):
        return self(core.REGION_EN.get(k, k or "—"), core.REGION_CN.get(k, k or "—"))

    def front(self, k):
        return self(k, core.FACTION_SHORT.get(k, k))

    def planet(self, index):
        name = core.PLANET_NAME.get(index, "—")
        return self(name.title(), core.PLANETS_ZH.get(index) or name)

    def mission(self, r):
        if not r["session"]:
            return self("Aboard ship", "等待任务")
        name = self(
            r["mission_name_en"] or r["mission_name"], r["mission_name"] or r["mission_name_en"]
        )
        return name or self("Unidentified mission", "未知任务")

    def extra(self, r):
        tags = []
        for keys, table in ((r["map_types"], core.ENV_LABELS), (r["variants"], core.VAR_LABELS)):
            labels = [self(table[k][1], table[k][0]) for k in keys if k in table]
            if labels:
                tags.append(" / ".join(labels))
        return "  ·  ".join(tags)

    def host(self, r):
        return r.get("host_name") or ("Steam" if r["kind"] == "steam" else self("Crossplay", "跨平台"))

    def level(self, d):
        if not d:
            return "—"
        return self(core.DIFF_EN[d], core.DIFF_CN[d]).split(" ", 1)[-1]


def search_terms(room):
    values = [
        room.get(k) or ""
        for k in (
            "planet_name",
            "mission_name_en",
            "host_name",
            "faction",
            "mission_hash",
            "region",
            "sector",
        )
    ]
    for lang in ("en", "zh", "tw"):
        t = Labels(lang)
        values.extend(
            [
                t.mission(room),
                t.planet(room["planet"]),
                t.front(room["faction"]),
                t.host(room),
                t.extra(room),
                t.region(room["region"]),
            ]
        )
    if room["sos"]:
        values.append("SOS")
    return " ".join(values).casefold()


def options(d=None):
    d = d if isinstance(d, dict) else {}

    def pick(k, choices, default):
        return d[k] if d.get(k) in choices else default

    levels = d.get("levels")
    return {
        "region": pick("region", REGIONS, "first"),
        "faction": pick("faction", list(FRONTS), ""),
        "planet": pick("planet", list(core.PLANET_NAME), None),
        "levels": [i for i in range(1, 11) if isinstance(levels, list) and i in levels],
        "search": str(d.get("search") or "")[:100],
        "sos": bool(d.get("sos")),
        "joinable": bool(d.get("joinable", True)),
        "steam": bool(d.get("steam")),
        "sort": pick("sort", SORTS, "best"),
        "timer": pick("timer", TIMERS, 30),
    }


def filtered(rooms, f):
    region = f["region"]
    words = f["search"].strip().casefold().split()
    results = [
        r
        for r in rooms
        if (region in ("first", "all") or r["region"] == region)
        and (not f["faction"] or r["faction"] == f["faction"])
        and (f["planet"] is None or r["planet"] == f["planet"])
        and (not f["levels"] or r["diff"] in f["levels"])
        and (not f["sos"] or r["sos"])
        and (not f["joinable"] or can_join(r))
        and (not f["steam"] or r["kind"] == "steam")
        and all(w in r["_terms"] for w in words)
    ]

    def order(r):
        ping = r["ping"] if r["ping"] is not None else 9999
        age = r["age"] if r["age"] is not None else 999999
        priority = region == "first" and r["region"] != "AS"
        rank = {
            "recent": age,
            "ping": ping,
            "hard": -r["diff"],
            "sos": not r["sos"],
            "seats": r["members"] - (r["limit"] or 4),
            "best": not can_join(r),
        }
        return priority, rank[f["sort"]], ping, age, r["lobby"]

    return sorted(results, key=order)


def age_text(age):
    if age is None:
        return "—"
    if age < 60:
        return "<1m"
    if age < 3600:
        return f"{age // 60}m"
    return f"{age // 3600}h {age % 3600 // 60:02d}m"


def mission_icon(r):
    s = r["mission_name_en"].lower()
    for icon, words in [
        ("bolt", ("blitz", "sabotage", "disable")),
        ("flag", ("democracy", "raise", "liberat")),
        ("data", ("data", "intel", "upload", "retriev", "transmission")),
        ("shield", ("defend", "evac", "rescue", "protect")),
        ("arrow", ("launch", "extract", "deliver", "transport")),
        ("pulse", ("survey", "scan", "research", "investigat", "explor")),
        ("target", ("destroy", "eliminat", "eradicate", "take down", "sink", "kill")),
    ]:
        if any(w in s for w in words):
            return icon
    return "diamond"
