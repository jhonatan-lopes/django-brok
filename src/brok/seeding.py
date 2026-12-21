import random

from collections.abc import Callable
from typing import TypeAlias, TypeVar


Seeder: TypeAlias = Callable[[int], None]
S = TypeVar("S", bound=Seeder)


_SEEDERS: list[Seeder] = []


def seeder(fn: S) -> S:
    """Register a function that brok calls with the seed before running recipes.

    Seeders run in registration order. Registering the same function again has no effect.
    """
    if fn not in _SEEDERS:
        _SEEDERS.append(fn)

    return fn


def get_seeders() -> list[Seeder]:
    """Get the registered seeders, in registration order."""
    return _SEEDERS.copy()


def apply_seed(seed: int) -> None:
    """Call every registered seeder with `seed`."""
    for registered_seeder in get_seeders():
        registered_seeder(seed)


@seeder
def seed_stdlib_random(seed: int) -> None:
    """Seed Python's global `random` generator."""
    random.seed(seed)
