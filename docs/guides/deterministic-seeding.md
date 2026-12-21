# Deterministic seeding

Random data is useful because it looks real and covers variety you wouldn't type by hand.
**Deterministic** random data is even more useful: it looks just as real, but every run with
the same seed produces the same rows. Then you can:

- say "log in as `courtneyconner@example.com`" in a bug report and know your colleague has
  that user;
- write BDD scenarios and tests against concrete values;
- reset your database mid-feature and pick up exactly where you left off.

## How it works

factory-boy and Faker share one random generator. Reseed it **once, right before running
the recipes**, and every `factory.Faker(...)` value and every `factory.random.randgen` call
becomes reproducible:

```python
from factory.random import reseed_random

import brok


reseed_random(42)
brok.run()
```

Run this twice against an empty database, and you get identical names, emails, SKUs,
quantities and relationships.

## A `seed` management command

The built-in `brok` command doesn't accept a seed yet. Until it does, a small command in
one of your apps adds one:

```python
# core/management/commands/seed.py
from typing import Any

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandParser
from factory.random import reseed_random

import brok


class Command(BaseCommand):
    help = "Reset the database and seed it with reproducible data"

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--no-flush", action="store_true")

    def handle(self, *args: Any, seed: int, no_flush: bool, **options: Any) -> None:
        if not no_flush:
            call_command("flush", interactive=False, verbosity=0)

        reseed_random(seed)
        brok.run()
```

```console
$ python manage.py seed            # same data every time
$ python manage.py seed --seed 7   # a different, equally reproducible dataset
```

## Rules for reproducible recipes

Reseeding is necessary but not sufficient. Each of these can silently break determinism:

**Start from an empty database.**
: Existing rows change which objects queries return, and factory sequences may not line up.
  Flush before seeding.

**Order every queryset you draw from.**
: `Model.objects.all()` has no guaranteed order unless the model defines `Meta.ordering`.
  PostgreSQL in particular may return rows in a different order between runs. Use
  `.order_by("pk")` before `randgen.choice`, `randgen.sample`, or anything else that depends
  on position.

**Use `factory.random.randgen`, not `random`.**
: `reseed_random` seeds factory-boy's and Faker's generator only. If you also use the
  `random` module or NumPy, seed those too, or switch to `randgen`.

**Avoid values derived from the current time or from the OS.**
: `timezone.now()`, `uuid.uuid4()`, `secrets` and relative Faker providers such as
  `date_between("-30d", "today")` change from day to day. Use fixed anchor dates
  (`date_between_dates(date(2026, 1, 1), date(2026, 6, 30))`), derive UUIDs from `randgen`,
  or freeze time with [time-machine](https://github.com/adamchainz/time-machine).

**Reseed in the same process, immediately before running.**
: Anything that consumes randomness between the reseed and the recipes (another factory,
  some library during startup) shifts every value that follows.

**Reset factory sequences when seeding more than once per process.**
: `factory.Sequence` and `LazyAttributeSequence` counters live in the Python process and
  aren't affected by `reseed_random`. A management command starts a fresh process every
  time, so this doesn't matter there. In a test session or a shell, a second run continues
  the counters (`hall-plc-1` becomes `hall-plc-5`) unless you reset them; see
  [the helper below](#resetting-factory-sequences).

**Keep the recipe set stable.**
: brok's execution order is stable for a given set of recipes and `INSTALLED_APPS`. Adding
  or reordering recipes (or the random calls inside them) changes what later recipes
  generate. That's expected, but it means the data for "seed 42" can change between
  commits.

:::{tip}
Primary keys are only reproducible if the database's sequences are reset too. `flush` does
this on SQLite and PostgreSQL. If your tests or docs refer to `pk=1`, flush first. Better
still, look objects up by a stable natural key such as a slug or reference.
:::

## Resetting factory sequences

When you seed more than once in the same process (tests, `shell`, notebooks), reset every
factory's sequence counter along with the random generator:

```python
from collections.abc import Iterator

from factory.django import DjangoModelFactory
from factory.random import reseed_random

import brok


def _all_subclasses(
    cls: type[DjangoModelFactory],
) -> Iterator[type[DjangoModelFactory]]:
    for subclass in cls.__subclasses__():
        yield subclass
        yield from _all_subclasses(subclass)


def seed(value: int = 42) -> None:
    for factory_class in _all_subclasses(DjangoModelFactory):
        factory_class.reset_sequence()

    reseed_random(value)
    brok.run()
```

## Checking it

A cheap regression test keeps the guarantee from rotting. It seeds twice in the same
process, so it relies on the sequence reset above:

```python
import pytest

from django.core.management import call_command

from myproject.seeding import seed
from shop.models import Product


def snapshot() -> list[tuple[str, str]]:
    return list(Product.objects.order_by("pk").values_list("sku", "name"))


@pytest.mark.django_db(transaction=True, reset_sequences=True)
def test_seeding_is_deterministic():
    seed(42)
    first = snapshot()

    call_command("flush", interactive=False, verbosity=0)
    seed(42)

    assert snapshot() == first
```
