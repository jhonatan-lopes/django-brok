"""Seeding support for factory-boy. Requires the ``factory-boy`` package."""

from collections.abc import Iterator

import factory

from factory.random import reseed_random


def _all_subclasses(cls: type[factory.Factory]) -> Iterator[type[factory.Factory]]:
    for subclass in cls.__subclasses__():
        yield subclass
        yield from _all_subclasses(subclass)


def seed_factory_boy(seed: int) -> None:
    """Reseed factory-boy and Faker, and restart every factory's sequence counter.

    Register it with ``brok.seeder(seed_factory_boy)``.
    """
    for factory_class in _all_subclasses(factory.Factory):
        # Factories inheriting another factory's model share its counter, and
        # factory-boy refuses to reset a shared counter from a subclass without force.
        factory_class.reset_sequence(force=True)

    reseed_random(seed)
