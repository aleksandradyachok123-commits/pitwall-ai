"""PITWALL AI broadcast view.

Live timing tower, interactive track map, pit-window gauge, tyre strategy chart and a
live feed (race control, team radio, posts from X) - all in one animated component.
Run from pitwall-ai: .radio-venv/bin/python pitwall_demo.py
"""

import json
import math
from functools import lru_cache
from pathlib import Path

import sys
if "--render" in sys.argv:
    import pandas as pd

TOTAL_LAPS = 53
CORNER_NAMES = ["Rettifilo", "Roggia", "Lesmo 1", "Lesmo 2", "Ascari", "Parabolica"]
META = {
    "event": "FORMULA 1 · ROUND 16 · 2024",
    "gp": "GRAN PREMIO D'ITALIA",
    "circuit": "AUTODROMO NAZIONALE MONZA · 5.793 KM · 53 LAPS",
    "tz_offset_h": 2,
}


# ---------------------------------------------------------------- helpers

def _load(data_dir, name):
    path = Path(data_dir) / f"{name}.json"
    if not path.exists():
        return pd.DataFrame()
    with open(path) as f:
        return pd.DataFrame(json.load(f))


def _time(series):
    return pd.to_datetime(series, format="mixed", utc=True, errors="coerce")


def _ms(ts):
    return None if ts is None or pd.isna(ts) else int(ts.value // 1_000_000)


def _num(value):
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) else f


def _clean(obj):
    if isinstance(obj, dict):
        return {str(k): _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if hasattr(obj, "item"):
        obj = obj.item()
    if isinstance(obj, float) and math.isnan(obj):
        return None
    return obj


def _snapshot(df, moment):
    if df.empty or moment is None or pd.isna(moment):
        return pd.DataFrame()
    snap = df[df["date"] <= moment].drop_duplicates("driver_number", keep="last")
    return snap.set_index("driver_number")


def _get(df, idx, col):
    if df.empty or idx not in df.index or col not in df.columns:
        return None
    value = df.at[idx, col]
    if isinstance(value, str):
        return value
    return _num(value)


def _flag(value):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return False
    return bool(value)


# ---------------------------------------------------------------- track

# Real Monza outline (lon, lat), from github.com/bacinger/f1-circuits (it-1922.geojson).
# Starts on the main straight, in racing direction.
MONZA_OUTLINE = [[9.281223,45.618975],[9.281692,45.622832],[9.281905,45.624449],[9.281928,45.624515],[9.281994,45.624553],[9.282076,45.624562],[9.282177,45.624553],[9.282272,45.624548],[9.282360,45.624553],[9.282420,45.624586],[9.282467,45.624633],[9.282479,45.624675],[9.282479,45.624722],[9.282147,45.625604],[9.282100,45.625844],[9.282082,45.626061],[9.282106,45.626297],[9.282230,45.627447],[9.282278,45.627635],[9.282337,45.627810],[9.282426,45.627998],[9.282544,45.628201],[9.282680,45.628399],[9.282881,45.628621],[9.283088,45.628804],[9.283367,45.629012],[9.283669,45.629196],[9.284006,45.629365],[9.284367,45.629511],[9.284775,45.629653],[9.285184,45.629752],[9.285634,45.629841],[9.286143,45.629903],[9.286664,45.629936],[9.288694,45.630058],[9.291180,45.630162],[9.291328,45.630171],[9.291405,45.630200],[9.291470,45.630247],[9.291552,45.630450],[9.291588,45.630506],[9.291647,45.630544],[9.291748,45.630567],[9.292085,45.630610],[9.292452,45.630666],[9.292973,45.630784],[9.295299,45.631331],[9.295500,45.631364],[9.295690,45.631364],[9.295873,45.631340],[9.296003,45.631303],[9.296128,45.631251],[9.296246,45.631194],[9.296394,45.631081],[9.296477,45.630992],[9.296536,45.630883],[9.296566,45.630761],[9.296666,45.629988],[9.296856,45.628668],[9.296850,45.628550],[9.296820,45.628474],[9.296773,45.628408],[9.296696,45.628361],[9.296554,45.628295],[9.295033,45.627720],[9.293796,45.627235],[9.293026,45.626938],[9.292653,45.626787],[9.292233,45.626580],[9.291931,45.626419],[9.291671,45.626259],[9.290321,45.625448],[9.289363,45.624840],[9.287338,45.623596],[9.286119,45.622846],[9.285953,45.622728],[9.285888,45.622653],[9.285876,45.622578],[9.285876,45.622488],[9.285918,45.622290],[9.285930,45.622182],[9.285930,45.622026],[9.285912,45.621941],[9.285864,45.621833],[9.285793,45.621706],[9.285675,45.621578],[9.285515,45.621446],[9.285332,45.621338],[9.285184,45.621258],[9.285107,45.621196],[9.285048,45.621112],[9.284994,45.620956],[9.284870,45.620244],[9.284740,45.619485],[9.283734,45.612679],[9.283692,45.612434],[9.283651,45.612320],[9.283568,45.612203],[9.283455,45.612108],[9.283325,45.612023],[9.283142,45.611939],[9.282941,45.611887],[9.282710,45.611858],[9.282514,45.611868],[9.282331,45.611896],[9.282118,45.611953],[9.281911,45.612019],[9.281757,45.612094],[9.281573,45.612193],[9.281366,45.612349],[9.281224,45.612490],[9.281100,45.612641],[9.280993,45.612820],[9.280893,45.613018],[9.280816,45.613221],[9.280780,45.613395],[9.280739,45.613659],[9.280733,45.613923],[9.280727,45.614173],[9.280709,45.614668],[9.280697,45.615102],[9.280709,45.615573],[9.280786,45.616190],[9.281076,45.618142]]


def _outline_metres():
    import numpy as np
    pts = np.array(MONZA_OUTLINE, dtype=float)
    lat0 = np.radians(pts[:, 1].mean())
    x = (pts[:, 0] - pts[:, 0].mean()) * 111320 * np.cos(lat0)
    y = (pts[:, 1] - pts[:, 1].mean()) * 110540
    return np.column_stack([x, y])


def _resample(points, n):
    import numpy as np
    closed = np.vstack([points, points[:1]])
    seg = np.hypot(*np.diff(closed, axis=0).T)
    dist = np.concatenate([[0], np.cumsum(seg)])
    t = np.linspace(0, dist[-1], n, endpoint=False)
    return np.column_stack([np.interp(t, dist, closed[:, 0]), np.interp(t, dist, closed[:, 1])])


def _align_to_outline(points):
    """Rotate (and mirror if needed) GPS points so the layout matches the real, north-up map."""
    import numpy as np
    pts = np.asarray(points, dtype=float)
    centre = pts.mean(axis=0)
    a = _resample(pts - centre, 240)
    b = _resample(_outline_metres(), 240)
    a_c = (a[:, 0] + 1j * a[:, 1]); a_c /= np.sqrt((abs(a_c) ** 2).mean())
    b_c = (b[:, 0] + 1j * b[:, 1]); b_c -= b_c.mean(); b_c /= np.sqrt((abs(b_c) ** 2).mean())
    best = None
    for mirror in (False, True):
        src = np.conj(a_c) if mirror else a_c
        for direction in (1, -1):
            tgt = b_c[::direction]
            for shift in range(len(tgt)):
                z = np.vdot(src, np.roll(tgt, shift))
                if best is None or abs(z) > best[0]:
                    best = (abs(z), mirror, z / abs(z))
    _, mirror, rot = best
    p = (pts[:, 0] - centre[0]) + 1j * (pts[:, 1] - centre[1])
    if mirror:
        p = np.conj(p)
    p = p * rot
    return [(float(v.real), float(v.imag)) for v in p]



def _track(data_dir, laps):
    path = Path(data_dir) / "track.json"
    ref_driver, ref_lap, raw, from_gps = None, None, [], False
    if path.exists():
        with open(path) as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            ref_driver, ref_lap, raw = raw.get("driver"), raw.get("lap"), raw.get("pts", [])

    pts = []
    for p in raw:
        x, y = (p["x"], p["y"]) if isinstance(p, dict) else (p[0], p[1])
        if not pts or (x, y) != pts[-1]:
            pts.append((float(x), float(y)))
    if len(pts) >= 50:
        from_gps = True
        try:
            pts = _align_to_outline(pts)
        except Exception:
            pass
    else:
        pts = [tuple(p) for p in _resample(_outline_metres(), 420)]
    # lay the circuit horizontally: long axis left-right, main straight along the bottom
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    syy = sum((p[1] - my) ** 2 for p in pts)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
    ang = -0.5 * math.atan2(2 * sxy, sxx - syy)
    c, s_ = math.cos(ang), math.sin(ang)
    pts = [((x - mx) * c - (y - my) * s_, (x - mx) * s_ + (y - my) * c) for x, y in pts]
    head = pts[: max(len(pts) // 25, 3)]
    if sum(p[1] for p in head) / len(head) > 0:  # start straight is on top -> flip 180°
        pts = [(-x, -y) for x, y in pts]

    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
    scale = 900 / max(max_x - min_x, max_y - min_y)
    norm = [[round(60 + (x - min_x) * scale, 1), round(60 + (max_y - y) * scale, 1)] for x, y in pts]
    w = round((max_x - min_x) * scale + 120, 1)
    h = round((max_y - min_y) * scale + 120, 1)
    n = len(norm)

    # Reference lap: time and sectors (to turn GPS spacing into km/h and draw sectors)
    lap_time, sectors = 81.5, None
    if ref_driver is not None and ref_lap is not None and not laps.empty:
        row = laps[(laps["driver_number"] == ref_driver) & (laps["lap_number"] == ref_lap)]
        if not row.empty:
            r = row.iloc[0]
            lap_time = _num(r.get("lap_duration")) or lap_time
            s1, s2 = _num(r.get("duration_sector_1")), _num(r.get("duration_sector_2"))
            if s1 and s2:
                sectors = [round(s1 / lap_time, 4), round((s1 + s2) / lap_time, 4)]

    step = [math.dist(norm[i], norm[(i + 1) % n]) for i in range(n)]
    metres_per_unit = 5793 / sum(step)
    dt = lap_time / n
    k = 2
    smooth = [sum(step[(i + j) % n] for j in range(-k, k + 1)) / (2 * k + 1) for i in range(n)]
    kmh = [round(s * metres_per_unit / dt * 3.6) for s in smooth]

    # Samples are evenly spaced in time: local speed minimum = corner apex
    k2 = 4
    slow = [sum(step[(i + j) % n] for j in range(-k2, k2 + 1)) for i in range(n)]
    minima = [i for i in range(n) if all(slow[i] <= slow[(i + j) % n] for j in range(-8, 9) if j)]
    minima.sort(key=lambda i: slow[i])
    chosen = []
    for i in minima:
        if all(min(abs(i - c), n - abs(i - c)) > n * 0.05 for c in chosen):
            chosen.append(i)
        if len(chosen) == len(CORNER_NAMES):
            break
    corners = []
    if len(chosen) == len(CORNER_NAMES):
        chosen.sort()
        corners = [{"name": name, "i": i, "kmh": min(kmh[(i + j) % n] for j in range(-4, 5))}
                   for name, i in zip(CORNER_NAMES, chosen)]

    if not from_gps:
        return {"pts": norm, "w": w, "h": h, "corners": [], "spd": None, "vmin": 0, "vmax": 0,
                "sec": [0.333, 0.667]}
    return {
        "pts": norm, "w": w, "h": h, "corners": corners, "spd": kmh,
        "vmin": min(kmh), "vmax": max(kmh), "sec": sectors or [0.333, 0.667],
    }


# ---------------------------------------------------------------- payload

def build_payload(data_dir="data", total_laps=TOTAL_LAPS):
    drivers = _load(data_dir, "drivers").drop_duplicates("driver_number")
    laps = _load(data_dir, "laps")
    positions = _load(data_dir, "position")
    intervals = _load(data_dir, "intervals")
    stints = _load(data_dir, "stints")
    pits = _load(data_dir, "pit")
    race_control = _load(data_dir, "race_control")
    weather = _load(data_dir, "weather")
    radio = _load(data_dir, "team_radio")
    social = _load(data_dir, "social")

    for col in ("duration_sector_1", "duration_sector_2", "duration_sector_3", "st_speed", "is_pit_out_lap"):
        if col not in laps.columns:
            laps[col] = None

    laps["date_start"] = _time(laps["date_start"])
    laps["finish"] = laps["date_start"] + pd.to_timedelta(laps["lap_duration"], unit="s")
    for df in (positions, intervals, race_control, weather, radio):
        if not df.empty:
            df["date"] = _time(df["date"])
            df.sort_values("date", inplace=True)

    starts = laps.groupby("lap_number")["date_start"].min()
    cutoffs = laps.groupby("lap_number")["finish"].min().fillna(starts.shift(-1))
    cutoffs = cutoffs.reindex(range(1, total_laps + 1))

    numbers = [int(n) for n in drivers["driver_number"]]
    info = {
        int(r["driver_number"]): {
            "code": r.get("name_acronym") or str(r["driver_number"]),
            "name": r.get("full_name") or r.get("broadcast_name") or "",
            "team": r.get("team_name") or "",
            "colour": (r.get("team_colour") or "8a94a7").lstrip("#"),
        }
        for _, r in drivers.iterrows()
    }

    pit_list = []
    if not pits.empty:
        for _, p in pits.iterrows():
            lap_no = _num(p.get("lap_number"))
            if lap_no is not None:
                pit_list.append({"d": int(p["driver_number"]), "lap": int(lap_no), "dur": _num(p.get("pit_duration"))})
    pit_laps = {(p["d"], p["lap"]) for p in pit_list}

    last_lap = laps.groupby("driver_number")["lap_number"].max().to_dict()
    times = {n: [None] * total_laps for n in numbers}
    secs = {n: [[None, None, None] for _ in range(total_laps)] for n in numbers}
    speed = {n: [None] * total_laps for n in numbers}
    clean = {n: [False] * total_laps for n in numbers}
    for _, r in laps.iterrows():
        n, lap_no = int(r["driver_number"]), int(r["lap_number"])
        if n not in times or not 1 <= lap_no <= total_laps:
            continue
        i = lap_no - 1
        times[n][i] = _num(r["lap_duration"])
        secs[n][i] = [_num(r["duration_sector_1"]), _num(r["duration_sector_2"]), _num(r["duration_sector_3"])]
        speed[n][i] = _num(r["st_speed"])
        clean[n][i] = bool(
            times[n][i] and 60 < times[n][i] < 130 and not _flag(r["is_pit_out_lap"])
            and (n, lap_no) not in pit_laps and lap_no > 1
        )

    grid = {}
    if not positions.empty:
        first = positions.drop_duplicates("driver_number", keep="first")
        grid = {int(r["driver_number"]): int(r["position"]) for _, r in first.iterrows()}

    tyre = {n: {} for n in numbers}
    stint_list = []
    if not stints.empty:
        for _, s in stints.iterrows():
            n = int(s["driver_number"])
            start = int(_num(s["lap_start"]) or 1)
            end = int(_num(s["lap_end"]) or total_laps)
            age0 = int(_num(s.get("tyre_age_at_start")) or 0)
            compound = s.get("compound") or "UNKNOWN"
            stint_list.append({"d": n, "c": compound, "s": start, "e": end})
            for lap_no in range(start, end + 1):
                tyre.setdefault(n, {})[lap_no] = (compound, lap_no - start + age0 + 1)

    inf = float("inf")
    best_sec, best_lap = [inf, inf, inf], inf
    pb_sec = {n: [inf, inf, inf] for n in numbers}
    pb_lap = {n: inf for n in numbers}
    fastest = None

    def colour_code(value, overall, personal):
        if value is None:
            return None
        if value <= overall + 1e-9:
            return "p"
        if value <= personal + 1e-9:
            return "g"
        return "y"

    frames = []
    for lap_no in range(1, total_laps + 1):
        i = lap_no - 1
        for n in numbers:
            if not clean[n][i]:
                continue
            t = times[n][i]
            if t < pb_lap[n]:
                pb_lap[n] = t
            if t < best_lap:
                best_lap = t
                fastest = {"d": n, "t": t, "lap": lap_no}
            for k in range(3):
                v = secs[n][i][k]
                if v:
                    pb_sec[n][k] = min(pb_sec[n][k], v)
                    best_sec[k] = min(best_sec[k], v)

        moment = cutoffs.get(lap_no)
        pos_snap = _snapshot(positions, moment)
        gap_snap = _snapshot(intervals, moment)

        rows = []
        for n in numbers:
            running = last_lap.get(n, 0) >= lap_no or last_lap.get(n, 0) >= total_laps - 3
            compound, age = tyre.get(n, {}).get(lap_no, (None, None))
            ok = clean[n][i]
            rows.append({
                "d": n,
                "pos": _get(pos_snap, n, "position"),
                "gap": _get(gap_snap, n, "gap_to_leader"),
                "int": _get(gap_snap, n, "interval"),
                "tyre": compound,
                "age": age,
                "last": times[n][i],
                "lc": colour_code(times[n][i] if ok else None, best_lap, pb_lap[n]) or ("y" if times[n][i] else None),
                "s": secs[n][i],
                "sc": [colour_code(secs[n][i][k] if ok else None, best_sec[k], pb_sec[n][k]) or ("y" if secs[n][i][k] else None) for k in range(3)],
                "on": bool(running),
            })
        rows.sort(key=lambda r: (not r["on"], r["pos"] if r["pos"] is not None else 99))

        leader = rows[0]["d"] if rows else None
        leader_lap = times.get(leader, [None] * total_laps)[i] if leader else None
        if not leader_lap or not 60 < leader_lap < 130:
            recent = [t for t in times.get(leader, []) if t and 60 < t < 130]
            leader_lap = recent[-1] if recent else 82.0

        prev = 0.0
        for j, r in enumerate(rows):
            r["pos"] = int(r["pos"]) if r["pos"] is not None else j + 1
            if j == 0:
                r["gap"], r["int"], r["gn"] = 0, 0, 0.0
                continue
            g = r["gap"] if isinstance(r["gap"], float) else None
            if g is None:
                iv = r["int"] if isinstance(r["int"], float) else None
                if isinstance(r["gap"], str) and "LAP" in r["gap"].upper():
                    laps_down = _num("".join(ch for ch in r["gap"] if ch.isdigit())) or 1
                    g = max(prev + 0.5, laps_down * leader_lap)
                else:
                    g = prev + (iv if iv is not None else 1.5)
            r["gn"] = round(max(g, prev), 3)
            prev = r["gn"]

        w = {}
        if not weather.empty and moment is not None and not pd.isna(moment):
            wnow = weather[weather["date"] <= moment].tail(1)
            if not wnow.empty:
                row = wnow.iloc[0]
                w = {
                    "air": _num(row.get("air_temperature")),
                    "track": _num(row.get("track_temperature")),
                    "hum": _num(row.get("humidity")),
                    "wind": _num(row.get("wind_speed")),
                    "rain": bool(_num(row.get("rainfall")) or 0),
                }

        frames.append({
            "lap": lap_no, "ms": _ms(moment), "rows": rows, "leaderLap": leader_lap,
            "fl": dict(fastest) if fastest else None, "w": w,
            "bs": [None if v == inf else v for v in best_sec],
        })

    rc_list = []
    if not race_control.empty:
        for _, r in race_control.iterrows():
            rc_list.append({
                "ms": _ms(r["date"]), "lap": _num(r.get("lap_number")),
                "cat": r.get("category"), "flag": r.get("flag"),
                "scope": r.get("scope"), "sector": _num(r.get("sector")),
                "msg": r.get("message") or "",
            })

    radio_list = []
    if not radio.empty:
        for _, r in radio.iterrows():
            if r.get("recording_url"):
                radio_list.append({"ms": _ms(r["date"]), "d": int(r["driver_number"]), "url": r["recording_url"]})

    social_list = []
    if not social.empty:
        for _, r in social.iterrows():
            ts = _time(pd.Series([r.get("time_utc")])).iloc[0]
            if pd.isna(ts):
                continue
            social_list.append({
                "ms": _ms(ts), "author": r.get("author") or "", "handle": r.get("handle") or "",
                "role": (r.get("role") or "journalist").lower(), "text": r.get("text") or "",
                "url": r.get("url") or "",
            })

    return _clean({
        "meta": META, "total": total_laps, "drivers": info, "frames": frames,
        "times": times, "secs": secs, "speed": speed, "clean": clean, "grid": grid,
        "stints": stint_list, "pits": pit_list, "rc": rc_list,
        "radio": radio_list, "social": social_list, "track": _track(data_dir, laps),
    })


@lru_cache(maxsize=4)
def _cached_payload(data_dir, signature):
    return build_payload(data_dir)


def build_html(payload, start_lap=1, focus_code=None):
    focus = None
    for num, d in payload["drivers"].items():
        if d["code"] == focus_code:
            focus = int(num)
    data = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    return (
        TEMPLATE.replace("__PAYLOAD__", data)
        .replace("__START__", str(int(start_lap)))
        .replace("__FOCUS__", json.dumps(focus))
    )


def render_broadcast(start_lap=1, focus=None, data_dir="data", height=1070):
    import streamlit.components.v1 as components

    files = sorted(Path(data_dir).glob("*.json"))
    signature = tuple((f.name, f.stat().st_mtime) for f in files)
    payload = _cached_payload(str(data_dir), signature)
    components.html(build_html(payload, start_lap, focus), height=height, scrolling=False)


# ---------------------------------------------------------------- template

TEMPLATE = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:ital,wght@0,500;0,600;0,700;0,800;0,900;1,800;1,900&family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;700;800&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#040506; --p1:#0c0e12; --p2:#08090c; --line:#1a1d24; --line2:#272c36; --txt:#f4f5f7; --mute:#7d8696; --dim:#4b5262;
  --red:#e10600; --red2:#ff2b36; --purple:#b35cff; --green:#00d66f; --yellow:#f5c518; --cyan:#22c8ff; --amber:#ff9d00;
  --mono:'JetBrains Mono',monospace; --cond:'Barlow Condensed',sans-serif; --ui:'Inter',sans-serif;
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:var(--bg);color:var(--txt);font-family:var(--ui);overflow:hidden;-webkit-font-smoothing:antialiased}
body{
  background:
    radial-gradient(900px 500px at 50% -200px, rgba(225,6,0,.10), transparent 70%),
    repeating-linear-gradient(135deg, rgba(255,255,255,.012) 0 2px, transparent 2px 6px),
    var(--bg);
  padding:6px;
}
.app{display:grid;grid-template-rows:70px 28px 1fr;gap:8px;height:100%}
.body{display:grid;grid-template-columns:462px minmax(0,1fr) 336px;gap:8px;min-height:0}
.col{display:grid;gap:8px;min-height:0}
.center{grid-template-rows:440px minmax(0,1fr)}
.right{grid-template-rows:456px minmax(0,1fr)}

/* ---------- panels ---------- */
.panel{position:relative;display:flex;flex-direction:column;min-height:0;overflow:hidden;border-radius:10px;
  background:linear-gradient(180deg,var(--p1),var(--p2));border:1px solid var(--line);
  box-shadow:0 1px 0 rgba(255,255,255,.04) inset,0 24px 48px -20px rgba(0,0,0,.9)}
.panel::after{content:"";position:absolute;inset:0;pointer-events:none;border-radius:10px;
  background:linear-gradient(110deg,transparent 35%,rgba(255,255,255,.045) 48%,transparent 60%);background-size:260% 100%;background-position:130% 0;transition:background-position 1.2s ease}
.panel:hover::after{background-position:-30% 0}
.ph{flex:none;height:34px;display:flex;align-items:center;gap:10px;padding:0 10px 0 12px;border-bottom:1px solid var(--line);
  background:linear-gradient(180deg,rgba(255,255,255,.03),transparent)}
.ph .lbl{white-space:nowrap;flex:none;display:flex;align-items:center;gap:8px;font-family:var(--cond);font-weight:800;font-size:15px;letter-spacing:2.2px;text-transform:uppercase}
.ph .lbl::before{content:"";width:3px;height:14px;background:var(--red);border-radius:1px;box-shadow:0 0 10px var(--red)}
.ph .sub{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0;font-size:10.5px;color:var(--mute);letter-spacing:.6px;font-weight:500}
.ph .sp{flex:1}
.live{display:inline-flex;align-items:center;gap:5px;font-family:var(--cond);font-weight:800;font-size:11px;letter-spacing:1.5px;color:var(--red2)}
.live i{width:6px;height:6px;border-radius:50%;background:var(--red2);animation:pulse 1.4s infinite}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(255,43,54,.8)}100%{box-shadow:0 0 0 8px rgba(255,43,54,0)}}
.seg{display:flex;background:#06070a;border:1px solid var(--line2);border-radius:6px;padding:2px;gap:2px}
.seg div{font-family:var(--cond);font-weight:800;font-size:11.5px;letter-spacing:.8px;padding:3px 7px;border-radius:4px;color:var(--mute);cursor:pointer;transition:all .18s;white-space:nowrap}
.seg div:hover{color:#fff;background:#151922}
.seg div.on{background:#fff;color:#000}
.seg div b{font-family:var(--mono);font-size:10px;opacity:.6;margin-left:3px}
.ib{white-space:nowrap;height:24px;min-width:24px;padding:0 6px;border-radius:5px;border:1px solid var(--line2);background:#0f1218;color:#cfd4dc;font:700 12px var(--ui);cursor:pointer;transition:all .15s}
.ib:hover{background:#1a1f29;color:#fff;transform:translateY(-1px)}
.ib.on{background:var(--red);border-color:var(--red);color:#fff;box-shadow:0 0 14px rgba(225,6,0,.5)}

/* ---------- header ---------- */
.top{display:grid;grid-template-columns:auto auto auto 1fr auto auto;min-width:0;align-items:center;gap:0;padding:0;border-radius:10px;overflow:hidden;
  background:linear-gradient(180deg,#0f1116,#08090c);border:1px solid var(--line);position:relative}
.top::before{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;background:linear-gradient(180deg,#009246 0 33.3%,#f4f5f0 33.3% 66.6%,#ce2b37 66.6%)}
.brand{padding:0 22px 0 20px;height:100%;display:flex;flex-direction:column;justify-content:center;border-right:1px solid var(--line)}
.ev{font-family:var(--cond);font-weight:700;letter-spacing:2.5px;font-size:11.5px;color:var(--mute);white-space:nowrap}
.ev b{color:var(--red2)}
.gp{font-family:var(--cond);font-weight:900;font-style:italic;font-size:25px;letter-spacing:.5px;line-height:1.02;white-space:nowrap}
.cir{font-size:10.5px;color:var(--mute);letter-spacing:1px;white-space:nowrap}
.cell{height:100%;display:flex;flex-direction:column;justify-content:center;padding:0 16px;border-right:1px solid var(--line)}
.cell .k{font-family:var(--cond);font-weight:700;font-size:11px;letter-spacing:2px;color:var(--mute)}
.lapv{font-family:var(--mono);font-weight:800;font-size:34px;line-height:1;white-space:nowrap}
.lapv small{font-size:16px;color:var(--mute);font-weight:500}
.flip{animation:flip .45s ease}
@keyframes flip{0%{transform:translateY(-40%);opacity:0;color:var(--red2)}100%{transform:none;opacity:1}}
.status{display:inline-flex;align-items:center;gap:8px;margin-top:3px;font-family:var(--cond);font-weight:900;font-style:italic;letter-spacing:1.8px;font-size:18px;color:var(--green);white-space:nowrap}
.status .fl{width:20px;height:13px;border-radius:2px;background:currentColor;box-shadow:0 0 14px currentColor;animation:wave 1.5s ease-in-out infinite}
@keyframes wave{50%{transform:skewY(-9deg) scaleX(.9)}}
.wx{display:flex;gap:18px;padding:0 18px;justify-self:end}
.wx div{display:flex;flex-direction:column;align-items:flex-start}
.wx b{font-family:var(--mono);font-size:16px;font-weight:700}
.wx span{font-family:var(--cond);font-weight:700;letter-spacing:1.6px;font-size:10.5px;color:var(--mute)}
.ctrl{display:flex;gap:6px;align-items:center;padding:0 12px;border-left:1px solid var(--line);height:100%}
.btn{height:36px;min-width:36px;padding:0 11px;border-radius:7px;border:1px solid var(--line2);background:#12151c;color:var(--txt);
  font-family:var(--cond);font-weight:800;font-size:15px;letter-spacing:1px;cursor:pointer;transition:transform .12s,background .2s,box-shadow .2s}
.btn:hover{background:#1b202a;transform:translateY(-2px);box-shadow:0 8px 18px rgba(0,0,0,.5)}
.btn:active{transform:scale(.94)}
.btn.play{min-width:96px;background:linear-gradient(180deg,#ff2b36,#c00008);border-color:#ff4b54;box-shadow:0 6px 22px rgba(225,6,0,.45),inset 0 1px 0 rgba(255,255,255,.25)}
.btn.play:hover{filter:brightness(1.12)}

/* ---------- timeline ---------- */
.timeline{display:flex;align-items:center;gap:12px;padding:0 6px}
.timeline .tl{font-family:var(--cond);font-weight:800;font-size:11.5px;letter-spacing:2px;color:var(--mute);white-space:nowrap}
.track-wrap{position:relative;flex:1;height:22px}
input[type=range]{-webkit-appearance:none;appearance:none;width:100%;height:22px;background:transparent;position:relative;z-index:2;cursor:pointer}
input[type=range]::-webkit-slider-runnable-track{height:4px;border-radius:3px;background:linear-gradient(90deg,#fff var(--p),#1b1f28 var(--p))}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:16px;height:16px;margin-top:-6px;border-radius:50%;background:var(--red2);border:3px solid #fff;box-shadow:0 0 0 5px rgba(255,43,54,.22),0 0 16px rgba(255,43,54,.9)}
input[type=range]::-moz-range-track{height:4px;border-radius:3px;background:#1b1f28}
input[type=range]::-moz-range-progress{height:4px;background:#fff}
.marks{position:absolute;left:8px;right:8px;top:0;bottom:0;pointer-events:none;z-index:3}
.mark{position:absolute;top:3px;width:2px;height:16px;margin-left:-1px;border-radius:1px;background:var(--red2);box-shadow:0 0 8px var(--red2)}
.mark.sc{background:var(--amber);box-shadow:0 0 8px var(--amber)}

/* ---------- timing tower ---------- */
.thead,.row{display:grid;grid-template-columns:30px 4px minmax(62px,1fr) 70px 76px 92px 42px 22px;align-items:center;column-gap:6px}
.thead{flex:none;height:24px;padding:0 10px 0 8px;font-family:var(--cond);font-weight:700;font-size:10.5px;letter-spacing:1.4px;color:var(--dim);border-bottom:1px solid var(--line)}
.thead .r,.row .r{text-align:right}
.thead .c3{display:grid;grid-template-columns:repeat(3,1fr);text-align:center}
.rows{position:relative;flex:1;margin:4px 4px 4px 4px}
.row{position:absolute;left:0;right:0;height:38px;padding:0 6px 0 4px;border-radius:6px;cursor:pointer;
  transition:transform .75s cubic-bezier(.65,0,.25,1),background .25s,opacity .4s}
.row:nth-child(odd){background:rgba(255,255,255,.012)}
.row:hover{background:rgba(255,255,255,.05)}
.row .p{height:30px;display:flex;align-items:center;justify-content:center;font-family:var(--mono);font-weight:800;font-size:14px;color:#fff;background:#151820;border-radius:5px}
.row.lead .p{background:#fff;color:#000;box-shadow:0 0 16px rgba(255,255,255,.25)}
.row .stp{height:26px;border-radius:2px}
.row .drv{display:flex;flex-direction:column;justify-content:center;min-width:0}
.row .cd{font-family:var(--cond);font-weight:800;font-size:19px;letter-spacing:1.2px;line-height:1;display:flex;align-items:center;gap:6px}
.row .tn{font-size:9.5px;color:var(--mute);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;letter-spacing:.3px;margin-top:2px}
.dlt{font-family:var(--mono);font-size:9.5px;font-weight:700;padding:1px 3px;border-radius:3px}
.dlt.up{color:var(--green);background:rgba(0,214,111,.12)}.dlt.dn{color:var(--red2);background:rgba(255,43,54,.12)}
.row .gv{font-family:var(--mono);font-size:13px;font-weight:500;text-align:right;white-space:nowrap}
.row .gv .drs{display:block;font-family:var(--cond);font-weight:800;font-size:9.5px;letter-spacing:1px;color:var(--green)}
.row .lt{font-family:var(--mono);font-size:13px;font-weight:700;text-align:right}
.c-p{color:var(--purple)!important;text-shadow:0 0 10px rgba(179,92,255,.6)}.c-g{color:var(--green)!important}.c-y{color:#e9ecf1}
.secs{display:grid;grid-template-columns:repeat(3,1fr);gap:4px}
.sc{display:flex;flex-direction:column;align-items:center;gap:3px}
.sc b{font-family:var(--mono);font-size:9.5px;font-weight:500;color:#aab2c0}
.sc i{display:block;width:100%;height:5px;border-radius:3px;background:#262b35}
.sc i.p{background:var(--purple);box-shadow:0 0 8px var(--purple)}.sc i.g{background:var(--green)}.sc i.y{background:#3b414d}
.row .ty{display:flex;align-items:center;gap:4px;font-family:var(--mono);font-size:11px;color:var(--mute)}
.tyre{display:inline-flex;align-items:center;justify-content:center;width:20px;height:20px;border-radius:50%;border:3px solid;font-family:var(--cond);font-weight:900;font-size:10px;background:#050608;flex:none}
.row .pt{font-family:var(--mono);font-size:12px;text-align:center;color:var(--mute)}
.row .pt.in{color:#000;background:#fff;border-radius:3px;font-family:var(--cond);font-weight:900;font-size:11px;animation:blink .8s steps(2) infinite}
@keyframes blink{50%{opacity:.3}}
.row.me{background:linear-gradient(90deg,color-mix(in srgb,var(--tc) 34%,transparent),color-mix(in srgb,var(--tc) 6%,transparent))!important;box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--tc) 60%,transparent)}
.row.out{opacity:.32}
.row.flash-up{animation:fup 1.6s ease}.row.flash-dn{animation:fdn 1.6s ease}
@keyframes fup{0%,35%{background:rgba(0,214,111,.28)}}
@keyframes fdn{0%,35%{background:rgba(255,43,54,.24)}}
.fl-dot{width:7px;height:7px;border-radius:50%;background:var(--purple);box-shadow:0 0 8px var(--purple)}

/* ---------- map ---------- */
.mapbox{position:relative;flex:1;min-height:0}
.mapbox svg{position:absolute;inset:0;width:100%;height:100%;cursor:grab}
.mapbox svg:active{cursor:grabbing}
.tk-glow{fill:none;stroke:rgba(255,255,255,.06);stroke-width:34;stroke-linejoin:round;filter:blur(10px)}
.tk-edge{fill:none;stroke:#1f242e;stroke-width:24;stroke-linejoin:round}
.tk-asph{fill:none;stroke:#0d1015;stroke-width:18;stroke-linejoin:round}
.tk-flow{fill:none;stroke:rgba(255,255,255,.55);stroke-width:1.4;stroke-dasharray:10 14;animation:flow 1.8s linear infinite}
@keyframes flow{to{stroke-dashoffset:-48}}
.cn text{font-family:var(--cond);font-weight:800;font-size:22px;letter-spacing:1px;fill:#e6e9ee;paint-order:stroke;stroke:#040506;stroke-width:5px}
.cn text.kmh{font-family:var(--mono);font-weight:500;font-size:16px;fill:#8d96a6;letter-spacing:0}
.cn circle{fill:#040506;stroke:#fff;stroke-width:1.6}
.car{cursor:pointer}
.car .dot{stroke:#fff;stroke-width:2}
.car .tag rect{fill:#07080b;stroke-width:1.2}
.car .tag text{font-family:var(--cond);font-weight:800;font-size:13px;fill:#fff;letter-spacing:.6px}
.car .ring{fill:none;stroke-width:2;opacity:0}
.car.me .ring{opacity:1;animation:ring 1.3s ease-out infinite}
@keyframes ring{0%{r:9;opacity:.95}100%{r:30;opacity:0}}
.trail{fill:none;stroke-linecap:round;stroke-linejoin:round}
.ov{position:absolute;z-index:6;background:rgba(6,7,10,.86);border:1px solid var(--line2);border-radius:8px;padding:7px 10px;backdrop-filter:blur(6px);pointer-events:none}
.ov .k{font-family:var(--cond);font-weight:800;font-size:10.5px;letter-spacing:1.8px;color:var(--mute)}
.ov .v{font-family:var(--cond);font-weight:800;font-size:17px;letter-spacing:.8px;white-space:nowrap}
.ov .v span{font-family:var(--mono);font-size:13px;font-weight:700}
#ovBattle{left:10px;top:10px;border-left:3px solid var(--red2)}
#ovFL{right:10px;bottom:10px;border-left:3px solid var(--purple)}
#ovLegend{left:10px;bottom:10px;width:190px}
.grad{height:6px;border-radius:3px;margin:5px 0 3px;background:linear-gradient(90deg,#ff2b55,#ff4fa0,#a66bff,#4f8cff,#22c8ff)}
.gl{display:flex;justify-content:space-between;font-family:var(--mono);font-size:10px;color:var(--mute)}
.secl{display:flex;gap:10px;margin-top:5px;font-family:var(--cond);font-weight:800;font-size:12px}
.secl i{display:inline-block;width:14px;height:4px;border-radius:2px;margin-right:4px;vertical-align:2px}
.tip{position:fixed;pointer-events:none;z-index:50;min-width:190px;padding:10px 12px;border-radius:9px;background:rgba(6,7,10,.96);
  border:1px solid var(--line2);box-shadow:0 18px 40px rgba(0,0,0,.7);font-size:12px;opacity:0;transform:translateY(6px);transition:opacity .15s,transform .15s}
.tip.show{opacity:1;transform:none}
.tip .tc{font-family:var(--cond);font-weight:900;font-style:italic;font-size:22px;line-height:1}
.tip .tn{color:var(--mute);margin:2px 0 7px;font-size:11px}
.tip .g{display:grid;grid-template-columns:auto auto;gap:3px 14px;font-family:var(--mono);font-size:11.5px}
.tip .g span{color:var(--mute);font-family:var(--cond);font-weight:700;letter-spacing:1px;font-size:11px}
.toasts{position:absolute;left:50%;top:10px;transform:translateX(-50%);display:flex;flex-direction:column;gap:6px;align-items:center;z-index:15;pointer-events:none}
.toast{display:flex;align-items:stretch;border-radius:6px;overflow:hidden;background:rgba(6,7,10,.95);border:1px solid var(--line2);
  font-family:var(--cond);font-weight:800;font-size:16px;letter-spacing:1px;white-space:nowrap;box-shadow:0 12px 30px rgba(0,0,0,.6),0 0 26px color-mix(in srgb,var(--c) 30%,transparent);
  animation:tin .4s cubic-bezier(.2,1.4,.4,1)}
.toast .k{display:flex;align-items:center;padding:0 10px;background:var(--c);color:#000;font-size:11.5px;letter-spacing:1.8px}
.toast .m{padding:6px 14px}
.toast.out{animation:tout .4s ease forwards}
@keyframes tin{from{transform:translateY(-14px) scale(.9);opacity:0}}
@keyframes tout{to{transform:translateY(-10px);opacity:0}}
.banner{position:absolute;left:0;right:0;top:44%;height:60px;display:flex;align-items:center;justify-content:center;z-index:14;pointer-events:none;
  font-family:var(--cond);font-weight:900;font-style:italic;font-size:38px;letter-spacing:7px;color:#000;opacity:0}
.banner.show{animation:ban 3.2s ease forwards}
@keyframes ban{0%{opacity:0;clip-path:inset(0 100% 0 0)}12%{opacity:1;clip-path:inset(0)}80%{opacity:1;clip-path:inset(0)}100%{opacity:0;clip-path:inset(0 0 0 100%)}}

/* ---------- strategy ---------- */
.stratbox{position:relative;flex:1;min-height:0}
.stratbox svg{position:absolute;inset:4px 8px 2px 8px;width:calc(100% - 16px);height:calc(100% - 6px)}
.legend{display:flex;gap:12px;font-family:var(--cond);font-weight:700;font-size:11.5px;letter-spacing:1px;color:var(--mute)}
.legend i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:4px;vertical-align:-1px}
.sl{font-family:var(--cond);font-weight:800;letter-spacing:.8px}
.seg-r{transition:filter .2s}.seg-r:hover{filter:brightness(1.3)}

/* ---------- driver analytics ---------- */
.dhero{position:relative;flex:none;height:82px;display:flex;align-items:center;gap:12px;padding:0 14px;overflow:hidden;
  background:linear-gradient(110deg,color-mix(in srgb,var(--tc) 55%,#000) 0%,color-mix(in srgb,var(--tc) 18%,transparent) 60%,transparent 100%);border-bottom:1px solid var(--line)}
.dhero .num{position:absolute;right:92px;top:-14px;font-family:var(--cond);font-weight:900;font-style:italic;font-size:110px;line-height:1;opacity:.14}
.dhero .dl{flex:1;min-width:0;position:relative}
.dhero .dc{font-family:var(--cond);font-weight:900;font-style:italic;font-size:36px;line-height:.95;letter-spacing:1px}
.dhero .dn{font-weight:700;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.dhero .dt{font-family:var(--cond);font-weight:700;font-size:11.5px;letter-spacing:1.8px;opacity:.75;white-space:nowrap}
.dhero .pp{position:relative;text-align:right}
.dhero .pp b{display:block;font-family:var(--mono);font-weight:800;font-size:34px;line-height:1}
.dhero .pp span{font-family:var(--cond);font-weight:800;font-size:11px;letter-spacing:1.2px;white-space:nowrap}
.kpis{flex:none;display:grid;grid-template-columns:repeat(3,1fr);gap:1px;background:var(--line);border-bottom:1px solid var(--line)}
.kpi{min-width:0;background:var(--p1);padding:7px 9px 6px;transition:background .2s}
.kpi:hover{background:#12151c}
.kpi span{display:block;overflow:hidden;text-overflow:ellipsis;font-family:var(--cond);font-weight:700;font-size:10px;letter-spacing:1px;color:var(--mute);white-space:nowrap}
.kpi b{display:flex;align-items:baseline;gap:3px;font-family:var(--mono);font-size:14px;font-weight:700;white-space:nowrap;margin-top:1px}
.kpi small{font-family:var(--mono);font-size:10px;color:var(--mute);font-weight:500}
.sect{flex:none;display:grid;grid-template-columns:repeat(3,1fr) 1.3fr;gap:5px;padding:8px 10px;border-bottom:1px solid var(--line)}
.sect div{min-width:0;border-radius:6px;background:#0f1218;border:1px solid var(--line);padding:4px 7px;border-top:2px solid var(--c,#333)}
.sect span{display:block;white-space:nowrap;font-family:var(--cond);font-weight:700;font-size:9.5px;letter-spacing:1px;color:var(--mute)}
.sect b{font-family:var(--mono);font-size:12px;font-weight:700}
.pw{flex:none;padding:7px 10px 8px;border-bottom:1px solid var(--line)}
.pw .t{display:flex;justify-content:space-between;font-family:var(--cond);font-weight:800;letter-spacing:1.5px;font-size:11.5px;white-space:nowrap}
.pw .t span:first-child{color:var(--mute)}
.gauge{position:relative;height:10px;margin-top:6px;border-radius:5px;background:#161a22;overflow:hidden}
.gauge .zone{position:absolute;top:0;bottom:0;background:repeating-linear-gradient(45deg,rgba(34,200,255,.5) 0 5px,rgba(34,200,255,.15) 5px 10px)}
.gauge .fill{position:absolute;top:0;bottom:0;left:0;border-radius:5px;transition:width .6s ease}
.gauge .now{position:absolute;top:-1px;width:3px;height:12px;background:#fff;box-shadow:0 0 8px #fff;transition:left .6s ease}
.state.open{color:var(--cyan);animation:blink 1s steps(2) infinite}
.state.box{color:var(--red2);animation:blink .55s steps(2) infinite}
.lapchart{flex:1;min-height:0;position:relative}
.lapchart svg{position:absolute;inset:6px 10px 4px 10px;width:calc(100% - 20px);height:calc(100% - 10px)}
.ax{font-family:var(--mono);font-size:9.5px;fill:#5f6878}

/* ---------- feed ---------- */
.feed{flex:1;min-height:0;overflow-y:auto;padding:8px 10px 10px 8px;position:relative}
.feed::-webkit-scrollbar{width:5px}.feed::-webkit-scrollbar-thumb{background:#262b35;border-radius:4px}
.it{position:relative;display:grid;grid-template-columns:44px 1fr;gap:8px;padding:7px 0 9px;border-bottom:1px solid var(--line)}
.it .tm{text-align:right;font-family:var(--mono);font-size:10px;color:var(--mute);line-height:1.35;padding-top:2px}
.it .tm b{display:block;font-size:12px;color:#d6dae2}
.it .bd{position:relative;padding-left:12px;font-size:12.5px;line-height:1.4;color:#dde1e8;min-width:0}
.it .bd::before{content:"";position:absolute;left:0;top:3px;bottom:3px;width:2px;border-radius:1px;background:var(--c)}
.it .tg{display:flex;align-items:center;gap:6px;margin-bottom:2px;font-family:var(--cond);font-weight:800;font-size:11px;letter-spacing:1.4px;color:var(--c)}
.it .av{width:20px;height:20px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;background:var(--c);color:#000;font-family:var(--cond);font-weight:900;font-size:11px;flex:none}
.it .au{font-weight:700;color:#fff}.it .hd{color:var(--mute);font-size:11.5px}
.it a{color:#7fb2ff;text-decoration:none;font-size:11px;font-weight:600}.it a:hover{text-decoration:underline}
.it.new{animation:inn .6s cubic-bezier(.2,1.2,.4,1)}
@keyframes inn{from{transform:translateX(30px);opacity:0}}
.it.new .bd::before{animation:glow 1.6s ease}
@keyframes glow{0%{box-shadow:0 0 14px 2px var(--c)}}
.pb{display:inline-flex;align-items:center;gap:8px;margin-top:4px;padding:4px 10px 4px 8px;border-radius:5px;border:1px solid var(--line2);background:#12151c;color:#fff;
  font-family:var(--cond);font-weight:800;letter-spacing:1px;cursor:pointer;font-size:12.5px;transition:all .2s}
.pb:hover{background:#1b202a;border-color:var(--c)}
.bars{display:inline-flex;gap:2px;align-items:flex-end;height:12px}
.bars i{width:2.5px;height:3px;background:var(--c);border-radius:1px}
.playing .bars i{animation:eq .45s ease-in-out infinite alternate}
.bars i:nth-child(2){animation-delay:.1s}.bars i:nth-child(3){animation-delay:.2s}.bars i:nth-child(4){animation-delay:.05s}.bars i:nth-child(5){animation-delay:.15s}
@keyframes eq{to{height:12px}}
.empty{color:var(--mute);font-size:12px;text-align:center;padding:30px 16px;line-height:1.6}

@media(max-width:1500px){.wx .opt{display:none}}
@media(max-width:1330px){.wx{display:none}}
@media(max-width:1250px){.cir{display:none}.gp{font-size:22px}}
</style></head>
<body>
<div class="app">
  <div class="top">
    <div class="brand"><div class="ev" id="ev"></div><div class="gp" id="gp"></div><div class="cir" id="cir"></div></div>
    <div class="cell"><span class="k">LAP</span><div class="lapv"><span id="lapNum">1</span><small id="lapTot"> / 53</small></div></div>
    <div class="cell"><span class="k">TRACK STATUS</span><div class="status" id="status"><span class="fl"></span><span id="statusTxt">GREEN FLAG</span></div></div>
    <div class="wx" id="wx"></div>
    <div></div>
    <div class="ctrl">
      <button class="btn" id="bFirst" title="Lights out">⏮</button>
      <button class="btn" id="bPrev" title="Previous lap (←)">◀</button>
      <button class="btn play" id="bPlay" title="Play / pause (space)">▶ PLAY</button>
      <button class="btn" id="bNext" title="Next lap (→)">▶▶</button>
      <div class="seg" id="speed"></div>
    </div>
  </div>

  <div class="timeline"><span class="tl">LIGHTS OUT</span>
    <div class="track-wrap"><input type="range" id="scrub" min="1" step="1"><div class="marks" id="marks"></div></div>
    <span class="tl">CHEQUERED FLAG</span></div>

  <div class="body">
    <div class="panel">
      <div class="ph"><span class="lbl">Live timing</span><span class="live"><i></i>LIVE</span><span class="sp"></span><div class="seg" id="tview"></div></div>
      <div class="thead"><span>POS</span><span></span><span>DRIVER</span><span class="r" id="gapHead">INTERVAL</span><span class="r">LAST LAP</span>
        <span class="c3"><span>S1</span><span>S2</span><span>S3</span></span><span>TYRE</span><span>PIT</span></div>
      <div class="rows" id="rows"></div>
    </div>

    <div class="col center">
      <div class="panel">
        <div class="ph"><span class="lbl">Live track</span><span class="sp"></span>
          <div class="seg" id="mview"></div>
          <button class="ib" id="zIn">+</button><button class="ib" id="zOut">−</button><button class="ib" id="zReset" title="Reset">⤢</button><button class="ib" id="zFollow" title="Onboard camera: follow your driver">◎ FOLLOW</button></div>
        <div class="mapbox" id="map">
          <div class="toasts" id="toasts"></div><div class="banner" id="banner"></div>
          <div class="ov" id="ovBattle"></div><div class="ov" id="ovFL"></div><div class="ov" id="ovLegend"></div>
        </div>
      </div>
      <div class="panel">
        <div class="ph"><span class="lbl">Tyre strategy</span><span class="sub">stints &amp; pit stops</span><span class="sp"></span>
          <div class="legend"><span><i style="background:#ff3b3b"></i>SOFT</span><span><i style="background:#ffd12e"></i>MEDIUM</span><span><i style="background:#f2f2f2"></i>HARD</span><span><i style="background:var(--red2);border-radius:1px;width:3px"></i>PIT</span></div></div>
        <div class="stratbox"><svg id="strat"></svg></div>
      </div>
    </div>

    <div class="col right">
      <div class="panel" id="card"></div>
      <div class="panel">
        <div class="ph" style="gap:6px"><span class="lbl">Feed</span><span class="sp"></span><div class="seg" id="ftabs"></div></div>
        <div class="feed" id="feed"></div>
      </div>
    </div>
  </div>
</div>
<div class="tip" id="tip"></div>

<script>
const D = __PAYLOAD__;
const START = __START__;
let focus = __FOCUS__;

const TOTAL = D.total, DRV = D.drivers, FR = D.frames;
const TYRE = {SOFT:'#ff3b3b',MEDIUM:'#ffd12e',HARD:'#f2f2f2',INTERMEDIATE:'#3ccf4e',WET:'#2f8cff'};
const LIFE = {SOFT:18,MEDIUM:28,HARD:38};
const SEC_PER_LAP = 5;
const S = {lap:Math.min(Math.max(START,1),TOTAL), t:0, playing:false, speed:1, view:'INT', tab:'ALL', mode:'SECTORS', zoom:1, cx:0, cy:0, follow:false};
if (focus === null && FR.length && FR[0].rows.length) focus = FR[0].rows[0].d;

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const col = d => '#' + ((DRV[d] && DRV[d].colour) || '8b95a8');
const code = d => (DRV[d] && DRV[d].code) || String(d);
const frame = L => FR[Math.min(Math.max(L,1),TOTAL) - 1];
const fmtLap = s => { if (s == null) return '—'; const m = Math.floor(s/60); return m + ':' + (s - m*60).toFixed(3).padStart(6,'0'); };
const fmtS = s => s == null ? '—' : s.toFixed(3);
function fmtGap(v){
  if (v == null || v === '') return '—';
  if (typeof v === 'number') return '+' + v.toFixed(3);
  const t = String(v).trim();
  return /^\+?\d+(\.\d+)?$/.test(t) ? '+' + parseFloat(t).toFixed(3) : t;
}
const numGap = v => typeof v === 'number' ? v : (/^\+?\d+(\.\d+)?$/.test(String(v ?? '').trim()) ? parseFloat(v) : null);
const tyreIcon = c => c ? `<span class="tyre" style="border-color:${TYRE[c]||'#8b95a8'};color:${TYRE[c]||'#8b95a8'}">${c[0]}</span>` : '';
const localTime = ms => ms == null ? '' : new Date(ms + (D.meta.tz_offset_h||0)*3600e3).toISOString().substr(11,5);
const PITS = {}; D.pits.forEach(p => (PITS[p.lap] = PITS[p.lap] || []).push(p));
const stops = (d, L) => D.pits.filter(p => p.d === d && p.lap <= L).length;
const isClean = (d, l) => !!(D.clean[d] && D.clean[d][l-1]);
function lapAt(ms){ for (const f of FR) if (f.ms != null && f.ms >= ms) return f.lap; return TOTAL; }
function clock(){ const a = frame(S.lap).ms, b = S.lap < TOTAL ? frame(S.lap+1).ms : a; return a == null ? 0 : a + ((b ?? a) - a) * S.t; }
function segmented(el, items, current, onPick){
  items.forEach(([k,label]) => {
    const c = document.createElement('div'); c.innerHTML = label; c.dataset.k = k; if (k === current) c.className = 'on';
    c.onclick = () => { [...el.children].forEach(x => x.classList.toggle('on', x === c)); onPick(k); };
    el.appendChild(c);
  });
}

/* ================= header ================= */
const ev = D.meta.event.split('·').map(s => s.trim());
$('ev').innerHTML = ev.map((s,i) => i === 1 ? `<b>${esc(s)}</b>` : esc(s)).join(' · ');
$('gp').textContent = D.meta.gp; $('cir').textContent = D.meta.circuit; $('lapTot').textContent = ' / ' + TOTAL;
segmented($('speed'), [['.5','0.5×'],['1','1×'],['2','2×'],['4','4×']], '1', k => S.speed = +k);
const scrub = $('scrub'); scrub.max = TOTAL;
scrub.oninput = () => setLap(+scrub.value, false);
$('bPlay').onclick = togglePlay;
$('bFirst').onclick = () => setLap(1, false);
$('bPrev').onclick = () => setLap(S.lap - 1, false);
$('bNext').onclick = () => setLap(S.lap + 1, true);
document.addEventListener('keydown', e => {
  if (e.code === 'Space') { e.preventDefault(); togglePlay(); }
  if (e.code === 'ArrowRight') setLap(S.lap + 1, true);
  if (e.code === 'ArrowLeft') setLap(S.lap - 1, false);
});
function togglePlay(){
  if (!S.playing && S.lap >= TOTAL) setLap(1, false);
  S.playing = !S.playing;
  $('bPlay').textContent = S.playing ? '❚❚ PAUSE' : '▶ PLAY';
}

/* ================= timing tower ================= */
segmented($('tview'), [['INT','INTERVAL'],['GAP','LEADER']], 'INT', k => { S.view = k; $('gapHead').textContent = k === 'INT' ? 'INTERVAL' : 'GAP'; updateTower(null); });
const rowEl = {};
Object.keys(DRV).forEach(k => {
  const d = +k, r = document.createElement('div');
  r.className = 'row'; r.style.setProperty('--tc', col(d));
  r.innerHTML = `<div class="p"></div><div class="stp" style="background:${col(d)};box-shadow:0 0 10px ${col(d)}"></div>
    <div class="drv"><div class="cd"><span>${esc(code(d))}</span><span class="dlt"></span></div><div class="tn">${esc(DRV[d].team||'')}</div></div>
    <div class="gv"></div><div class="lt"></div><div class="secs"></div><div class="ty"></div><div class="pt"></div>`;
  r.onclick = () => setFocus(d);
  r.onmouseenter = e => showTip(d, e); r.onmousemove = moveTip; r.onmouseleave = hideTip;
  $('rows').appendChild(r); rowEl[d] = r;
});
function rowH(){ return ($('rows').clientHeight || 820) / 20; }
function updateTower(prev){
  const F = frame(S.lap), prevPos = {}, h = rowH();
  if (prev) prev.rows.forEach(r => prevPos[r.d] = r.pos);
  const pitting = new Set((PITS[S.lap] || []).map(p => p.d));
  F.rows.forEach((r, i) => {
    const el = rowEl[r.d]; if (!el) return;
    el.style.transform = `translateY(${i * h}px)`; el.style.height = (h - 3) + 'px';
    el.classList.toggle('lead', r.pos === 1 && r.on);
    el.classList.toggle('me', r.d === focus);
    el.classList.toggle('out', !r.on);
    el.querySelector('.p').textContent = r.on ? r.pos : 'OUT';
    let gv;
    if (!r.on) gv = '<span style="color:#7d8696">OUT</span>';
    else if (r.pos === 1) gv = '<span style="font-family:var(--cond);font-weight:800;letter-spacing:1px">LEADER</span>';
    else {
      const raw = S.view === 'INT' ? r.int : r.gap, n = numGap(r.int);
      gv = fmtGap(raw) + (S.lap >= 3 && n !== null && n < 1 ? '<span class="drs">DRS</span>' : '');
    }
    el.querySelector('.gv').innerHTML = gv;
    const lt = el.querySelector('.lt'); lt.textContent = fmtLap(r.last); lt.className = 'lt c-' + (r.lc || 'y');
    el.querySelector('.secs').innerHTML = [0,1,2].map(k => `<div class="sc"><b class="c-${r.sc[k]||'y'}">${r.s[k] != null ? r.s[k].toFixed(1) : '—'}</b><i class="${r.sc[k]||''}"></i></div>`).join('');
    el.querySelector('.ty').innerHTML = r.tyre ? `${tyreIcon(r.tyre)}${r.age ?? ''}` : '';
    const pt = el.querySelector('.pt');
    if (pitting.has(r.d)) { pt.textContent = 'IN'; pt.className = 'pt in'; } else { pt.textContent = stops(r.d, S.lap); pt.className = 'pt'; }
    const dl = el.querySelector('.dlt'), was = prevPos[r.d];
    if (prev && was && r.on && was !== r.pos) {
      const up = r.pos < was;
      dl.className = 'dlt ' + (up ? 'up' : 'dn'); dl.textContent = (up ? '▲' : '▼') + Math.abs(was - r.pos);
      el.classList.remove('flash-up','flash-dn'); void el.offsetWidth; el.classList.add(up ? 'flash-up' : 'flash-dn');
    } else if (prev) { dl.className = 'dlt'; dl.textContent = ''; }
    if (F.fl && F.fl.d === r.d && !el.querySelector('.fl-dot')) el.querySelector('.cd').insertAdjacentHTML('beforeend', '<span class="fl-dot" title="Fastest lap"></span>');
    if ((!F.fl || F.fl.d !== r.d) && el.querySelector('.fl-dot')) el.querySelector('.fl-dot').remove();
  });
}

/* ================= map ================= */
const NS = 'http://www.w3.org/2000/svg';
let P, W, H, TK = D.track;
if (TK) { P = TK.pts; W = TK.w; H = TK.h; }
else {
  P = []; W = 1000; H = 620;
  for (let i = 0; i < 360; i++) { const a = i / 360 * Math.PI * 2; P.push([500 + 400*Math.cos(a) + 40*Math.cos(3*a), 310 + 220*Math.sin(a)]); }
}
const N = P.length;
S.cx = W/2; S.cy = H/2;
const svg = document.createElementNS(NS, 'svg');
svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
const pathD = 'M' + P.map(p => p[0] + ' ' + p[1]).join('L') + 'Z';
const SPEC = ['#ff2b55','#ff4fa0','#a66bff','#4f8cff','#22c8ff'];
function lerpHex(a, b, t){ const pa = [1,3,5].map(i => parseInt(a.substr(i,2),16)), pb = [1,3,5].map(i => parseInt(b.substr(i,2),16)); return '#' + pa.map((v,i) => Math.round(v + (pb[i]-v)*t).toString(16).padStart(2,'0')).join(''); }
function specColor(t){ t = Math.min(Math.max(t,0),1) * (SPEC.length - 1); const i = Math.min(Math.floor(t), SPEC.length - 2); return lerpHex(SPEC[i], SPEC[i+1], t - i); }
const SECC = ['#ff2b55','#22c8ff','#a66bff'];
let speedSeg = '', secSeg = '';
const secB = TK ? TK.sec : [0.333, 0.667];
for (let i = 0; i < N; i++) {
  const [x1,y1] = P[i], [x2,y2] = P[(i+1) % N];
  if (TK && TK.spd) speedSeg += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${specColor((TK.spd[i] - TK.vmin) / Math.max(TK.vmax - TK.vmin, 1))}"/>`;
  const f = i / N, k = f < secB[0] ? 0 : f < secB[1] ? 1 : 2;
  secSeg += `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${SECC[k]}"/>`;
}
svg.innerHTML = `<defs><pattern id="grid" width="50" height="50" patternUnits="userSpaceOnUse"><path d="M50 0H0V50" fill="none" stroke="rgba(255,255,255,.03)"/></pattern></defs>
  <rect x="-3000" y="-3000" width="${W+6000}" height="${H+6000}" fill="url(#grid)"/>
  <path class="tk-glow" d="${pathD}"/><path class="tk-edge" d="${pathD}"/><path class="tk-asph" d="${pathD}"/>
  <g id="gSpeed" stroke-width="9" stroke-linecap="round" opacity=".95">${speedSeg}</g>
  <g id="gSec" stroke-width="9" stroke-linecap="round" opacity=".9" style="display:none">${secSeg}</g>
  <path class="tk-flow" d="${pathD}"/><g id="gTrails"></g><g id="gCorners"></g><g id="gCars"></g>`;
$('map').appendChild(svg);
segmented($('mview'), TK && TK.spd ? [['SPEED','SPEED'],['SECTORS','SECTORS'],['CLEAN','CLEAN']] : [['SECTORS','SECTORS'],['CLEAN','CLEAN']], 'SECTORS', k => { S.mode = k; applyMode(); });
if (!(TK && TK.spd)) S.mode = 'SECTORS';
function applyMode(){
  svg.querySelector('#gSpeed').style.display = S.mode === 'SPEED' ? '' : 'none';
  svg.querySelector('#gSec').style.display = S.mode === 'SECTORS' ? '' : 'none';
  $('ovLegend').innerHTML = S.mode === 'SPEED'
    ? `<div class="k">SPEED · KM/H</div><div class="grad"></div><div class="gl"><span>${TK.vmin}</span><span>${Math.round((TK.vmin+TK.vmax)/2)}</span><span>${TK.vmax}</span></div>`
    : S.mode === 'SECTORS'
    ? `<div class="k">SECTORS</div><div class="secl">${SECC.map((c,i) => `<span><i style="background:${c}"></i>S${i+1}</span>`).join('')}</div>`
    : `<div class="k">AUTODROMO NAZIONALE MONZA</div>`;
}
applyMode();
// start/finish
{
  const [x0,y0] = P[0], [x1,y1] = P[2 % N], ang = Math.atan2(y1-y0, x1-x0) * 180/Math.PI, g = document.createElementNS(NS,'g');
  let cells = ''; for (let i = 0; i < 6; i++) for (let j = 0; j < 2; j++) cells += `<rect x="${-3+j*3}" y="${-12+i*4}" width="3" height="4" fill="${(i+j)%2?'#fff':'#000'}"/>`;
  g.setAttribute('transform', `translate(${x0},${y0}) rotate(${ang})`); g.innerHTML = cells; svg.querySelector('#gCorners').appendChild(g);
}
// corners with apex speed
const placed = [];
(TK ? TK.corners : []).forEach(c => {
  const [x,y] = P[c.i % N]; if (placed.some(([px,py]) => Math.hypot(px-x, py-y) < 70)) return; placed.push([x,y]);
  const dx = x - W/2, dy = y - H/2, tall = H > W, ox = tall ? (dx >= 0 ? 46 : -46) : 0, oy = tall ? 0 : (dy >= 0 ? 34 : -44), g = document.createElementNS(NS,'g');
  g.setAttribute('class','cn');
  g.innerHTML = `<line x1="${x}" y1="${y}" x2="${x+ox}" y2="${y+oy}" stroke="#5b6475" stroke-width="1.2"/><circle cx="${x}" cy="${y}" r="3.5"/>
    <text x="${x+ox}" y="${y+oy-3}" text-anchor="${tall ? (ox>0?'start':'end') : 'middle'}">${esc(c.name.toUpperCase())}</text>
    <text class="kmh" x="${x+ox}" y="${y+oy+17}" text-anchor="${tall ? (ox>0?'start':'end') : 'middle'}">${c.kmh} km/h</text>`;
  svg.querySelector('#gCorners').appendChild(g);
});
const carEl = {}, trailEl = {}, carPos = {};
Object.keys(DRV).forEach(k => {
  const d = +k, c = col(d);
  const tr = document.createElementNS(NS,'polyline'); tr.setAttribute('class','trail'); tr.setAttribute('stroke', c);
  tr.setAttribute('stroke-width','5'); tr.setAttribute('stroke-opacity','.35'); svg.querySelector('#gTrails').appendChild(tr); trailEl[d] = tr;
  const g = document.createElementNS(NS,'g'); g.setAttribute('class','car');
  const w = code(d).length * 8.2 + 12;
  g.innerHTML = `<circle class="ring" r="9" stroke="${c}"/><circle class="dot" r="8" fill="${c}"/>
    <g class="tag" transform="translate(12,-23)"><rect width="${w}" height="17" rx="3" stroke="${c}"/><rect width="3" height="17" rx="1" fill="${c}" stroke="none"/><text x="7" y="13">${esc(code(d))}</text></g>`;
  g.addEventListener('click', e => { e.stopPropagation(); setFocus(d); });
  g.addEventListener('mouseenter', e => showTip(d, e)); g.addEventListener('mousemove', moveTip); g.addEventListener('mouseleave', hideTip);
  svg.querySelector('#gCars').appendChild(g); carEl[d] = g;
});
function pointAt(f){
  const x = (((f % 1) + 1) % 1) * N, i = Math.floor(x) % N, j = (i + 1) % N, k = x - Math.floor(x);
  return [P[i][0] + (P[j][0]-P[i][0])*k, P[i][1] + (P[j][1]-P[i][1])*k];
}
const PADX = 30, PADY = 50;
function applyCam(){
  const w = (W + PADX*2) / S.zoom, h = (H + PADY*2) / S.zoom;
  if (S.zoom === 1) { S.cx = W/2; S.cy = H/2; }
  S.cx = Math.min(Math.max(S.cx, w/2 - PADX), W - w/2 + PADX); S.cy = Math.min(Math.max(S.cy, h/2 - PADY), H - h/2 + PADY);
  svg.setAttribute('viewBox', `${S.cx - w/2} ${S.cy - h/2} ${w} ${h}`);
}
applyCam();
const setZoom = z => { S.zoom = Math.min(Math.max(z, 1), 7); applyCam(); };
$('zIn').onclick = () => setZoom(S.zoom * 1.4);
$('zOut').onclick = () => setZoom(S.zoom / 1.4);
$('zReset').onclick = () => { S.follow = false; $('zFollow').classList.remove('on'); setZoom(1); };
$('zFollow').onclick = () => { S.follow = !S.follow; $('zFollow').classList.toggle('on', S.follow); if (S.follow && S.zoom < 2.6) setZoom(3); };
svg.addEventListener('wheel', e => { e.preventDefault(); setZoom(S.zoom * (e.deltaY < 0 ? 1.15 : 1/1.15)); }, {passive:false});
let drag = null;
svg.addEventListener('mousedown', e => { drag = {x:e.clientX, y:e.clientY}; });
window.addEventListener('mouseup', () => drag = null);
window.addEventListener('mousemove', e => {
  if (!drag) return; const r = svg.getBoundingClientRect(), s = Math.max((W + PADX*2) / S.zoom / r.width, (H + PADY*2) / S.zoom / r.height);
  S.cx -= (e.clientX - drag.x) * s; S.cy -= (e.clientY - drag.y) * s; drag = {x:e.clientX, y:e.clientY};
  if (S.follow) { S.follow = false; $('zFollow').classList.remove('on'); } applyCam();
});
function drawCars(){
  const F = frame(S.lap), G = frame(Math.min(S.lap + 1, TOTAL)), LT = F.leaderLap || 82, next = {};
  G.rows.forEach(r => next[r.d] = r);
  const sc = Math.max(W, H) / 620 / Math.pow(S.zoom, .6);
  F.rows.forEach(r => {
    const el = carEl[r.d], tr = trailEl[r.d]; if (!el) return;
    if (!r.on) { el.style.display = 'none'; tr.style.display = 'none'; return; }
    el.style.display = ''; tr.style.display = '';
    const g0 = r.gn ?? 0, g1 = next[r.d] && next[r.d].gn != null ? next[r.d].gn : g0;
    const g = S.lap < TOTAL ? g0 + (g1 - g0) * S.t : g0, f = S.t - g / LT;
    const [x, y] = pointAt(f); carPos[r.d] = [x, y];
    el.setAttribute('transform', `translate(${x.toFixed(1)},${y.toFixed(1)}) scale(${sc.toFixed(3)})`);
    let pts = ''; for (let k = 0; k <= 10; k++) { const [tx,ty] = pointAt(f - k * 0.0028); pts += tx.toFixed(1) + ',' + ty.toFixed(1) + ' '; }
    tr.setAttribute('points', pts); tr.setAttribute('stroke-width', (5 * sc).toFixed(2));
    tr.setAttribute('stroke-opacity', r.d === focus ? '.75' : '.32');
  });
  if (focus != null && carEl[focus]) svg.querySelector('#gCars').appendChild(carEl[focus]);
  if (S.follow && focus != null && carPos[focus]) { S.cx += (carPos[focus][0] - S.cx) * .14; S.cy += (carPos[focus][1] - S.cy) * .14; applyCam(); }
}
function updateOverlays(){
  const F = frame(S.lap);
  let best = null;
  F.rows.forEach(r => { const n = numGap(r.int); if (r.on && r.pos > 1 && r.pos <= 10 && n !== null && n > 0 && (!best || n < best.n)) best = {r, n}; });
  if (best) {
    const ahead = F.rows.find(x => x.pos === best.r.pos - 1);
    $('ovBattle').style.display = '';
    $('ovBattle').innerHTML = `<div class="k">CLOSEST BATTLE · P${best.r.pos - 1}</div><div class="v"><span style="color:${col(ahead.d)}">${esc(code(ahead.d))}</span> vs <span style="color:${col(best.r.d)}">${esc(code(best.r.d))}</span> <span style="color:${best.n < 1 ? 'var(--green)' : '#fff'}">+${best.n.toFixed(3)}</span></div>`;
  } else $('ovBattle').style.display = 'none';
  if (F.fl) { $('ovFL').style.display = ''; $('ovFL').innerHTML = `<div class="k">FASTEST LAP · L${F.fl.lap}</div><div class="v"><span style="color:${col(F.fl.d)}">${esc(code(F.fl.d))}</span> <span style="color:var(--purple)">${fmtLap(F.fl.t)}</span></div>`; }
  else $('ovFL').style.display = 'none';
}

/* ================= tooltip ================= */
const tip = $('tip');
function showTip(d, e){
  const r = frame(S.lap).rows.find(x => x.d === d); if (!r) return;
  const info = DRV[d] || {};
  tip.innerHTML = `<div class="tc" style="color:${col(d)}">${esc(code(d))} <span style="color:#fff;font-size:17px">P${r.pos}</span></div>
    <div class="tn">${esc(info.name)} · ${esc(info.team)}</div>
    <div class="g"><span>GAP</span><b>${r.pos === 1 ? 'LEADER' : fmtGap(r.gap)}</b><span>INTERVAL</span><b>${r.pos === 1 ? '—' : fmtGap(r.int)}</b>
    <span>LAST LAP</span><b class="c-${r.lc||'y'}">${fmtLap(r.last)}</b><span>SECTORS</span><b>${r.s.map((v,k) => `<span class="c-${r.sc[k]||'y'}" style="font-family:var(--mono);letter-spacing:0;font-size:11px">${fmtS(v)}</span>`).join(' ')}</b>
    <span>TYRE</span><b>${esc(r.tyre || '—')} · ${r.age ?? '—'} laps</b><span>STOPS</span><b>${stops(d, S.lap)}</b></div>`;
  tip.classList.add('show'); moveTip(e);
}
function moveTip(e){ tip.style.left = Math.min(e.clientX + 16, innerWidth - 230) + 'px'; tip.style.top = Math.min(e.clientY + 14, innerHeight - 190) + 'px'; }
function hideTip(){ tip.classList.remove('show'); }

/* ================= toasts & banner ================= */
function toast(kind, html, c){
  const t = document.createElement('div'); t.className = 'toast'; t.style.setProperty('--c', c);
  t.innerHTML = `<span class="k">${kind}</span><span class="m">${html}</span>`;
  const box = $('toasts'); box.prepend(t);
  while (box.children.length > 3) box.lastChild.remove();
  setTimeout(() => { t.classList.add('out'); setTimeout(() => t.remove(), 400); }, 3400);
}
function banner(text, bg){
  const b = $('banner'); b.textContent = text;
  b.style.background = `linear-gradient(90deg,transparent,${bg} 15%,${bg} 85%,transparent)`;
  b.classList.remove('show'); void b.offsetWidth; b.classList.add('show');
}

/* ================= track status ================= */
const RC = (D.rc || []).filter(r => r.ms != null).sort((a,b) => a.ms - b.ms);
function trackStatus(now){
  let st = 'GREEN', yellow = null;
  for (const r of RC) {
    if (r.ms > now) break;
    const m = (r.msg || '').toUpperCase();
    if (r.cat === 'SafetyCar') {
      if (m.includes('VIRTUAL') && m.includes('DEPLOYED')) st = 'VSC';
      else if (m.includes('DEPLOYED')) st = 'SC';
      else if (m.includes('ENDING') || m.includes('IN THIS LAP')) st = st === 'VSC' ? 'VSC ENDING' : 'SC IN THIS LAP';
    } else if (r.flag === 'RED') st = 'RED';
    else if (r.flag === 'CHEQUERED') st = 'CHEQUERED';
    else if (r.flag === 'GREEN' && r.scope === 'Track') st = 'GREEN';
    if ((r.flag === 'YELLOW' || r.flag === 'DOUBLE YELLOW') && r.scope === 'Sector') yellow = r;
    if (r.flag === 'CLEAR' && yellow && r.sector === yellow.sector) yellow = null;
  }
  if (st === 'GREEN' && yellow && now - yellow.ms < 30000) return 'YELLOW S' + (yellow.sector ?? '');
  return st;
}
const STATUS = {GREEN:['GREEN FLAG','#00d66f'],VSC:['VIRTUAL SAFETY CAR','#ff9d00'],SC:['SAFETY CAR','#ff9d00'],RED:['RED FLAG','#ff2b36'],CHEQUERED:['CHEQUERED FLAG','#ffffff']};
let lastStatus = null;
function updateStatus(){
  const st = trackStatus(clock()); if (st === lastStatus) return;
  const [label, c] = STATUS[st] || (st.startsWith('YELLOW') ? ['YELLOW · SECTOR ' + st.slice(8), '#f5c518'] : [st, '#ff9d00']);
  $('statusTxt').textContent = label; $('status').style.color = c;
  if (lastStatus !== null && st !== 'GREEN' && !st.startsWith('YELLOW')) banner(label, c);
  lastStatus = st;
}

/* ================= feed ================= */
const FEED = [];
RC.forEach(r => { if (r.flag !== 'BLUE' && r.msg) FEED.push({ms:r.ms, type:'rc', r}); });
(D.radio || []).forEach(r => { if (r.ms != null) FEED.push({ms:r.ms, type:'radio', r}); });
(D.social || []).forEach(r => { if (r.ms != null) FEED.push({ms:r.ms, type:'x', r}); });
FEED.sort((a,b) => a.ms - b.ms);
const cnt = t => FEED.filter(f => f.type === t).length;
segmented($('ftabs'), [['ALL','ALL'],['x',`𝕏<b>${cnt('x')}</b>`],['radio',`RADIO<b>${cnt('radio')}</b>`],['rc',`FIA<b>${cnt('rc')}</b>`]], 'ALL', k => { S.tab = k; lastCount = -1; refreshFeed(); });
const ROLE = {journalist:['JOURNALIST','#22c8ff'], team:['TEAM','#ff2b36'], driver:['DRIVER','#00d66f'], official:['OFFICIAL','#f5c518']};
const FLAGC = {YELLOW:'#f5c518','DOUBLE YELLOW':'#f5c518',GREEN:'#00d66f',RED:'#ff2b36',CHEQUERED:'#ffffff',CLEAR:'#00d66f'};
let lastCount = -1, audio = null, audioEl = null;
function itemHTML(it, fresh){
  const tm = `<div class="tm"><b>L${lapAt(it.ms)}</b>${localTime(it.ms)}</div>`;
  if (it.type === 'rc') {
    const c = FLAGC[it.r.flag] || (it.r.cat === 'SafetyCar' ? '#ff9d00' : '#8b95a8');
    return `<div class="it${fresh}" style="--c:${c}">${tm}<div class="bd"><div class="tg">⚑ FIA RACE CONTROL</div>${esc(it.r.msg)}</div></div>`;
  }
  if (it.type === 'radio') {
    const d = it.r.d, info = DRV[d] || {};
    return `<div class="it${fresh}" style="--c:${col(d)}">${tm}<div class="bd"><div class="tg">TEAM RADIO · ${esc(code(d))}</div>
      <span class="hd">${esc(info.name)} · ${esc(info.team)}</span><br>
      <button class="pb" data-url="${esc(it.r.url)}"><span>▶ LISTEN</span><span class="bars"><i></i><i></i><i></i><i></i><i></i></span></button></div></div>`;
  }
  const [rl, c] = ROLE[it.r.role] || ROLE.journalist;
  const initial = (it.r.author || it.r.handle || '?').replace('@','').charAt(0).toUpperCase();
  return `<div class="it${fresh}" style="--c:${c}">${tm}<div class="bd"><div class="tg"><span class="av">${esc(initial)}</span><span class="au">${esc(it.r.author)}</span><span class="hd">${esc(it.r.handle)}</span></div>
    <div style="font-family:var(--cond);font-weight:800;font-size:10px;letter-spacing:1.4px;color:${c};margin-bottom:2px">𝕏 · ${rl}</div>
    ${esc(it.r.text)}${it.r.url ? `<br><a href="${esc(it.r.url)}" target="_blank" rel="noopener">View post ↗</a>` : ''}</div></div>`;
}
function refreshFeed(){
  const now = clock(); let n = 0; while (n < FEED.length && FEED[n].ms <= now) n++;
  if (n === lastCount) return;
  const grew = lastCount >= 0 && n > lastCount, from = lastCount; lastCount = n;
  const list = [];
  for (let i = n - 1; i >= 0 && list.length < 40; i--) {
    if (S.tab !== 'ALL' && FEED[i].type !== S.tab) continue;
    list.push(itemHTML(FEED[i], grew && i >= from ? ' new' : ''));
  }
  const empty = {x:'No posts yet.<br>Run <b>fetch_social.py</b> to pull journalist and team posts from X with Grok.', radio:'No team radio yet.', rc:'No race control messages yet.', ALL:'Waiting for lights out…'};
  $('feed').innerHTML = list.length ? list.join('') : `<div class="empty">${empty[S.tab]}</div>`;
  $('feed').querySelectorAll('.pb').forEach(b => b.onclick = () => playRadio(b));
}
function playRadio(b){
  if (audio) { audio.pause(); if (audioEl) audioEl.classList.remove('playing'); if (audioEl === b) { audio = null; audioEl = null; return; } }
  audio = new Audio(b.dataset.url); audioEl = b; b.classList.add('playing');
  audio.play().catch(() => { b.classList.remove('playing'); b.querySelector('span').textContent = '✕ UNAVAILABLE'; });
  audio.onended = () => b.classList.remove('playing');
}

/* ================= driver analytics ================= */
function cleanLaps(d, from, to){ const out = []; for (let l = Math.max(from,1); l <= to; l++) { const t = D.times[d][l-1]; if (isClean(d,l)) out.push([l,t]); } return out; }
function mean(a){ return a.length ? a.reduce((s,v) => s + v, 0) / a.length : null; }
function avg5(d, L){ const c = cleanLaps(d, 1, L); return mean(c.slice(-5).map(v => v[1])); }
function updateCard(){
  const F = frame(S.lap), r = F.rows.find(x => x.d === focus); if (!r) return;
  const info = DRV[focus] || {}, c = col(focus), L = S.lap;
  const laps = cleanLaps(focus, 1, L), best = laps.length ? Math.min(...laps.map(v => v[1])) : null;
  const isFL = F.fl && F.fl.d === focus;
  const a5 = avg5(focus, L), leader = F.rows[0].d, la5 = avg5(leader, L);
  const delta = a5 != null && la5 != null && leader !== focus ? a5 - la5 : null;
  const stint = D.stints.find(s => s.d === focus && s.s <= L && L <= s.e);
  let deg = null;
  if (stint) {
    const pts = cleanLaps(focus, stint.s + 1, L);
    if (pts.length >= 4) { const mx = mean(pts.map(p => p[0])), my = mean(pts.map(p => p[1])); let nu = 0, de = 0; pts.forEach(([x,y]) => { nu += (x-mx)*(y-my); de += (x-mx)**2; }); deg = de ? nu / de : null; }
  }
  const spdArr = (D.speed[focus] || []).slice(0, L).filter(v => v), trap = spdArr.length ? Math.max(...spdArr) : null;
  const pb = [0,1,2].map(k => { let b = null; for (let l = 1; l <= L; l++) { const v = D.secs[focus][l-1][k]; if (isClean(focus,l) && v != null && (b == null || v < b)) b = v; } return b; });
  const ideal = pb.every(v => v != null) ? pb.reduce((s,v) => s + v, 0) : null;
  const gridPos = D.grid[focus], gained = gridPos && r.on ? gridPos - r.pos : null;
  const life = LIFE[r.tyre] || 30, age = r.age || 0, span = life + 12, z0 = Math.max(life - 4, 0), z1 = life + 4;
  let stTxt = `OPENS IN ${Math.max(z0 - age, 0)} LAPS`, stCls = '';
  if (age >= z0 && age <= z1) { stTxt = 'PIT WINDOW OPEN'; stCls = 'open'; }
  if (age > z1) { stTxt = 'BOX, BOX'; stCls = 'box'; }
  if (L > TOTAL - 6 && age <= z1 + 8) { stTxt = 'TO THE FLAG'; stCls = ''; }
  const bs = F.bs || [];
  const secBox = k => { const v = pb[k], cc = v != null && bs[k] != null && v <= bs[k] + 1e-9 ? 'var(--purple)' : v != null ? 'var(--green)' : '#333';
    return `<div style="--c:${cc}"><span>BEST S${k+1}</span><b style="color:${cc === '#333' ? '#fff' : cc}">${fmtS(v)}</b></div>`; };
  $('card').innerHTML = `<div class="ph"><span class="lbl">Driver analytics</span><span class="sp"></span><span class="sub">click any car</span></div>
    <div class="dhero" style="--tc:${c}"><div class="num">${focus}</div>
      <div class="dl"><div class="dc">${esc(code(focus))}</div><div class="dn">${esc(info.name)}</div><div class="dt">${esc((info.team||'').toUpperCase())}</div></div>
      <div class="pp"><b>${r.on ? 'P' + r.pos : 'OUT'}</b><span style="color:${gained > 0 ? 'var(--green)' : gained < 0 ? 'var(--red2)' : 'var(--mute)'}">${gained == null ? '' : (gained > 0 ? '▲' + gained : gained < 0 ? '▼' + (-gained) : '=') + ' FROM P' + gridPos + ' GRID'}</span></div></div>
    <div class="kpis">
      <div class="kpi"><span>TO LEADER</span><b>${r.pos === 1 ? 'LEADER' : fmtGap(r.gap)}</b></div>
      <div class="kpi"><span>INTERVAL</span><b>${r.pos === 1 ? '—' : fmtGap(r.int)}</b></div>
      <div class="kpi"><span>PIT STOPS</span><b>${stops(focus, L)}</b></div>
      <div class="kpi"><span>LAST LAP</span><b class="c-${r.lc||'y'}">${fmtLap(r.last)}</b></div>
      <div class="kpi"><span>PB LAP</span><b class="${isFL ? 'c-p' : 'c-g'}">${fmtLap(best)}</b></div>
      <div class="kpi"><span>AVG 5 LAPS</span><b>${fmtLap(a5)}</b></div>
      <div class="kpi"><span>VS LEADER</span><b style="color:${delta == null ? '#fff' : delta <= 0 ? 'var(--green)' : 'var(--red2)'}">${delta == null ? '—' : (delta > 0 ? '+' : '') + delta.toFixed(3)}<small>s/lap</small></b></div>
      <div class="kpi"><span>TYRE DEG</span><b style="color:${deg == null ? '#fff' : deg > .08 ? 'var(--red2)' : deg > .03 ? 'var(--amber)' : 'var(--green)'}">${deg == null ? '—' : (deg > 0 ? '+' : '') + deg.toFixed(3)}<small>s/lap</small></b></div>
      <div class="kpi"><span>SPEED TRAP</span><b>${trap ? Math.round(trap) : '—'}<small>km/h</small></b></div>
    </div>
    <div class="sect">${secBox(0)}${secBox(1)}${secBox(2)}<div style="--c:#fff"><span>IDEAL LAP</span><b>${fmtLap(ideal)}</b></div></div>
    <div class="pw"><div class="t"><span>PIT WINDOW · ${esc((r.tyre || '—'))} ${age}L</span><span class="state ${stCls}">${stTxt}</span></div>
      <div class="gauge"><div class="fill" style="width:${Math.min(age/span*100,100)}%;background:linear-gradient(90deg,${TYRE[r.tyre]||'#8b95a8'}44,${TYRE[r.tyre]||'#8b95a8'})"></div>
      <div class="zone" style="left:${z0/span*100}%;width:${(z1-z0)/span*100}%"></div><div class="now" style="left:${Math.min(age/span*100,99)}%"></div></div></div>
    <div class="lapchart"><svg id="lapsvg"></svg></div>`;
  drawLapChart(focus, L, best);
}
function drawLapChart(d, L, best){
  const el = $('lapsvg'), w = el.clientWidth || 300, h = el.clientHeight || 60;
  const pts = cleanLaps(d, 1, L);
  if (pts.length < 2) { el.innerHTML = `<text class="ax" x="0" y="14">LAP TIMES APPEAR AFTER LAP 2</text>`; return; }
  const ys = pts.map(p => p[1]), lo = Math.min(...ys), hi = Math.max(...ys);
  const X = l => 30 + (l - 1) / Math.max(TOTAL - 1, 1) * (w - 34), Y = t => 8 + (t - lo) / Math.max(hi - lo, .2) * (h - 18);
  const comp = l => { const s = D.stints.find(s => s.d === d && s.s <= l && l <= s.e); return s ? (TYRE[s.c] || '#8b95a8') : '#8b95a8'; };
  let s = `<text class="ax" x="0" y="${Y(lo) + 3}">${lo.toFixed(1)}</text><text class="ax" x="0" y="${Y(hi) + 3}">${hi.toFixed(1)}</text>
    <line x1="30" x2="${w}" y1="${Y(lo)}" y2="${Y(lo)}" stroke="#1c2029" stroke-dasharray="3 4"/><line x1="30" x2="${w}" y1="${Y(hi)}" y2="${Y(hi)}" stroke="#1c2029" stroke-dasharray="3 4"/>`;
  for (let i = 1; i < pts.length; i++) {
    const [l0,t0] = pts[i-1], [l1,t1] = pts[i];
    if (l1 - l0 > 2) continue;
    s += `<line x1="${X(l0)}" y1="${Y(t0)}" x2="${X(l1)}" y2="${Y(t1)}" stroke="${comp(l1)}" stroke-width="2" stroke-linecap="round"/>`;
  }
  const b = pts.find(p => p[1] === best);
  if (b) s += `<circle cx="${X(b[0])}" cy="${Y(b[1])}" r="4" fill="#b35cff" stroke="#fff" stroke-width="1.2"/>`;
  s += `<text class="ax" x="${w - 2}" y="${h - 1}" text-anchor="end">LAP TIME TREND · COLOURED BY TYRE</text>`;
  el.setAttribute('viewBox', `0 0 ${w} ${h}`); el.innerHTML = s;
}

/* ================= strategy ================= */
function updateStrategy(){
  const el = $('strat'), w = el.clientWidth || 800, h = el.clientHeight || 250;
  const rows = frame(S.lap).rows, n = rows.length || 1, lw = 40, rh = (h - 16) / n;
  const X = l => lw + (l - 1) / TOTAL * (w - lw - 4);
  let s = '';
  for (let l = 1; l <= TOTAL; l += (l === 1 ? 9 : 10)) s += `<text class="ax" x="${X(l)}" y="${h - 2}">${l}</text>`;
  s += `<rect x="${X(S.lap + 1)}" y="0" width="${Math.max(X(TOTAL + 1) - X(S.lap + 1), 0)}" height="${h - 14}" fill="url(#hatch)"/>`;
  rows.forEach((r, i) => {
    const y = i * rh, me = r.d === focus;
    if (me) s += `<rect x="0" y="${y}" width="${w}" height="${rh}" fill="${col(r.d)}" opacity=".16" rx="3"/>`;
    s += `<text class="sl" x="0" y="${y + rh/2 + 4}" font-size="${Math.min(12.5, rh).toFixed(1)}" fill="${me ? '#fff' : '#aeb5c2'}">${esc(code(r.d))}</text>`;
    D.stints.filter(st => st.d === r.d && st.s <= S.lap).forEach(st => {
      const e = Math.min(st.e, S.lap), x = X(st.s), ww = Math.max(X(e + 1) - x - 1.5, 1.5), c = TYRE[st.c] || '#8b95a8';
      s += `<rect class="seg-r" x="${x}" y="${y + rh*.2}" width="${ww}" height="${rh*.6}" rx="${rh*.3}" fill="${c}" fill-opacity=".14" stroke="${c}" stroke-width="1.3" opacity="${r.on ? 1 : .3}"><title>${esc(code(r.d))} · ${esc(st.c)} · laps ${st.s}–${st.e}</title></rect>`;
      if (ww > 24 && rh > 9) s += `<text x="${x + ww/2}" y="${y + rh/2 + 3.5}" text-anchor="middle" class="sl" font-size="9.5" fill="${c}" style="pointer-events:none">${esc(st.c[0])}</text>`;
    });
    D.pits.filter(p => p.d === r.d && p.lap <= S.lap).forEach(p => {
      s += `<rect x="${X(p.lap + 1) - 1.5}" y="${y}" width="3" height="${rh}" fill="#ff2b36" rx="1"><title>${esc(code(r.d))} pit · lap ${p.lap}${p.dur ? ' · ' + p.dur.toFixed(1) + ' s pit lane' : ''}</title></rect>`;
    });
  });
  s = `<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="rgba(255,255,255,.012)"/><line x1="0" y1="0" x2="0" y2="6" stroke="rgba(255,255,255,.04)" stroke-width="2"/></pattern></defs>` + s;
  s += `<line x1="${X(S.lap + 1)}" x2="${X(S.lap + 1)}" y1="0" y2="${h - 12}" stroke="#fff" stroke-width="1.5"/><text class="ax" x="${X(S.lap + 1) + 4}" y="9" style="fill:#fff">LAP ${S.lap}</text>`;
  el.setAttribute('viewBox', `0 0 ${w} ${h}`); el.innerHTML = s;
}

/* ================= timeline marks ================= */
function updateMarks(){
  let s = '';
  D.pits.filter(p => p.d === focus).forEach(p => s += `<div class="mark" style="left:${(p.lap - 1) / (TOTAL - 1) * 100}%" title="${esc(code(focus))} pit · lap ${p.lap}"></div>`);
  RC.filter(r => r.cat === 'SafetyCar' && /DEPLOYED/i.test(r.msg)).forEach(r => s += `<div class="mark sc" style="left:${(lapAt(r.ms) - 1) / (TOTAL - 1) * 100}%"></div>`);
  $('marks').innerHTML = s;
}

/* ================= lap events ================= */
function lapEvents(prev){
  const F = frame(S.lap);
  (PITS[S.lap] || []).forEach(p => toast('PIT STOP', `${esc(code(p.d))}${p.dur ? ' · ' + p.dur.toFixed(1) + ' s' : ''}`, col(p.d)));
  if (F.fl && (!prev.fl || prev.fl.d !== F.fl.d || prev.fl.t !== F.fl.t)) toast('FASTEST LAP', `${esc(code(F.fl.d))} · ${fmtLap(F.fl.t)}`, '#b35cff');
  const before = {}; prev.rows.forEach(r => before[r.d] = r.pos);
  const pitting = new Set([...(PITS[S.lap] || []), ...(PITS[S.lap - 1] || [])].map(p => p.d));
  let shown = 0;
  F.rows.forEach(r => {
    const was = before[r.d];
    if (shown < 2 && r.on && was && r.pos < was && r.pos <= 10 && !pitting.has(r.d)) {
      const victim = prev.rows.find(x => x.pos === r.pos);
      if (victim && !pitting.has(victim.d)) { toast('OVERTAKE', `${esc(code(r.d))} ▶ ${esc(code(victim.d))} · P${r.pos}`, col(r.d)); shown++; }
    }
  });
}

/* ================= master update ================= */
function setLap(L, stepped){
  L = Math.min(Math.max(L, 1), TOTAL);
  const prev = frame(S.lap), changed = L !== S.lap;
  S.lap = L; S.t = 0;
  scrub.value = L; scrub.style.setProperty('--p', ((L - 1) / (TOTAL - 1) * 100) + '%');
  const ln = $('lapNum'); ln.textContent = L;
  if (changed) { ln.classList.remove('flip'); void ln.offsetWidth; ln.classList.add('flip'); }
  const w = frame(L).w || {};
  $('wx').innerHTML = `<div><span>AIR</span><b>${w.air != null ? w.air.toFixed(1) + '°' : '—'}</b></div><div><span>TRACK</span><b>${w.track != null ? w.track.toFixed(1) + '°' : '—'}</b></div>
    <div class="opt"><span>HUMIDITY</span><b>${w.hum != null ? w.hum.toFixed(0) + '%' : '—'}</b></div><div class="opt"><span>${w.rain ? 'RAIN' : 'CONDITIONS'}</span><b>${w.rain ? 'WET' : 'DRY'}</b></div>`;
  updateTower(changed && stepped ? prev : null);
  if (changed && stepped) lapEvents(prev);
  updateCard(); updateStrategy(); updateStatus(); updateOverlays();
  if (!stepped) lastCount = -1;
  refreshFeed(); drawCars();
}
function setFocus(d){ focus = d; Object.entries(carEl).forEach(([k, el]) => el.classList.toggle('me', +k === d)); updateTower(null); updateCard(); updateStrategy(); updateMarks(); }

let last = performance.now();
function tick(now){
  const dt = Math.min((now - last) / 1000, .1); last = now;
  if (S.playing) {
    S.t += dt * S.speed / SEC_PER_LAP;
    if (S.t >= 1) {
      if (S.lap < TOTAL) setLap(S.lap + 1, true);
      else { S.t = 0; S.playing = false; $('bPlay').textContent = '▶ PLAY'; }
    }
    updateStatus(); refreshFeed();
  }
  if (!document.hidden) drawCars();
  requestAnimationFrame(tick);
}
setFocus(focus); setLap(S.lap, false); updateMarks();
window.addEventListener('message',e=>{
 if(e.origin===location.origin && e.source===parent && e.data==='pause-replay'){
   S.playing=false; $('bPlay').textContent='▶ PLAY';
   if(audio)audio.pause();
   parent.postMessage({lap:S.lap,driver:code(focus)},location.origin);
 }
});
window.addEventListener('resize', () => { updateTower(null); updateStrategy(); updateCard(); });
requestAnimationFrame(tick);
</script></body></html>
"""

"""Local PitWall radio. Run from pitwall-ai with .radio-venv/bin/python pitwall_demo.py"""
import json, os, secrets, sys
from pathlib import Path
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
import subprocess
if __name__ == '__main__' and sys.argv[1:]==['--render']:
    sys.stdout.buffer.write(build_html(build_payload(),30,"LEC").encode())
    sys.exit(0)
from dotenv import load_dotenv
from livekit import api

SITE = 'http://localhost:8766'
PAGE = r"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PITWALL AI • Team Radio</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0b0d13;color:white;font:14px system-ui;height:100dvh;display:flex;flex-direction:column}
header{padding:12px 18px;display:flex;align-items:center;gap:8px;flex-wrap:wrap;border-bottom:1px solid #343947;background:#141720}
b{font:italic 900 17px system-ui;letter-spacing:1px;padding-right:10px;border-left:5px solid #ff303f;padding-left:10px}
button,a{background:#242936;border:1px solid #41485b;border-radius:7px;color:white;font:700 12px system-ui;padding:9px 13px;cursor:pointer}
a{font-weight:500;text-decoration:none}button:hover{filter:brightness(1.25)}button:disabled{opacity:.42;cursor:default}
#join{background:#da1530;border-color:#da1530}#state{margin-right:auto;color:#bac4d7;font-weight:600}
#state[data-on=yes]{color:#5bf3b3}#msg{padding:6px 18px;font-size:12px;color:#cad3e2;background:#191e2a}iframe{width:100%;border:0;flex:1}
[hidden]{display:none}
header{padding:7px 10px;gap:6px}button,a{font-size:11px;padding:8px 10px}#state{font-size:11px}
#stage{flex:1;min-height:0;overflow:auto;background:#07080c}
#frame{position:relative;margin:auto;overflow:hidden}
#replay{position:absolute;inset:0;transform-origin:top left}
#engineer{height:100%;display:block}
.active{color:#111;background:#fff}#msg{padding:3px 12px}
#hint{color:#ffcb78;font-size:12px;padding:4px 12px}
</style>
<header><b>PITWALL AI</b><button class="active" id="raceBtn">RACE REPLAY</button><button id="engBtn">STRATEGY</button><span id="state">OFFLINE</span>
<button id="join">CONNECT RADIO</button><button id="listen" hidden>PLAY AUDIO</button>
<button id="mic" disabled>MUTE</button><button id="share" disabled>SHARE DASHBOARD</button>
<button id="end" disabled>END CALL</button></header>
<div id="msg">Connect your microphone, then share only the PitWall tab. English radio.</div>
<div id="hint" hidden>Set the lap and driver separately in Strategy.</div>
<div id="stage"><div id="frame"><iframe id="replay" title="Monza replay" src="/race"></iframe></div>
<iframe hidden id="engineer" title="Race strategy" src="__DASH__/?embed=true"></iframe></div>
<script>
const el=id=>document.getElementById(id);
function fit(){
 const w=el('stage').clientWidth,h=el('stage').clientHeight;
 const scale=Math.min(w/1440,Math.max(.78,h/1070)),width=Math.max(1440,Math.min(1900,w/scale));
 el('frame').style.cssText='width:'+Math.floor(width*scale)+'px;height:'+Math.ceil(1070*scale)+'px';
 el('replay').style.cssText='width:'+width+'px;height:1070px;transform:scale('+scale+')';
}
new ResizeObserver(fit).observe(el('stage'));fit();
function showRace(yes){
 el('frame').hidden=!yes;el('engineer').hidden=yes;el('hint').hidden=yes;
 el('raceBtn').classList.toggle('active',yes);el('engBtn').classList.toggle('active',!yes);
 if(!yes)el('replay').contentWindow.postMessage('pause-replay',location.origin);
 el('stage').scrollTop=0;fit()
}
el('raceBtn').onclick=()=>showRace(true);el('engBtn').onclick=()=>showRace(false);
window.addEventListener('message',e=>{
 if(e.origin===location.origin && e.source===el('replay').contentWindow && e.data?.lap)
 el('hint').textContent='Replay paused · '+e.data.driver+' · Lap '+e.data.lap+' / 53 — select the same lap and driver below.';
});
const join=el('join'),mic=el('mic'),share=el('share'),end=el('end'),listen=el('listen');
const msg=s=>el('msg').textContent=s;
let room=null, sdk=null, timer;
function state(s,on=false){el('state').textContent=s;el('state').dataset.on=on?'yes':'no'}
function loadSDK(i=0){
 const urls=['https://cdn.jsdelivr.net/npm/livekit-client@2/dist/livekit-client.umd.min.js','https://unpkg.com/livekit-client@2/dist/livekit-client.umd.js'];
 if(i===urls.length){msg('LiveKit library unavailable. Check your internet and reload.');return}
 const s=document.createElement('script');s.src=urls[i];s.onload=()=>{sdk=window.LivekitClient||window.LiveKitClient;if(!sdk)loadSDK(i+1)};s.onerror=()=>loadSDK(i+1);document.head.append(s)
}
function closeCall(r,why){
 if(!r||room!==r)return;
 room=null;clearTimeout(timer);r.disconnect();
 document.querySelectorAll('audio').forEach(a=>a.remove());
 join.disabled=false;mic.disabled=share.disabled=end.disabled=true;
 listen.hidden=true;mic.textContent='MUTE';share.textContent='SHARE DASHBOARD';state('OFFLINE');msg(why)
}
end.onclick=()=>closeCall(room,'Call ended. Microphone and screen sharing stopped.');
window.addEventListener('pagehide',()=>closeCall(room,'Call ended.'));
join.onclick=async()=>{
 if(!sdk){msg('LiveKit is still loading. Retry in a few seconds.');return}
 if(room)return;
 const r=new sdk.Room();room=r;join.disabled=true;end.disabled=false;
 state('CONNECTING');msg('Allow microphone access in Chrome.');
 const E=sdk.RoomEvent;
 let audio=false;
 r.on(E.TrackSubscribed,(t)=>{
   if(room!==r||t.kind!=='audio')return;
   const a=t.attach();document.body.appendChild(a);audio=true;
   state('RADIO AUDIO CONNECTED',true);msg('Radio check. Share the PitWall tab to let the engineer see the race.');
   a.play().catch(()=>{listen.hidden=false})
 });
 r.on(E.TrackUnsubscribed,t=>t.detach().forEach(a=>a.remove()));
 r.on(E.Disconnected,()=>closeCall(r,'Disconnected. Check the pitwall worker terminal and reconnect.'));
 r.on(E.LocalTrackUnpublished,()=>{if(room===r)share.textContent=r.localParticipant.isScreenShareEnabled?'STOP SHARING':'SHARE DASHBOARD'});
 try{
   const res=await fetch('/join',{method:'POST',headers:{'X-Radio':'join'}});
   if(!res.ok)throw Error('Token unavailable. Check the radio terminal.');
   const x=await res.json();if(room!==r)return;
   await r.connect(x.url,x.token);
   if(room!==r){r.disconnect();return}
   if(!audio)state('WAITING FOR ENGINEER');
   try{await r.startAudio()}catch{listen.hidden=false}
   if(!r.canPlaybackAudio)listen.hidden=false;
   await r.localParticipant.setMicrophoneEnabled(true);
   if(room!==r){r.disconnect();return}
   mic.disabled=share.disabled=false;
   if(!audio)msg('Microphone on. Waiting for the pitwall agent.');
   timer=setTimeout(()=>{if(!audio&&room===r)msg('No agent audio yet. Check for registered worker and Percept-1 ready in the agent terminal.')},15000);
 }catch(e){closeCall(r,e.name==='NotAllowedError'?'Allow the microphone for localhost, then reconnect.':'Connection failed: '+(e.message||e.name).slice(0,120))}
};
listen.onclick=async()=>{if(room){await room.startAudio();await Promise.all([...document.querySelectorAll('audio')].map(a=>a.play()));listen.hidden=true}};
mic.onclick=async()=>{if(!room)return;const p=room.localParticipant;try{await p.setMicrophoneEnabled(!p.isMicrophoneEnabled);mic.textContent=p.isMicrophoneEnabled?'MUTE':'UNMUTE'}catch{msg('Check microphone permission.')}};
share.onclick=async()=>{
 if(!room)return;const p=room.localParticipant;const start=!p.isScreenShareEnabled;
 try{
   await p.setScreenShareEnabled(start,{audio:false,selfBrowserSurface:'include',preferCurrentTab:true});
   share.textContent=p.isScreenShareEnabled?'STOP SHARING':'SHARE DASHBOARD';
   msg(p.isScreenShareEnabled?'Sharing video. Ask about the visible lap or graph.':'Sharing stopped.')
 }catch{msg('Share cancelled or blocked. Allow screen recording for Chrome on macOS, or retry sharing this tab.')}
};
loadSDK();
</script></html>"""

def issue():
    name='pitwall-'+secrets.token_hex(12)
    token=(api.AccessToken().with_identity('driver-'+secrets.token_hex(6))
        .with_ttl(timedelta(minutes=5))
        .with_grants(api.VideoGrants(room_join=True,room=name))
        .with_room_config(api.RoomConfiguration(agents=[api.RoomAgentDispatch(agent_name='pitwall')]))
        .to_jwt())
    return json.dumps({'url':os.environ['LIVEKIT_URL'],'token':token}).encode()

class Handler(BaseHTTPRequestHandler):
    def send(self,body,mime):
        self.send_response(200)
        for k,v in {'Cache-Control':'no-store','Content-Type':mime,'Content-Length':str(len(body)),
                    'X-Frame-Options':'SAMEORIGIN','Referrer-Policy':'no-referrer'}.items():
            self.send_header(k,v)
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.headers.get('Host')!='localhost:8766' or self.path not in ('/', '/race'):
            return self.send_error(404)
        if self.path=="/race":return self.send(race_html,"text/html; charset=utf-8")
        self.send(PAGE.replace('__DASH__',dashboard).encode(),'text/html; charset=utf-8')
    def do_POST(self):
        if (self.path!='/join' or self.headers.get('Host')!='localhost:8766'
            or self.headers.get('Origin')!=SITE or self.headers.get('X-Radio')!='join'):
            return self.send_error(403)
        try:
            data=issue()
        except Exception as e:
            print('Token error:',type(e).__name__)
            return self.send_error(500)
        self.send(data,'application/json')

if __name__=='__main__':
    load_dotenv(Path.cwd()/'.env',override=True)
    for k in ('LIVEKIT_URL','LIVEKIT_API_KEY','LIVEKIT_API_SECRET'):
        if not os.getenv(k):sys.exit('Missing '+k+' in pitwall-ai/.env')
    if urlparse(os.environ['LIVEKIT_URL']).scheme!='wss':sys.exit('LIVEKIT_URL must start with wss://')
    dashboard='http://localhost:'+str(int(sys.argv[1]) if len(sys.argv)>1 else 8501)
    print("Preparing Monza replay...",flush=True)
    race_html=subprocess.check_output([str(Path.cwd()/'.venv/bin/python'),str(Path(__file__).resolve()),'--render'])
    issue() # verify SDK methods locally without connecting
    with ThreadingHTTPServer(('127.0.0.1',8766),Handler) as server:
        print('PITWALL RADIO  '+SITE+'  |  Dashboard: '+dashboard,flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
