from factory.random import randgen

from brok import register
from tests.sample import constants, factories, models


@register("orders", depends_on=["users"])
def seed_orders() -> None:
    users = models.User.objects.order_by("pk")

    for user in users:
        factories.OrderFactory.create_batch(constants.ORDERS_PER_USER, user=user)


@register("order_items", depends_on=["orders", "products"])
def seed_order_items() -> None:
    orders = models.Order.objects.order_by("pk")
    products = list(models.Product.objects.order_by("pk"))

    for order in orders:
        # From the list of product ids, take a random sample of N products
        number_of_products_in_order = randgen.randint(
            constants.MIN_ITEMS_PER_ORDER,
            min(constants.MAX_ITEMS_PER_ORDER, len(products)),
        )

        random_products = randgen.sample(products, number_of_products_in_order)

        for product in random_products:
            factories.OrderItemFactory(order=order, product=product)
