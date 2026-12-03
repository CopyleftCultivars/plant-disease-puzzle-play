"""Checks for what the game sends to the relay.

A submission is one JSON object:
  {"version": 3, "device": "1a2b3c4d", "session": "5e6f7a8b", "records": [RECORD, ...]}
and each RECORD is one finished or skipped puzzle, as the game saves it:
  {"rid": "1a2b3c4d-12", "id": "pe533feda", "arm": "stock", "action": "submit",
   "pos": [[0, 2, 3], ...], "score": 2.4, "gaps": 7, "moves": 9, "undos": 1, "resets": 0,
   "seconds": 41.3, "lang": "en", "t": "2026-12-03T02:00:00.000Z"}

Anything else is refused. The checks only make sure a row has the right shape and sane sizes.
Whether a placement follows the puzzle's rules is checked later by scripts/score_solutions.py,
which has the puzzles. No field can carry free text, so nothing personal can get in by accident.
"""
import re

MAX_BODY = 64 * 1024
MAX_RECORDS = 200
HEX8 = re.compile(r"^[0-9a-f]{8}$")
RID = re.compile(r"^[0-9a-f]{8}-[0-9]{1,7}$")
PUZZLE_ID = re.compile(r"^[A-Za-z0-9_.-]{1,40}$")
ISO = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d{1,6})?Z$")
COUNTS = ("gaps", "moves", "undos", "resets")


class Invalid(ValueError):
    pass


def _int(x, lo, hi, name):
    if type(x) is not int or not lo <= x <= hi:
        raise Invalid(name)
    return x


def _num(x, lo, hi, name):
    if type(x) not in (int, float) or x != x or not lo <= x <= hi:
        raise Invalid(name)
    return float(x)


def record(r):
    if not isinstance(r, dict):
        raise Invalid("record")
    allowed = {"rid", "id", "arm", "action", "pos", "score", "seconds", "lang", "t", *COUNTS}
    if set(r) - allowed:
        raise Invalid("unknown field")
    if not isinstance(r.get("rid"), str) or not RID.match(r["rid"]):
        raise Invalid("rid")
    if not isinstance(r.get("id"), str) or not PUZZLE_ID.match(r["id"]):
        raise Invalid("id")
    if r.get("arm") not in ("stock", "fixup"):
        raise Invalid("arm")
    if r.get("action") not in ("submit", "skip"):
        raise Invalid("action")
    if r.get("lang") not in ("en", "es"):
        raise Invalid("lang")
    if not isinstance(r.get("t"), str) or not ISO.match(r["t"]):
        raise Invalid("t")
    pos = r.get("pos")
    if not isinstance(pos, list) or not 1 <= len(pos) <= 64:
        raise Invalid("pos")
    for col in pos:
        if not isinstance(col, list) or len(col) > 64:
            raise Invalid("pos")
        last = -1
        for v in col:
            _int(v, 0, 255, "pos")
            if v <= last:
                raise Invalid("pos")
            last = v
    out = {k: r[k] for k in ("rid", "id", "arm", "action", "lang", "t")}
    out["pos"] = pos
    out["score"] = _num(r.get("score"), -1e6, 1e6, "score")
    out["seconds"] = _num(r.get("seconds"), 0, 7 * 86400, "seconds")
    for k in COUNTS:
        out[k] = _int(r.get(k), 0, 10 ** 6, k)
    return out


def submission(body):
    """Return (device, session, [clean records]) or raise Invalid."""
    if not isinstance(body, dict) or body.get("version") != 3:
        raise Invalid("version")
    dev, ses = body.get("device"), body.get("session")
    if not isinstance(dev, str) or not HEX8.match(dev):
        raise Invalid("device")
    if not isinstance(ses, str) or not HEX8.match(ses):
        raise Invalid("session")
    recs = body.get("records")
    if not isinstance(recs, list) or not 1 <= len(recs) <= MAX_RECORDS:
        raise Invalid("records")
    clean = [record(r) for r in recs]
    if any(not c["rid"].startswith(dev + "-") for c in clean):
        raise Invalid("rid")
    return dev, ses, clean
