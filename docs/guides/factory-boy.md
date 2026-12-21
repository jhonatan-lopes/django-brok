# Using brok with factory-boy

brok decides *what runs and when*. [factory-boy](https://factoryboy.readthedocs.io/) decides
*what each object looks like*. Together, recipes stay short and the data looks realistic.

You probably already have factories for your test suite, and brok can reuse them.

## Example models

```python
# shop/models.py
from django.db import models


class Category(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=100)


class Product(models.Model):
    sku = models.CharField(max_length=32)
    name = models.CharField(max_length=100)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)


class Order(models.Model):
    reference = models.CharField(max_length=32, unique=True)


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveSmallIntegerField(default=1)
```

## Factories

```python
# shop/factories.py
import factory

from factory.django import DjangoModelFactory

from shop import models


class CategoryFactory(DjangoModelFactory):
    class Meta:
        model = models.Category

    slug = factory.Sequence(lambda n: f"category-{n}")
    name = factory.LazyAttribute(lambda obj: obj.slug.replace("-", " ").title())


class ProductFactory(DjangoModelFactory):
    class Meta:
        model = models.Product

    sku = factory.Faker("numerify", text="SKU-#####")
    name = factory.Faker("catch_phrase")
    category = factory.SubFactory(CategoryFactory)


class OrderFactory(DjangoModelFactory):
    class Meta:
        model = models.Order

    reference = factory.Sequence(lambda n: f"REF-{n:05d}")


class OrderItemFactory(DjangoModelFactory):
    class Meta:
        model = models.OrderItem

    order = factory.SubFactory(OrderFactory)
    product = factory.SubFactory(ProductFactory)
    quantity = factory.Faker("random_int", min=1, max=5)
```

## Recipes

Each recipe creates its objects through the factories. Recipes that depend on others
**read existing rows** and pass them in explicitly, instead of letting `SubFactory` create
new parents:

```python
# shop/recipes.py
from factory.random import randgen

from brok import register
from shop import factories, models


CATEGORIES = 3
PRODUCTS_PER_CATEGORY = 4
ORDERS = 10


@register("categories")
def seed_categories() -> None:
    factories.CategoryFactory.create_batch(CATEGORIES)


@register("products", depends_on=["categories"])
def seed_products() -> None:
    for category in models.Category.objects.order_by("pk"):
        factories.ProductFactory.create_batch(PRODUCTS_PER_CATEGORY, category=category)


@register("orders", depends_on=["products"])
def seed_orders() -> None:
    products = list(models.Product.objects.order_by("pk"))

    for order in factories.OrderFactory.create_batch(ORDERS):
        for product in randgen.sample(products, k=randgen.randint(1, 3)):
            factories.OrderItemFactory(order=order, product=product)
```

A few things to note:

- **Pass parents in explicitly** (`category=category`). Otherwise `SubFactory` creates a
  fresh category for every product, and your dataset no longer matches what the
  `categories` recipe intended.
- **Use `factory.random.randgen`** for random choices in recipes. factory-boy and Faker
  share this generator, so the factory-boy seeder controls all of it (see
  [seeding](#seeding)).
- **Always `order_by()`** before making random choices from a queryset. Without an explicit
  order, the database may return rows in any order, and the same seed would then pick
  different objects.

## Seeding

Register the factory-boy seeder once, in any `recipes` module. Then `brok --seed 42`
reseeds factory-boy and Faker, and restarts every factory's sequence counter:

```python
from brok import seeder
from brok.contrib.factory_boy import seed_factory_boy


seeder(seed_factory_boy)
```

See {doc}`deterministic-seeding` for the details.

## Traits for feature-specific data

[Traits](https://factoryboy.readthedocs.io/en/stable/reference.html#traits) make it easy to
write a recipe for the exact states a feature needs. Assuming `Order` also had a `status`
field:

```python
class OrderFactory(DjangoModelFactory):
    class Meta:
        model = models.Order

    reference = factory.Sequence(lambda n: f"REF-{n:05d}")
    status = "paid"

    class Params:
        refunded = factory.Trait(status="refunded")


@register("refunded_orders", depends_on=["orders"])
def seed_refunded_orders() -> None:
    factories.OrderFactory.create_batch(3, refunded=True)
```

## Without factory-boy

factory-boy is optional. A recipe is any function, so `Model.objects.create(...)`,
`bulk_create`, or calls to your own service layer all work. brok seeds Python's `random`
module on its own. Other generators need a seeder (see {doc}`deterministic-seeding`).
