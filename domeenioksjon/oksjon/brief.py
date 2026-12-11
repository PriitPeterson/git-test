"""Päevase ülevaate (Markdown) ja Kandidaadid-lehe ridade (CSV) koostamine."""

from __future__ import annotations

import csv
import io
from datetime import datetime
from zoneinfo import ZoneInfo

from .score import Scored

SHEET_COLUMNS = [
    "Oksjoni kuupäev", "Domeen", "Kategooria", "Põhjendus",
    "Soovitatud max panus ilma KM", "Minu panus", "Tulemus", "Võiduhind", "Märkmed",
]


def _closing(ends_at: str, tz: str = "Europe/Tallinn") -> str:
    try:
        dt = datetime.fromisoformat(ends_at.replace("Z", "+00:00")).astimezone(ZoneInfo(tz))
        return dt.strftime("%d.%m kell %H.%M")
    except ValueError:
        return ends_at or "teadmata"


def render_markdown(day: str, total: int, ends_at: str, top: list[Scored],
                    avoid: list[Scored], vat: float, wayback_checked: int,
                    tz: str = "Europe/Tallinn") -> str:
    total_bid = sum(s.max_bid for s in top)
    lines = [
        f"**Domeenioksjon {day}: top {len(top)}** ({total} domeeni, sulguvad **{_closing(ends_at, tz)}**)",
        "",
        f"Panused on ilma KM-ita. Kogusumma on **{total_bid} €**, koos KM-iga umbes "
        f"{round(total_bid * (1 + vat))} €.",
        "",
        "| # | Domeen | Max panus | Miks |",
        "|---|---|---|---|",
    ]
    for i, s in enumerate(top, 1):
        why = ", ".join(s.reasons) or s.category
        lines.append(f"| {i} | {s.domain} | {s.max_bid} € | {why} |")
    if avoid:
        lines += ["", "**Väldi:** " + "; ".join(f"{s.domain} ({s.avoid})" for s in avoid[:15])
                  + (f" ja veel {len(avoid) - 15}" if len(avoid) > 15 else "") + "."]
    lines += ["", f"Veebiarhiivi kontrollisin {wayback_checked} domeeni puhul."]
    return "\n".join(lines) + "\n"


def render_csv(day: str, top: list[Scored]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(SHEET_COLUMNS)
    for s in top:
        w.writerow([day, s.domain, s.category, ", ".join(s.reasons), s.max_bid,
                    "", "Ootel", "", ""])
    return buf.getvalue()
