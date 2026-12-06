"""Kategoria elektronika: rozpoznanie modelu z katalogu (config.json → catalog), bez akcesoriów i sprzętu odnawianego."""

import core
from core import compact, fold

NAME = "Perełki Elektronika"
EMOJI = "🎧"


def _must(entry):
    return [[compact(a) for a in m.split("|")] for m in entry["must"]]


def _product(entry, cfg):
    return {"key": "el:" + compact(entry["name"]), "name": entry["name"], "query": entry.get("query", entry["name"]).lower(),
            "must": _must(entry), "must_re": [], "exclude_exact": entry.get("exclude", []),
            "exclude": cfg.get("elektronika", {}).get("exclude_comps", [])}


def match(deal, cfg):
    ec = cfg.get("elektronika", {})
    title = fold(deal["title"])
    bad = core.word_re(ec.get("exclude_deal", []))
    if bad and bad.search(title):
        return None                                         # akcesoria, odnawiane, używane, części
    ct = core.spaced(deal["title"])
    best, best_len = None, 0
    for entry in cfg.get("catalog", []):
        must = _must(entry)
        if not core.has_all(ct, must):
            continue
        ex = core.word_re(entry.get("exclude", []), exact=True)
        if ex and ex.search(title):
            continue
        n = sum(max(len(a) for a in alts) for alts in must)
        if n > best_len:                                    # najbardziej szczegółowy model wygrywa
            best, best_len = entry, n
    return _product(best, cfg) if best else None


def is_general(deal, cfg):
    """Błąd cenowy na sprzęt marki z katalogu, choć model nie jest w katalogu."""
    if not deal["is_err"]:
        return False
    brands = core.word_re(cfg.get("elektronika", {}).get("brands", []))
    return bool(brands and brands.search(fold(deal["title"])))


def enrich(product, deal, cfg, state, rates):
    entry = next((e for e in cfg.get("catalog", []) if "el:" + compact(e["name"]) == product["key"]), {})
    info = {"lines": []}
    if entry.get("rrp_pln"):
        info["rrp_pln"], info["rrp_src"] = entry["rrp_pln"], "katalog"
    if entry.get("note"):
        info["lines"].append("💡 " + entry["note"])
    return info


def status_lines(state, cfg):
    return [f"Modeli w katalogu: {len(cfg.get('catalog', []))}"]
