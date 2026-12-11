import json
from pathlib import Path

from oksjon import brief, score

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def s(domain):
    return score.score_domain(domain, CONFIG)


def test_avoid_rules():
    assert s("n26.ee").avoid
    assert s("vinylcasino.ee").avoid
    assert s("k57.ee").avoid
    assert s("0002.ee").avoid
    assert s("mari.ee").avoid
    assert s("myerasmus.ee").avoid


def test_short_trademark_needs_exact_match():
    # "lhv" on kaubamärk, aga "metastuudio" ei tohi "meta" pärast välja kukkuda
    assert s("lhv.ee").avoid
    assert not s("metastuudio.ee").avoid


def test_idn_decoded():
    r = s("xn--julukink-e4a.ee")
    assert r.domain == "jõulukink.ee"
    assert r.category == "hooajaline"


def test_keyword_beats_random():
    assert s("beebitarbed.ee").score > s("trendpoint.ee").score


def test_three_letters_speculative_max_bid():
    r = s("kaz.ee")
    assert r.speculative
    assert score.suggest_bid(r, CONFIG["bid_tiers"]) == CONFIG["bid_tiers"][-1]


def test_bids_are_odd_tiers():
    for d in ["xshop.ee", "hooldusteenus.ee", "trendpoint.ee", "aiasaadused.ee"]:
        assert score.suggest_bid(s(d), CONFIG["bid_tiers"]) in CONFIG["bid_tiers"]


def test_wayback_bonus():
    r = s("elupaik.ee")
    before = r.score
    score.apply_wayback(r, {"first": "2015-01", "last": "2026-04", "count": 30})
    assert r.score > before
    assert any("2026-04" in x for x in r.reasons)


def test_brief_and_csv():
    keep, avoid = score.rank(["xshop.ee", "n26.ee", "elupaik.ee"], CONFIG)
    for k in keep:
        k.max_bid = score.suggest_bid(k, CONFIG["bid_tiers"])
    md = brief.render_markdown("11.12", 3, "2026-12-11T21:59:59Z", keep, avoid, 0.24, 0)
    assert "11.12 kell 23.59" in md
    assert "n26.ee" in md
    csv_text = brief.render_csv("2026-12-11", keep)
    assert csv_text.splitlines()[0].startswith("Oksjoni kuupäev,Domeen")
    assert len(csv_text.splitlines()) == 3
