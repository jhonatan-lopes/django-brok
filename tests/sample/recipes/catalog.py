from brok import register
from tests.sample import constants, factories, models


@register("categories")
def seed_categories() -> None:
    factories.CategoryFactory.create_batch(constants.CATEGORIES)


@register("products", depends_on=["categories"])
def seed_products() -> None:
    categories = models.Category.objects.order_by("pk")

    for category in categories:
        factories.ProductFactory.create_batch(
            constants.PRODUCTS_PER_CATEGORY, category=category
        )
