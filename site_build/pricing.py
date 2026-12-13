"""Validation and helpers for the pricing builder data (config.BUILDER)."""
import json
import re


def _ids(items, what):
    ids = [i["id"] for i in items]
    if len(set(ids)) != len(ids):
        raise ValueError(f"duplicate ids in {what}: {ids}")
    return set(ids)


def _check_price(v, what):
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        raise ValueError(f"price must be a non-negative int: {what}={v!r}")


_PAIR = r"(\d+(?:\.\d+)?)%?\s+(\d+(?:\.\d+)?)%?"


def _valid_polygon(clip) -> bool:
    """polygon(x% y%, x% y%, ...): at least three pairs of numbers, each within 0..100."""
    m = re.fullmatch(r"polygon\((.+)\)", clip) if isinstance(clip, str) else None
    if not m:
        return False
    pts = [re.fullmatch(_PAIR, p.strip()) for p in m.group(1).split(",")]
    return len(pts) >= 3 and all(p and 0 <= float(p.group(1)) <= 100 and 0 <= float(p.group(2)) <= 100 for p in pts)


def validate_backdrop_photos(photos: dict, boxes: dict, clips: dict, no_banner) -> None:
    """Banner tables must agree with the photo list: typos fail, and every photo has either a bottom-banner
    box + clip or is explicitly listed as having its banner at the top left."""
    for name, keys in (("BANNER_BOXES", boxes), ("BANNER_CLIPS", clips), ("NO_BANNER_IDS", no_banner)):
        extra = set(keys) - set(photos)
        if extra:
            raise ValueError(f"{name} names unknown backdrop photo(s): {sorted(extra)}")
    if set(boxes) != set(clips):
        raise ValueError(f"BANNER_BOXES and BANNER_CLIPS differ: {sorted(set(boxes) ^ set(clips))}")
    both = set(boxes) & set(no_banner)
    if both:
        raise ValueError(f"backdrop(s) both have a banner box and are in NO_BANNER_IDS: {sorted(both)}")
    missing = set(photos) - set(boxes) - set(no_banner)
    if missing:
        raise ValueError(f"backdrop(s) need a BANNER_BOXES/BANNER_CLIPS entry (or a NO_BANNER_IDS entry): {sorted(missing)}")


def validate_builder(data: dict, levels: list[str]) -> None:
    """Raise ValueError with a specific message when the builder config is inconsistent."""
    backdrops = {b["id"]: b for b in data["backdrops"]}
    _ids(data["backdrops"], "backdrops")
    for bid in backdrops:  # ids are used in image keys, file names and HTML ids
        if not isinstance(bid, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", bid):
            raise ValueError(f"backdrop id {bid!r} must be kebab-case (lowercase letters, digits, hyphens)")
    overlays = _ids(data["overlays"], "overlays")
    photos = _ids(data["photo"]["choices"], "photo choices")
    extras = _ids(data["extras"], "extras")
    _ids(data["presets"], "presets")
    _ids(data["instant"], "instant")
    if len(set(levels)) != len(levels):
        raise ValueError(f"duplicate levels: {levels}")
    if data.get("levels") != levels:
        raise ValueError(f"BUILDER['levels'] must equal the level order {levels}, got {data.get('levels')!r}")
    used = {b["level"] for b in data["backdrops"] if b["level"] is not None}
    for lv in used:
        if lv not in levels:
            raise ValueError(f"unknown level {lv!r} on a backdrop")
    hmin, hmax = data["hours"]["min"], data["hours"]["max"]

    # prices
    for b in data["backdrops"]:
        _check_price(b["price"], f"backdrop {b['id']}")
        if b["level"] is not None and b["level"] not in levels:
            raise ValueError(f"unknown level {b['level']!r} on backdrop {b['id']}")
        bn = b.get("banner", "missing")
        if bn == "missing":
            raise ValueError(f"backdrop {b['id']} needs a 'banner' key (a [x0, y0, x1, y1] box in % or null)")
        if bn is not None:
            ok = (isinstance(bn, list) and len(bn) == 4
                  and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in bn))
            if not ok or not (0 <= bn[0] < bn[2] <= 100 and 0 <= bn[1] < bn[3] <= 100):
                raise ValueError(f"backdrop {b['id']}: banner must be [x0, y0, x1, y1] in 0..100 with x0 < x1, y0 < y1")
            if b["level"] is None:
                raise ValueError(f"backdrop {b['id']} has no photo and cannot have a banner")
            # The clip polygon (and the CSS) assume the box runs to the photo's bottom-right corner.
            if bn[2] != 100 or bn[3] != 100:
                raise ValueError(f"backdrop {b['id']}: banner must end at the bottom-right corner (x1 = y1 = 100)")
        clip = b.get("banner_clip", "missing")
        if clip == "missing" or (clip is None) != (bn is None):
            raise ValueError(f"backdrop {b['id']}: banner_clip must be set exactly when banner is set")
        if clip is not None and not _valid_polygon(clip):
            raise ValueError(f"backdrop {b['id']}: banner_clip must be polygon(...) of 3+ 'x% y%' pairs within 0..100")
        if b["level"] is None and b["price"] != 0:
            raise ValueError(f"backdrop {b['id']} has no level and must be free")
    for o in data["overlays"]:
        _check_price(o["price"], f"overlay {o['id']}")
    for e in data["extras"]:
        _check_price(e["price"], f"extra {e['id']}")
    _check_price(data["filters"]["price"], "filters")
    _check_price(data["photo"]["surcharge"], "photo surcharge")
    for t in data["hours"]["tiers"]:
        _check_price(t["per_hour"], "tier per_hour")
    for p in data["presets"]:
        _check_price(p["price"], f"preset {p['id']}")
    for i in data["instant"]:
        _check_price(i["price"], f"instant {i['id']}")
        _check_price(i["extra_hour_price"], f"instant {i['id']} extra_hour_price")

    # tiers cover 1..max contiguously
    expect = 1
    for t in data["hours"]["tiers"]:
        if t["first"] != expect or t["last"] < t["first"]:
            raise ValueError(f"hour tiers must cover 1..{hmax} contiguously (problem at hour {expect})")
        expect = t["last"] + 1
    if expect != hmax + 1:
        raise ValueError(f"hour tiers must cover 1..{hmax} contiguously (end at {expect - 1})")

    starts = {p["id"] for p in data["presets"]} | {i["id"] for i in data["instant"]} | {"custom"}
    for s in data["own_backdrop_starts"]:
        if s not in starts:
            raise ValueError(f"own_backdrop_starts names unknown start {s!r}")
        if s in {p["id"] for p in data["presets"]} or s == "ready-set-booth":
            raise ValueError(f"own_backdrop_starts must not include {s!r}")

    def check_ids(entry, label, what):
        if entry["backdrop"] is not None and entry["backdrop"] not in backdrops:
            raise ValueError(f"{label}: unknown backdrop {entry['backdrop']!r}")
        if entry["overlay"] is not None and entry["overlay"] not in overlays:
            raise ValueError(f"{label}: unknown overlay {entry['overlay']!r}")
        for ph in entry["photo"]:
            if ph not in photos:
                raise ValueError(f"{label}: unknown photo option {ph!r}")
        for ex in entry["extras"]:
            if ex not in extras:
                raise ValueError(f"{label}: unknown extra {ex!r}")

    def check_state(label, st, overlay_choices, level):
        check_ids(st, f"{label} state", "state")
        if not (isinstance(st["hours"], int) and hmin <= st["hours"] <= hmax):
            raise ValueError(f"{label}: hours must be {hmin}..{hmax}")
        if len(st["photo"]) < data["photo"]["min"]:
            raise ValueError(f"{label}: needs at least {data['photo']['min']} photo option(s)")
        if st["overlay"] not in overlay_choices:
            raise ValueError(f"{label}: overlay {st['overlay']!r} is not in its overlay_choices")
        if st["backdrop"] == "own" and label not in data["own_backdrop_starts"]:
            raise ValueError(f"{label}: backdrop 'own' is not allowed for this start")

    for p in data["presets"]:
        if p["backdrop_level"] not in levels:
            raise ValueError(f"preset {p['id']}: unknown level {p['backdrop_level']!r}")
        if p["backdrop_level"] not in used:
            raise ValueError(f"preset {p['id']}: no backdrop uses level {p['backdrop_level']!r}")
        check_state(p["id"], p["state"], data["overlay_choices"], p["backdrop_level"])
        bl = backdrops[p["state"]["backdrop"]]["level"]
        if bl is None or levels.index(bl) > levels.index(p["backdrop_level"]):
            raise ValueError(f"preset {p['id']}: backdrop {p['state']['backdrop']!r} is outside its level")
    for i in data["instant"]:
        for c in i["overlay_choices"]:
            if c not in overlays:
                raise ValueError(f"{i['id']}: unknown overlay {c!r} in overlay_choices")
        check_state(i["id"], i["state"], i["overlay_choices"], i["included"]["backdrop_level"])
        inc = i["included"]
        if inc["backdrop_level"] is not None and inc["backdrop_level"] not in levels:
            raise ValueError(f"{i['id']}: unknown level {inc['backdrop_level']!r}")
        if inc["backdrop_level"] is not None and inc["backdrop_level"] not in used:
            raise ValueError(f"{i['id']}: no backdrop uses level {inc['backdrop_level']!r}")
        for bid in inc["backdrops"]:
            if bid not in backdrops:
                raise ValueError(f"{i['id']} included: unknown backdrop {bid!r}")
        if inc["overlay"] not in overlays:
            raise ValueError(f"{i['id']} included: unknown overlay {inc['overlay']!r}")
        for ph in inc["photo"]:
            if ph not in photos:
                raise ValueError(f"{i['id']} included: unknown photo option {ph!r}")
        for ex in inc["extras"]:
            if ex not in extras:
                raise ValueError(f"{i['id']} included: unknown extra {ex!r}")

    cs = data["custom_start"]
    if cs["hours"] is not None or cs["backdrop"] is not None:
        raise ValueError("custom_start hours and backdrop must be null")
    if cs["photo"] or cs["extras"]:
        raise ValueError("custom_start photo and extras must be empty")
    if cs["filters"] is not False:
        raise ValueError("custom_start filters must be false")
    if cs["overlay"] not in data["overlay_choices"]:
        raise ValueError(f"custom_start overlay {cs['overlay']!r} must be one of overlay_choices")


def hours_price(data: dict, hours: int) -> int:
    """A la carte hours price: sum of the tier rate for each hour 1..hours."""
    h = data["hours"]
    if isinstance(hours, bool) or not isinstance(hours, int) or not (h["min"] <= hours <= h["max"]):
        raise ValueError(f"hours must be an integer {h['min']}..{h['max']}, got {hours!r}")
    total = 0
    for n in range(1, hours + 1):
        total += next(t["per_hour"] for t in h["tiers"] if t["first"] <= n <= t["last"])
    return total


def max_custom_total(data: dict) -> int:
    """Highest possible a la carte total (used by the priceRange test)."""
    return (hours_price(data, data["hours"]["max"])
            + max(b["price"] for b in data["backdrops"])
            + max(o["price"] for o in data["overlays"])
            + data["photo"]["surcharge"]
            + data["filters"]["price"]
            + sum(e["price"] for e in data["extras"]))


def builder_json(data: dict) -> str:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
