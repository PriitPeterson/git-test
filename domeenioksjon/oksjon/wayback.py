"""Veebiarhiivi (Wayback Machine) kontroll: kas domeenil on olnud sait ja millal viimati."""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

CDX_URL = "https://web.archive.org/cdx/search/cdx"
USER_AGENT = "domeenioksjon/1.0 (+daily auction brief)"


def _query(domain: str, timeout: int = 20) -> list[list[str]]:
    params = urllib.parse.urlencode({
        "url": domain,
        "output": "json",
        "fl": "timestamp,statuscode",
        "filter": "statuscode:200",
        "collapse": "timestamp:6",   # üks rida kuu kohta
        "limit": "500",
    })
    req = urllib.request.Request(f"{CDX_URL}?{params}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8").strip()
    rows = json.loads(body) if body else []
    return rows[1:] if rows else []   # esimene rida on päis


def check(domain: str, retries: int = 2, pause: float = 1.5) -> dict | None:
    """Tagastab {"first": "2019-03", "last": "2025-11", "count": 14} või None, kui päring ebaõnnestus.

    count=0 tähendab, et arhiivis pole ühtegi 200-vastusega lehte.
    """
    for attempt in range(retries + 1):
        try:
            rows = _query(domain)
            if not rows:
                return {"first": None, "last": None, "count": 0}
            stamps = sorted(r[0] for r in rows)
            fmt = lambda t: f"{t[:4]}-{t[4:6]}"
            return {"first": fmt(stamps[0]), "last": fmt(stamps[-1]), "count": len(stamps)}
        except Exception:
            if attempt < retries:
                time.sleep(pause * (attempt + 1) * 2)
    return None


def check_many(domains: list[str], pause: float = 1.5) -> dict[str, dict | None]:
    out = {}
    for d in domains:
        out[d] = check(d)
        time.sleep(pause)   # archive.org piirab kiireid päringuid
    return out
