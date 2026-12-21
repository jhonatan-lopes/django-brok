# Deterministic seeding

Random data is useful because it looks real and covers variety you wouldn't type by hand.
**Deterministic** random data is even more useful: it looks just as real, but every run with
the same seed produces the same rows. Then you can:

- say "log in as `courtneyconner@example.com`" in a bug report and know your colleague has
  that user;
- write BDD scenarios and tests against concrete values;
- reset your database mid-feature and pick up exactly where you left off.

## Seeding a run

Pass a seed to the command, or to {func}`brok.run`:

```console
$ python manage.py brok --flush --seed 42
```

```python
brok.run(seed=42)
```

brok first checks the recipes, then hands the seed to every registered **seeder**, and only
then runs the recipes. Without a seed, no seeder is called and the data is different every
run.

## Seeders

A seeder is a function that takes the seed and resets one source of randomness. brok
registers one for Python's `random` module out of the box. It doesn't know about any other
library, so you register a seeder for each one your recipes use.

### factory-boy and Faker

brok ships a seeder for [factory-boy](https://factoryboy.readthedocs.io/), which also
covers Faker. Install brok with the `factory-boy` extra:

```console
$ pip install "django-brok[factory-boy]"
```

Then register the seeder once, in any `recipes` module:

```python
# core/recipes.py
from brok import seeder
from brok.contrib.factory_boy import seed_factory_boy


seeder(seed_factory_boy)
```

`seed_factory_boy` does two things:

1. Reseeds the random generator that factory-boy and Faker share, so every
   `factory.Faker(...)` value and every `factory.random.randgen` call is reproducible.
2. Restarts every factory's sequence counter, so `factory.Sequence` values start from `0`
   on every seeded run. This matters when you seed more than once in the same process, such
   as in tests or a shell.

Registering the same seeder again has no effect, so several apps can each register it.

### Your own seeders

Decorate any function that takes an `int`:

```python
# core/recipes.py
import numpy as np

from brok import seeder


@seeder
def seed_numpy(seed: int) -> None:
    np.random.seed(seed)
```

Seeders run in the order they're registered.

## Rules for reproducible recipes

Seeding is necessary but not sufficient. Each of these can silently break determinism:

**Start from an empty database.**
: Existing rows change which objects queries return. Use `--flush` when seeding.

**Order every queryset you draw from.**
: `Model.objects.all()` has no guaranteed order unless the model defines `Meta.ordering`.
  PostgreSQL in particular may return rows in a different order between runs. Use
  `.order_by("pk")` before `randgen.choice`, `randgen.sample`, or anything else that depends
  on position.

**Give every source of randomness a seeder.**
: brok seeds `random`, and `seed_factory_boy` covers factory-boy and Faker. NumPy, your own
  `random.Random()` instances and any other generator stay unseeded unless you register a
  seeder for them.

**Avoid values derived from the current time or from the OS.**
: `timezone.now()`, `uuid.uuid4()`, `secrets` and relative Faker providers such as
  `date_between("-30d", "today")` change from day to day. Use fixed anchor dates
  (`date_between_dates(date(2026, 1, 1), date(2026, 6, 30))`), derive UUIDs from `randgen`,
  or freeze time with [time-machine](https://github.com/adamchainz/time-machine).

**Keep the recipe set stable.**
: brok's execution order is stable for a given set of recipes and `INSTALLED_APPS`. Adding
  or reordering recipes (or the random calls inside them) changes what later recipes
  generate. That's expected, but it means the data for "seed 42" can change between
  commits.

:::{tip}
Primary keys are only reproducible if the database's sequences are reset too. `flush`, and
therefore `brok --flush`, does this on SQLite and PostgreSQL. If your tests or docs refer to
`pk=1`, flush first. Better still, look objects up by a stable natural key such as a slug or
reference.
:::

## Checking it

A cheap regression test keeps the guarantee from rotting:

```python
import pytest

from django.core.management import call_command

from shop.models import Product


def snapshot() -> list[tuple[str, str]]:
    return list(Product.objects.order_by("pk").values_list("sku", "name"))


@pytest.mark.django_db(transaction=True, reset_sequences=True)
def test_seeding_is_deterministic():
    call_command("brok", "--seed", "42", verbosity=0)
    first = snapshot()

    call_command("flush", interactive=False, verbosity=0)
    call_command("brok", "--seed", "42", verbosity=0)

    assert snapshot() == first
```
