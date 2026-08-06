from er import parse_numbers


def test_parse_numbers_ignores_blank_lines():
    assert parse_numbers("1\n\n2\n3\n") == [1, 2, 3]
