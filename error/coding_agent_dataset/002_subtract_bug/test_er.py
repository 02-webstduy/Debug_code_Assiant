from er import subtract


def test_subtract_two_numbers():
    assert subtract(10, 4) == 6


def test_subtract_can_be_negative():
    assert subtract(3, 10) == -7
