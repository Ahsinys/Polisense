import pytest

from backend.nlp.parser import detect_policy


@pytest.mark.parametrize("headline,policy,direction", [
    ("Petrol price increased by Rs 14", "petrol", "increase"),
    ("PETROL PRICE CUT BY RS 8!", "petrol", "decrease"),
    ("No increase in petrol price", "petrol", "unchanged"),
    ("Diesel up, petrol unchanged", "unsupported", "unclear"),
    ("Diesel price raised by Rs 10", "unsupported", "unclear"),
    ("Petrol price goes up, then down", "petrol", "unclear"),
])
def test_type_and_direction(headline, policy, direction):
    r = detect_policy(headline)
    assert (r["policy_type"], r["direction"]) == (policy, direction)


@pytest.mark.parametrize("headline", ["Cricket team wins", "", None])
def test_unrelated_or_empty(headline):
    assert detect_policy(headline) is None


def test_proposed_is_flagged():
    r = detect_policy("Govt proposes petrol price hike")
    assert r["certainty"] == "proposed_or_rumour"
    assert r["message"] == "proposed - not final"


def test_from_to_compares_prices():
    r = detect_policy("Petrol price moved from Rs 250 to Rs 262")
    assert r["direction"] == "increase"


def test_fake_news_is_not_policy():
    r = detect_policy("Fake post about petrol price goes viral")
    assert r["policy_type"] == "not_policy"