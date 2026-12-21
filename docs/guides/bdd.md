# Behavioural (Gherkin) tests

Gherkin scenarios describe behaviour against a *world*: "Given a shop with three
categories…". brok lets you build that world from the same recipes you use for local
development, so you don't need to maintain a separate set of fixtures for BDD.

The examples below use [pytest-bdd](https://pytest-bdd.readthedocs.io/) and
[behave-django](https://behave-django.readthedocs.io/). The same idea works with any runner
that gives you database access before a scenario starts.

## Seed once per test session (pytest)

For read-heavy suites, seed once and let each test roll back its own changes. pytest-django
lets you extend the test database setup:

```python
# conftest.py
import pytest

from factory.random import reseed_random

import brok
from brok.runner import ConsoleReporter


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        reseed_random(42)
        brok.run(reporter=ConsoleReporter(verbosity=0))
```

Every test that uses the database (`db` fixture or `django_db` marker) now starts from the
seeded data. Its own writes are rolled back at the end, so the seeded data stays the same
for the next test.

:::{note}
Tests that use `transactional_db` or `django_db(transaction=True)` flush the database
afterwards, which removes the seeded data for the tests that follow. Keep those tests apart,
or reseed in them.
:::

## Seed per scenario (pytest-bdd)

When scenarios need different slices of data, seed in a step:

```gherkin
# features/checkout.feature
Feature: Checkout

  Scenario: A customer orders a product from the catalogue
    Given a seeded catalogue
    And a customer
    When the customer orders the first product
    Then the customer has 1 order
```

```python
# tests/test_checkout.py
import pytest

from factory.random import reseed_random
from pytest_bdd import given, scenarios, then, when

import brok
from brok.runner import ConsoleReporter
from shop.factories import CustomerFactory, OrderFactory, OrderItemFactory
from shop.models import Product


scenarios("../features/checkout.feature")


@pytest.fixture
def quiet():
    return ConsoleReporter(verbosity=0)


@given("a seeded catalogue")
def seeded_catalogue(db, quiet):
    reseed_random(42)
    # Only what this scenario needs, dependencies first:
    brok.run(["categories", "products"], reporter=quiet)


@given("a customer", target_fixture="customer")
def customer(db):
    return CustomerFactory()


@when("the customer orders the first product")
def order_first_product(customer):
    product = Product.objects.order_by("pk").first()
    order = OrderFactory(customer=customer)
    OrderItemFactory(order=order, product=product)


@then("the customer has 1 order")
def customer_has_one_order(customer):
    assert customer.orders.count() == 1
```

## Seed per scenario (behave-django)

behave-django calls a `django_ready` hook inside each scenario's transaction, which makes it
a natural place to seed:

```python
# features/environment.py
from factory.random import reseed_random

import brok
from brok.runner import ConsoleReporter


def django_ready(context):
    reseed_random(42)
    brok.run(reporter=ConsoleReporter(verbosity=0))
```

To seed different data per feature or scenario, check tags:

```python
def django_ready(context):
    reseed_random(42)

    if "catalogue" in context.tags:
        brok.run(["categories", "products"], reporter=ConsoleReporter(verbosity=0))
    else:
        brok.run(reporter=ConsoleReporter(verbosity=0))
```

## Tips

- **Refer to seeded data by stable keys**, such as "the first product", a slug, or a
  sequence-based reference like `REF-00001`, rather than by Faker-generated values like a
  product name. Upgrading Faker can change generated values even with the same seed. If you
  do assert on them, pin your Faker version.
- **When you pass a list, include its dependencies.** `brok.run(["products"])` doesn't run
  `categories` for you. See [running a subset](recipes.md#running-a-subset).
- **Reset factory sequences** if you seed more than once in the same process and depend on
  sequence values. See {doc}`deterministic-seeding`.
- **Keep scenario-specific objects in steps.** Use brok for the shared background world and
  factories inside steps for the few objects a scenario is actually about. That keeps the
  scenario readable on its own.
