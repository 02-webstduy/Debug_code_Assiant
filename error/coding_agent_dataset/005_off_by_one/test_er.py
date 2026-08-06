from er import sum_items


def test_sum_items_includes_last_item():
    assert sum_items([1, 2, 3]) == 6


def test_sum_single_item():
    assert sum_items([5]) == 5
