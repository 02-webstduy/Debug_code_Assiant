from er import average


def test_average_numbers():
    assert average([2, 4, 6]) == 4


def test_average_empty_list_returns_zero():
    assert average([]) == 0
