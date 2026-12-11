"""Käivitus: python -m oksjon [--input fail.json] [--top 20] [--no-wayback]

Teeb järgmist:
1. laeb EIS oksjoninimekirja (või --input faili),
2. hindab kõik domeenid nime põhjal,
3. kontrollib veebiarhiivi parimate kohta,
4. kirjutab out/YYYY-MM-DD/ kausta: brief.md, candidates.csv, scored.json.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from . import brief, fetch, score, wayback

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="oksjon", description="EIS .ee domeenioksjoni päevane ülevaade")
    p.add_argument("--input", help="kohalik auctions.json (kui võrgust ei saa)")
    p.add_argument("--top", type=int, help="mitu domeeni ülevaatesse (vaikimisi config.json)")
    p.add_argument("--no-wayback", action="store_true", help="jäta veebiarhiivi kontroll vahele")
    p.add_argument("--out", default=str(ROOT / "out"), help="väljundkaust")
    p.add_argument("--config", default=str(ROOT / "config.json"))
    args = p.parse_args(argv)

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    top_n = args.top or config.get("top_n", 20)

    try:
        auctions, cache = fetch.load_auctions(args.input, ROOT / "data")
    except Exception as e:  # võrguviga vms
        print(f"Oksjoninimekirja ei saanud kätte: {e}", file=sys.stderr)
        print("Lae https://auction.internet.ee/auctions.json käsitsi alla ja anna --input.", file=sys.stderr)
        return 2
    if not auctions:
        print("Oksjonil pole täna ühtegi domeeni.")
        return 0

    keep, avoid = score.rank([a.domain for a in auctions], config)

    # Veebiarhiiv: kontrolli laiemat valikut kui top, sest ajalugu võib järjekorda muuta.
    checked = 0
    if not args.no_wayback:
        pool = keep[: config.get("wayback_top_n", 12) + 8]
        results = wayback.check_many([s.domain for s in pool])
        for s in pool:
            wb = results.get(s.domain)
            if wb is not None:
                checked += 1
            score.apply_wayback(s, wb)
        keep.sort(key=lambda s: -s.score)

    top = keep[:top_n]
    for s in top:
        s.max_bid = score.suggest_bid(s, config["bid_tiers"])
    top.sort(key=lambda s: (-s.max_bid, -s.score))

    day = datetime.now().strftime("%Y-%m-%d")
    out = Path(args.out) / day
    out.mkdir(parents=True, exist_ok=True)
    ends_at = max(a.ends_at for a in auctions)
    md = brief.render_markdown(datetime.now().strftime("%d.%m"), len(auctions), ends_at, top,
                               avoid, config.get("vat_rate", 0.24), checked,
                               config.get("timezone", "Europe/Tallinn"))
    (out / "brief.md").write_text(md, encoding="utf-8")
    (out / "candidates.csv").write_text(brief.render_csv(day, top), encoding="utf-8")
    (out / "scored.json").write_text(json.dumps(
        {"date": day, "source": str(cache), "total": len(auctions),
         "top": [s.as_dict() for s in top],
         "rest": [s.as_dict() for s in keep[top_n:]],
         "avoid": [s.as_dict() for s in avoid]},
        ensure_ascii=False, indent=1), encoding="utf-8")

    print(md)
    print(f"Failid: {out}/brief.md, candidates.csv, scored.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
