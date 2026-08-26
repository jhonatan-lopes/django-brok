from brok.registry import get_registry


def test_sample_app_recipes_are_registered():
    assert {
        "organisations",
        "users",
        "categories",
        "products",
        "orders",
        "order_items",
    } <= set(get_registry())
