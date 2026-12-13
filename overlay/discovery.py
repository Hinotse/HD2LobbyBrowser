"""Read-only V33 Steam queries. Each scan owns a short-lived Steam session."""

import ctypes
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "OrbitHD2"
sys.path.insert(0, str(ROOT / "github发布" / "源码"))
import hd2_lobby_browser as core  # noqa: E402

core.HERE = str(PROFILE)
core.PlanetStats.CACHE = str(PROFILE / "planet_counts.json")


def read(path):
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        return obj if isinstance(obj, dict) else {}
    except (OSError, ValueError):
        return {}


def save(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def relay_times(regions):
    """Cache separately from room data. HK is a reference route, never a host location."""
    meter = core.Latency()
    cache = read(PROFILE / "relays.json")
    now = time.time()
    nodes = {k: meter.pops[k] for k in regions if k in meter.pops}
    nodes["HK"] = [n for n in meter.pops.get("AS", []) if n["id"] == "hkg"]
    missing = {
        k
        for k in nodes
        if not isinstance(cache.get(k), dict)
        or not isinstance(cache[k].get("at"), (float, int))
        or not 0 <= now - cache[k]["at"] < 300
    }

    # A shared ICMP handle can serialize Windows requests. Bound the wait per echo.
    def probe(ip):
        client = core.Icmp()
        if not client.ok:
            return None
        try:
            return client.ping(ip, timeout_ms=650)
        finally:
            client.api.IcmpCloseHandle(client.handle)

    try:
        jobs = {ip: meter.pool.submit(probe, ip) for ip in {n["ip"] for k in missing for n in nodes[k]}}
        for k in missing:
            hits = [jobs[n["ip"]].result() for n in nodes[k]]
            cache[k] = {"at": now, "ms": min((x for x in hits if x is not None), default=None)}
    finally:
        meter.pool.shutdown()
        if meter.icmp.ok:
            meter.icmp.api.IcmpCloseHandle(meter.icmp.handle)
    if missing:
        save(PROFILE / "relays.json", cache)
    return {k: cache[k].get("ms") for k in nodes}


def scan(planet=None):
    PROFILE.mkdir(exist_ok=True, parents=True)
    if not core.steam_running():
        return {"error": "steam"}
    if not core.find_steam_api():
        return {"error": "install"}
    core.STATS = core.PlanetStats()
    core.WAR = core.WarEffects()
    cached = read(PROFILE / "effects.json")
    if isinstance(cached.get("at"), (int, float)) and 0 <= time.time() - cached["at"] < 300:
        core.WAR.planets = {int(i): v for i, v in cached.get("planets", {}).items()}
    else:

        def effects():
            if core.WAR.refresh():
                save(PROFILE / "effects.json", {"at": time.time(), "planets": core.WAR.planets})

        core.threading.Thread(target=effects, daemon=True).start()
    targets = [planet] if planet is not None else None
    if not targets:
        core.STATS.get(block=True)
    steam = core.SteamLobbies()
    if not steam.ok:
        return {"error": "steam", "detail": steam.err}
    try:
        result = steam.search(planets=targets, public_only=True, hide_full=False, hide_nosession=False)
        if not result.get("ok"):
            return {"error": "search", "detail": result.get("error", "")}
        rooms = [r for r in result["rooms"] if r["privacy"] == 0 and r["members"] > 0]
        me = steam.self_lobby().get("lobby", "")
        for r in rooms:
            r.pop("host_entity", None)
            r["mine"] = me == r["lobby"]
    finally:
        steam.shutdown()
    pings = relay_times({r["region"] for r in rooms})
    for r in rooms:
        r["ping"] = pings.get(r["region"])
        r["variants"] = core.WAR.variants(r["planet"])
    return {
        "rooms": rooms,
        "hk": pings.get("HK"),
        "user": result["self"],
        "planets": result["planets"],
        "at": time.time(),
    }


def can_join(room):
    return bool(
        room
        and room["privacy"] == 0
        and room["session"]
        and not room.get("mine")
        and 0 < room["members"] < (room["limit"] or 4)
    )


def join_url(room, user):
    """Never interpolate a host name, user input, or arbitrary URI into a shell command."""
    if not can_join(room):
        raise ValueError("Room is unavailable")
    lobby, host = room["lobby"], room.get("host") or user
    for value in (lobby, host):
        if not re.fullmatch(r"[1-9][0-9]{0,19}", str(value)) or int(value) >= 2**64:
            raise ValueError("Invalid Steam ID")
    return f"steam://joinlobby/{core.APP_ID}/{lobby}/{host}"


def send(result):
    # A windowed PyInstaller build may have no sys.stdout. QProcess still gives
    # the child a Windows pipe, so use that pipe directly in the frozen build.
    data = json.dumps(result, ensure_ascii=False).encode("utf-8")
    if sys.stdout is not None:
        sys.stdout.buffer.write(data)
        sys.stdout.buffer.flush()
        return
    from ctypes import wintypes as wt

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetStdHandle.restype = wt.HANDLE
    kernel.WriteFile.argtypes = [
        wt.HANDLE,
        ctypes.c_char_p,
        wt.DWORD,
        ctypes.POINTER(wt.DWORD),
        wt.LPVOID,
    ]
    out = kernel.GetStdHandle(-11)
    written = wt.DWORD()
    while data:
        if not kernel.WriteFile(out, data, len(data), ctypes.byref(written), None) or not written.value:
            raise ctypes.WinError(ctypes.get_last_error())
        data = data[written.value :]
