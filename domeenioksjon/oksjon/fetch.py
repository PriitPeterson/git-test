"""EIS .ee oksjoninimekirja allalaadimine ja vahemällu salvestamine."""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

AUCTIONS_URL = "https://auction.internet.ee/auctions.json"
USER_AGENT = "domeenioksjon/1.0 (+daily auction brief)"


@dataclass(frozen=True)
class Auction:
    domain: str          # nagu EIS-is, nt "jõulukink.ee"
    ends_at: str         # ISO aeg
    starts_at: str = ""
    auction_type: str = ""
    id: str = ""

    @property
    def name(self) -> str:
        """Domeen ilma .ee lõputa, väiketähtedes."""
        d = self.domain.lower().strip()
        return d[:-3] if d.endswith(".ee") else d


def _parse(raw: list[dict]) -> list[Auction]:
    out = []
    for item in raw:
        domain = item.get("domain_name") or item.get("domain") or ""
        if not domain:
            continue
        out.append(
            Auction(
                domain=domain.strip().lower(),
                ends_at=str(item.get("ends_at", "")),
                starts_at=str(item.get("starts_at", "")),
                auction_type=str(item.get("auction_type", "")),
                id=str(item.get("id", "")),
            )
        )
    return out


def fetch_raw(url: str = AUCTIONS_URL, timeout: int = 30) -> list[dict]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def load_auctions(input_path: str | None, cache_dir: Path) -> tuple[list[Auction], Path]:
    """Loeb nimekirja failist (kui antud) või EIS-ist ja salvestab koopia data/ kausta."""
    if input_path:
        raw = json.loads(Path(input_path).read_text(encoding="utf-8"))
    else:
        raw = fetch_raw()
    cache_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d")
    cache_file = cache_dir / f"auctions-{stamp}.json"
    if not input_path or Path(input_path).resolve() != cache_file.resolve():
        cache_file.write_text(json.dumps(raw, ensure_ascii=False, indent=1), encoding="utf-8")
    return _parse(raw), cache_file
