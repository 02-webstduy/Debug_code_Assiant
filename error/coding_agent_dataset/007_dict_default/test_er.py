from er import get_score


def test_existing_score():
    assert get_score({"alice": 10}, "alice") == 10


def test_missing_score_defaults_to_zero():
    assert get_score({"alice": 10}, "bob") == 0
