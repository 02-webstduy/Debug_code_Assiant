from er import normalize_name


def test_normalize_name_strips_spaces():
    assert normalize_name(" Alice ") == "alice"


def test_normalize_name_strips_tabs_and_newlines():
    assert normalize_name("\tBob\n") == "bob"
