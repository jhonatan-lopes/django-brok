# django-brok

**Seed your local database with reproducible, synthetic data tailored to your Django app.**

With brok, you write small Python functions called *recipes*. Each one creates one slice of
your data, such as organisations, users, products or orders. You declare which recipes depend on which,
and brok runs them in the right order inside a single transaction:

```python
# shop/recipes.py
from brok import register

from shop import factories
from shop.models import Category


@register("categories")
def seed_categories() -> None:
    factories.CategoryFactory.create_batch(3)


@register("products", depends_on=["categories"])
def seed_products() -> None:
    for category in Category.objects.order_by("pk"):
        factories.ProductFactory.create_batch(4, category=category)
```

```console
$ python manage.py brok
Running recipes...
Running recipe: categories
Recipe 'categories' completed successfully
Running recipe: products
Recipe 'products' completed successfully
```

Every developer, CI job and test run that uses the same recipes and the same seed gets
**exactly the same data**.

:::{note}
django-brok is in **alpha**. The API may change between minor releases until 1.0.
:::

```{toctree}
:maxdepth: 2
:caption: Introduction

why
getting-started
```

```{toctree}
:maxdepth: 2
:caption: Guides

guides/recipes
guides/factory-boy
guides/deterministic-seeding
guides/bdd
```

```{toctree}
:maxdepth: 2
:caption: Reference

reference
contributing
```
