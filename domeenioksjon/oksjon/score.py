"""Domeenide esmane hindamine nime põhjal.

See on eelfilter, mitte lõplik otsus: Claude vaatab top-kandidaadid üle (vt CLAUDE.md)
ja võib järjekorda ning panuseid muuta. Reeglid tulenevad Priidu senistest ostudest:
ta ostab peamiselt miinimumhinna lähedal (5–15 € ilma KM-ita) ja müüb domeeni
kas puhtalt edasi või koos veebilehega.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Kommertsmärksõnad -> kategooria. Võtmed on sõnatüved, otsitakse alamstringina.
KEYWORDS: dict[str, str] = {
    # e-kaubandus
    "pood": "e-pood", "shop": "e-pood", "store": "e-pood", "market": "e-pood",
    "kaubamaja": "e-pood", "tarbed": "e-pood", "tooted": "e-pood", "outlet": "e-pood",
    "stock": "e-pood", "sale": "e-pood", "hind": "e-pood", "kink": "e-pood",
    "gift": "e-pood", "box": "e-pood",
    # ehitus ja kodu
    "ehitus": "ehitus/kodu", "remont": "ehitus/kodu", "renov": "ehitus/kodu",
    "sisustus": "ehitus/kodu", "moobel": "ehitus/kodu", "mööbel": "ehitus/kodu",
    "furn": "ehitus/kodu", "uks": "ehitus/kodu", "aken": "ehitus/kodu",
    "katus": "ehitus/kodu", "paneel": "ehitus/kodu", "puit": "ehitus/kodu",
    "kivi": "ehitus/kodu", "stone": "ehitus/kodu", "klima": "ehitus/kodu",
    "kodu": "ehitus/kodu", "maja": "ehitus/kodu", "aed": "ehitus/kodu",
    "aia": "ehitus/kodu", "led": "ehitus/kodu", "lamp": "ehitus/kodu",
    "light": "ehitus/kodu", "valgust": "ehitus/kodu", "kaev": "ehitus/kodu",
    # teenused
    "teenus": "teenus", "hooldus": "teenus", "service": "teenus",
    "koristus": "teenus", "puhastus": "teenus", "pesu": "teenus",
    "abi": "teenus", "nou": "teenus", "nõu": "teenus", "konsult": "teenus",
    "oigus": "teenus", "õigus": "teenus", "jurist": "teenus", "finants": "teenus",
    "raamatupid": "teenus", "kool": "koolitus", "koolitus": "koolitus",
    "kursus": "koolitus", "cv": "teenus", "tood": "teenus", "tööd": "teenus",
    # kinnisvara ja finants
    "kinnisvara": "kinnisvara", "elupaik": "kinnisvara", "korter": "kinnisvara",
    "uur": "kinnisvara", "üür": "kinnisvara", "laen": "finants", "kindlustus": "finants",
    # auto ja transport
    "auto": "auto/transport", "rehv": "auto/transport", "rent": "auto/transport",
    "takso": "auto/transport", "buss": "auto/transport", "transport": "auto/transport",
    "logist": "auto/transport", "kuller": "auto/transport", "ladu": "auto/transport",
    "park": "auto/transport", "car": "auto/transport", "rooli": "auto/transport",
    # toit
    "toit": "toit", "liha": "toit", "grill": "toit", "catering": "toit",
    "kohvik": "toit", "resto": "toit", "pubi": "toit", "olle": "toit", "õlle": "toit",
    "vein": "toit", "tee": "toit", "kohv": "toit", "saadus": "toit", "talu": "toit",
    "pagar": "toit", "kook": "toit", "komm": "toit", "candy": "toit",
    # ilu, tervis, sport
    "ilu": "ilu/tervis", "beauty": "ilu/tervis", "spaa": "ilu/tervis",
    "spa": "ilu/tervis", "salong": "ilu/tervis", "lakk": "ilu/tervis",
    "massaaz": "ilu/tervis", "tervis": "ilu/tervis", "hamba": "ilu/tervis",
    "sport": "sport/hobi", "padel": "sport/hobi", "jousaal": "sport/hobi",
    "jõusaal": "sport/hobi", "fitness": "sport/hobi", "kalastus": "sport/hobi",
    "jaht": "sport/hobi", "ratsa": "sport/hobi", "poni": "sport/hobi",
    "golf": "sport/hobi", "teleskoop": "sport/hobi",
    # pere ja lemmikloomad
    "beebi": "pere", "baby": "pere", "laste": "pere", "lapse": "pere",
    "mangu": "pere", "mängu": "pere", "lemmik": "lemmikloomad", "koer": "lemmikloomad",
    "kass": "lemmikloomad", "pet": "lemmikloomad", "paw": "lemmikloomad",
    # energia
    "energia": "energia", "energy": "energia", "pellet": "energia",
    "paike": "energia", "päike": "energia", "solar": "energia", "tuul": "energia",
    "kutte": "energia", "kütte": "energia",
    # digi
    "veeb": "veeb/digi", "web": "veeb/digi", "digi": "veeb/digi", "seo": "veeb/digi",
    "turundus": "veeb/digi", "reklaam": "veeb/digi", "disain": "veeb/digi",
    "design": "veeb/digi", "stuudio": "veeb/digi", "studio": "veeb/digi",
    "media": "veeb/digi", "meedia": "veeb/digi", "app": "veeb/digi", "it": "veeb/digi",
    "andme": "veeb/digi", "data": "veeb/digi",
    # üritused ja hooaeg
    "fest": "üritused", "event": "üritused", "yritus": "üritused", "üritus": "üritused",
    "pidu": "üritused", "foto": "üritused", "joulu": "hooajaline", "jõulu": "hooajaline",
    "xmas": "hooajaline", "christmas": "hooajaline", "kevad": "hooajaline",
    "suve": "hooajaline",
}

# Levinud eesnimed, mille järgi märgitakse isikunime risk (lõpliku otsuse teeb Claude).
FIRST_NAMES = {
    "mari", "jaan", "peeter", "kati", "liis", "andres", "kristjan", "martin", "marko",
    "tiina", "anna", "maria", "kadri", "kristi", "toomas", "tanel", "rain", "siim",
    "priit", "margus", "aivar", "helen", "triin", "laura", "karl", "mihkel", "juhan",
    "ants", "jaanus", "sander", "kevin", "alex", "john", "anne", "eva", "elena",
}

NUMBER_SERIES = re.compile(r"^(\d+|[a-z]{1,2}\d{1,4}|\d{1,4}[a-z]{1,2})$")


@dataclass
class Scored:
    domain: str
    name: str
    score: float = 0.0
    category: str = "muu"
    reasons: list[str] = field(default_factory=list)
    avoid: str | None = None          # põhjus, kui domeen läheb "väldi" nimekirja
    speculative: bool = False         # lühike nimi, loterii
    max_bid: int = 0                  # soovitatud max panus ilma KM-ita
    wayback: dict | None = None       # {"first": "2019", "last": "2025-04", "count": n}

    def as_dict(self) -> dict:
        return {
            "domain": self.domain, "score": round(self.score, 1), "category": self.category,
            "reasons": self.reasons, "avoid": self.avoid, "speculative": self.speculative,
            "max_bid": self.max_bid, "wayback": self.wayback,
        }


def decode_name(name: str) -> str:
    """Punycode (xn--) -> täpitähed."""
    if name.startswith("xn--"):
        try:
            return name.encode("ascii").decode("idna")
        except UnicodeError:
            return name
    return name


def _ascii_fold(s: str) -> str:
    return s.translate(str.maketrans("õäöüšž", "oaousz"))


def score_domain(domain: str, config: dict) -> Scored:
    raw = domain.lower().removesuffix(".ee")
    name = decode_name(raw)
    folded = _ascii_fold(name)
    s = Scored(domain=f"{name}.ee", name=name)

    # --- väldi ---
    for tm in config.get("trademarks", []):
        # lühikesed märgid (n26, bmw) ainult täpse vaste või numbrilõpuga, muidu alamstring
        hit = (folded == tm or re.fullmatch(re.escape(tm) + r"\d*", folded)) if len(tm) <= 4 else tm in folded
        if hit:
            s.avoid = f"kaubamärgi risk ({tm})"
            return s
    for w in config.get("avoid_words", []):
        if w in folded:
            s.avoid = f"riskivaldkond ({w})"
            return s
    if NUMBER_SERIES.match(folded):
        s.avoid = "number- või tähe+numbri seeria"
        return s
    if folded in FIRST_NAMES or any(folded == f + f2 for f in FIRST_NAMES for f2 in FIRST_NAMES):
        s.avoid = "isikunimi"
        return s

    letters = re.sub(r"[^a-z]", "", folded)
    length = len(name)

    # --- pikkus ---
    if length <= 3 and name.isalpha():
        s.score += 30
        s.speculative = True
        s.reasons.append("kolm tähte, spekulatiivne")
    elif length <= 5 and re.search(r"[aeiouy]", letters):
        s.score += 22
        s.reasons.append("lühike nimi")
    elif length <= 5:
        s.score += 4
    elif length <= 10:
        s.score += 14
    elif length <= 15:
        s.score += 8
    else:
        s.score -= 4
        s.reasons.append("pikk nimi")

    # --- märksõnad ---
    hits = [(k, c) for k, c in KEYWORDS.items() if len(k) >= 3 and k in folded]
    if hits:
        cats: dict[str, int] = {}
        for k, c in hits:
            cats[c] = cats.get(c, 0) + len(k)
        s.category = max(cats, key=cats.get)
        s.score += min(10 + 3 * len(hits), 22)
        best = max(hits, key=lambda h: len(h[0]))[0]
        s.reasons.append(f"märksõna „{best}”")

    # --- Priidu oma valdkonnad ---
    for theme, words in config.get("fit_themes", {}).items():
        if any(_ascii_fold(w) in folded for w in words):
            s.score += 5
            s.reasons.append(f"sobib sinu valdkonda ({theme})")
            break

    # --- miinused ---
    if "-" in name:
        s.score -= 8
        s.reasons.append("sidekriips")
    if re.search(r"\d", name):
        s.score -= 6
        if "24" in name:
            s.reasons.append("„24” nõrgendab")
    if name != folded:
        s.score -= 3
        s.reasons.append("täpitähtedega (IDN)")
    if letters and not re.search(r"[aeiouy]", letters):
        s.score -= 10
        s.reasons.append("raskesti hääldatav")

    return s


def apply_wayback(s: Scored, wb: dict | None) -> None:
    s.wayback = wb
    if not wb or not wb.get("count"):
        return
    last_year = int(str(wb.get("last", "0"))[:4] or 0)
    if last_year >= 2024:
        s.score += 8
        s.reasons.append(f"sait oli olemas veel {wb['last']}")
    elif last_year >= 2019:
        s.score += 5
        s.reasons.append(f"sait oli {last_year}")
    else:
        s.score += 2


def suggest_bid(s: Scored, tiers: list[int]) -> int:
    """Paaritud summad, et jääda napilt üle konkurentide ümmarguste pakkumiste."""
    if s.avoid:
        return 0
    if s.speculative:
        return tiers[-1]
    # score ~10..55 -> tier index
    idx = int((s.score - 12) / 3.5)
    idx = max(0, min(idx, len(tiers) - 2))
    return tiers[idx]


def rank(domains: list[str], config: dict) -> tuple[list[Scored], list[Scored]]:
    scored = [score_domain(d, config) for d in domains]
    keep = sorted((s for s in scored if not s.avoid), key=lambda s: -s.score)
    avoid = [s for s in scored if s.avoid]
    return keep, avoid
