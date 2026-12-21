import random

from unittest.mock import Mock, call

import pytest

from brok.seeding import (
    apply_seed,
    get_seeders,
    seed_stdlib_random,
    seeder,
)


@pytest.fixture
def isolated_seeders(monkeypatch):
    monkeypatch.setattr("brok.seeding._SEEDERS", [])


@pytest.mark.usefixtures("isolated_seeders")
class TestSeeder:
    def test_registers_function(self):
        def my_seeder(seed: int) -> None:
            pass

        seeder(my_seeder)

        assert get_seeders() == [my_seeder]

    def test_returns_function_so_it_works_as_a_decorator(self):
        @seeder
        def my_seeder(seed: int) -> None:
            pass

        assert callable(my_seeder)
        assert get_seeders() == [my_seeder]

    def test_keeps_registration_order(self):
        def first(seed: int) -> None:
            pass

        def second(seed: int) -> None:
            pass

        seeder(first)
        seeder(second)

        assert get_seeders() == [first, second]

    def test_registering_twice_has_no_effect(self):
        def my_seeder(seed: int) -> None:
            pass

        seeder(my_seeder)
        seeder(my_seeder)

        assert get_seeders() == [my_seeder]


@pytest.mark.usefixtures("isolated_seeders")
class TestGetSeeders:
    def test_returns_a_copy(self):
        def my_seeder(seed: int) -> None:
            pass

        seeder(my_seeder)

        get_seeders().clear()

        assert get_seeders() == [my_seeder]


@pytest.mark.usefixtures("isolated_seeders")
class TestApplySeed:
    def test_calls_every_seeder_in_registration_order(self):
        manager = Mock()
        seeder(manager.first)
        seeder(manager.second)

        apply_seed(42)

        assert manager.mock_calls == [call.first(42), call.second(42)]

    def test_no_seeders(self):
        apply_seed(42)


class TestSeedStdlibRandom:
    def test_is_registered_by_default(self):
        assert seed_stdlib_random in get_seeders()

    def test_same_seed_gives_same_values(self):
        seed_stdlib_random(42)
        first = [random.random() for _ in range(3)]

        seed_stdlib_random(42)
        second = [random.random() for _ in range(3)]

        assert first == second
