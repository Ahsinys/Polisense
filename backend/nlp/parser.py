"""US-07 / POLI-15: policy type and direction from an English headline.

Rule-based (spaCy tokenizer + phrase matching, regular expressions).
It never guesses: conflicting or missing signals give direction 'unclear'.
"""
from __future__ import annotations

import re

import spacy
from spacy.matcher import PhraseMatcher

_nlp = spacy.blank("en")


def _matcher(terms: list[str]) -> PhraseMatcher:
    m = PhraseMatcher(_nlp.vocab, attr="LOWER")
    m.add("T", [_nlp.make_doc(t) for t in terms])
    return m


PETROL = _matcher(["petrol", "petroleum price", "petroleum prices", "motor spirit",
                   "fuel price", "fuel prices", "pol prices", "petroleum products"])
OTHER = _matcher(["diesel", "hsd", "lpg", "cng", "kerosene", "electricity", "power tariff",
                  "gas tariff", "tax", "levy"])

# words that show the headline is about a PRICE decision
PRICE = re.compile(r"\b(price|prices|rate|rates|rs\.?\s*\d+|per lit(er|re)|hike[ds]?|cut[s]?|slash\w*)\b", re.I)
FROM_TO = re.compile(r"\bfrom\s+rs\.?\s*(\d+)\s+to\s+rs\.?\s*(\d+)", re.I)
NOT_POLICY = re.compile(r"\b(falsely|fake|fact[- ]?check|protests? against|calculator|neighbou?ring countries)\b", re.I)
UNCHANGED = re.compile(r"\b(unchanged|maintain(s|ed)?|no (change|increase|hike)|remains? (the )?same|"
                       r"keeps? .{0,40}\b(price|prices)\b|status quo)", re.I)
UP = re.compile(r"\b(increas\w*|hike[ds]?|rais\w*|rise[sn]?|rose|up|jump\w*|surge[ds]?|soar\w*|costlier)\b", re.I)
DOWN = re.compile(r"\b(decreas\w*|cuts?|reduc\w*|slash\w*|fall[s]?|fell|drop\w*|down|lower\w*|cheaper|relief)\b", re.I)
PROPOSED = re.compile(r"\b(propos\w*|may|might|likely|expected|could|set to|announce to|summary (sent|moved)|"
                      r"considering|rumou?rs?|sources?)\b", re.I)


def detect_policy(headline: str) -> dict | None:
    """Return None for empty or unrelated text, otherwise the interpretation."""
    text = " ".join((headline or "").split())
    # drop a trailing " - Publisher" so the outlet name is not read as a signal
    text = re.sub(r"\s+[-|–]\s+[^-|–]{2,40}$", "", text) or text
    if not text:
        return None
    doc = _nlp(text)
    petrol, other = bool(PETROL(doc)), bool(OTHER(doc))
    if not petrol and not other:
        return None

    certainty = "proposed_or_rumour" if PROPOSED.search(text) else "confirmed"
    result = {"policy_type": "petrol", "direction": "unclear", "certainty": certainty,
              "status": "ok", "message": ""}

    if not petrol or (other and UNCHANGED.search(text) and re.search(r"\bdiesel\b", text, re.I)):
        result.update(policy_type="unsupported", message="Unsupported policy")
        return result
    if NOT_POLICY.search(text) or not PRICE.search(text):
        result.update(policy_type="not_policy")
        return result

    prices = FROM_TO.search(text)
    if prices:
        old, new = int(prices.group(1)), int(prices.group(2))
        if new > old:
            result["direction"] = "increase"
        elif new < old:
            result["direction"] = "decrease"
    elif UNCHANGED.search(text):
        result["direction"] = "unchanged"
    else:
        up, down = bool(UP.search(text)), bool(DOWN.search(text))
        if up != down:
            result["direction"] = "increase" if up else "decrease"
    if result["direction"] == "unclear":
        result.update(status="uncertain", message="Please confirm the direction")
    if certainty == "proposed_or_rumour":
        result["message"] = "proposed - not final"
    return result