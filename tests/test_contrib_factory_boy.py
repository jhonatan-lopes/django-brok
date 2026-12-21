import factory

from brok.contrib.factory_boy import seed_factory_boy
from tests.sample.factories import OrganisationFactory, UserFactory


class AdminUserFactory(UserFactory):
    email = factory.Sequence(lambda n: f"admin-{n}@example.com")


class TestSeedFactoryBoy:
    def test_same_seed_gives_same_faker_values(self):
        seed_factory_boy(42)
        first = OrganisationFactory.build().name

        seed_factory_boy(42)
        second = OrganisationFactory.build().name

        assert first == second

    def test_different_seeds_give_different_faker_values(self):
        seed_factory_boy(42)
        first = OrganisationFactory.build().name

        seed_factory_boy(7)
        second = OrganisationFactory.build().name

        assert first != second

    def test_restarts_sequences(self):
        seed_factory_boy(42)
        first = OrganisationFactory.build().slug
        OrganisationFactory.build()

        seed_factory_boy(42)
        second = OrganisationFactory.build().slug

        assert first == second
        assert first.endswith("-0")

    def test_restarts_sequences_shared_with_a_parent_factory(self):
        seed_factory_boy(42)
        AdminUserFactory.build()
        AdminUserFactory.build()

        seed_factory_boy(42)

        assert AdminUserFactory.build().email == "admin-0@example.com"
