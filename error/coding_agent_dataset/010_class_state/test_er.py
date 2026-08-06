from er import Cart


def test_cart_items_do_not_leak_between_instances():
    first = Cart()
    second = Cart()

    first.add("apple")

    assert first.count() == 1
    assert second.count() == 0
